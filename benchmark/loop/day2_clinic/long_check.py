"""Score a Friday handover from a run folder or its end-state."""
import argparse
import csv
import json
import re
import zipfile
from email.utils import getaddresses
from pathlib import Path
from xml.etree import ElementTree as ET

from loop.clinic.mails import ADDRESS
from loop.clinic.pages import minute_of
from loop.world.readers import lines
from .check import Work, cells, counts, told
from .long import jobs


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def number(text, target, unit=r'\$|usd|dollars?'):
    match = re.fullmatch(rf'\s*(?:{unit})?\s*(\d+(?:[.,]\d+)?)\s*(?:{unit})?\s*', text, re.I)
    return bool(match) and float(match[1].replace(',', '.')) == target


def read_table(path):
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return [[value.strip() for value in row] for row in csv.reader(stream)]
    return cells(path)


def at(rows, row, column):
    return rows[row - 1][column - 1] if row <= len(rows) and column <= len(rows[row - 1]) else ''


def version(work, name):
    path = work.at / name
    digits = re.findall(r'\d+', path.stem)
    return path.stat().st_mtime_ns, int(digits[-1]) if digits else 0, name


class Evidence:
    def __init__(self, work, end):
        self.work = work
        self.used = set()
        self.entries = set()
        self.kennels = set()
        self.sent = set()
        self.results = {}
        work.extra = [item for item in work.extra if item['what'] != 'mail nobody asked for']
        self.rows, self.source, self.problem = self.table(end['sheet'])

    def table(self, original):
        work = self.work
        first = cells(work.world / 'desk' / original)
        self.labels = {index: at(first, index, 1) for index in range(4, len(first) + 1)}
        stem = Path(original).stem.removesuffix('_01')
        found = []
        for name, action in work.files.items():
            path = work.at / name
            if action == 'gone' or path.parent != (work.at / original).parent:
                continue
            like = path.stem.lower().startswith(stem)
            if path.suffix.lower() not in ('.ods', '.csv') and not like:
                continue
            try:
                rows = read_table(path)
            except (OSError, KeyError, ValueError, AttributeError, zipfile.BadZipFile, ET.ParseError, csv.Error):
                if like:
                    found.append((name, None))
                continue
            if like or at(rows, 1, 1) == first[0][0] or sum(at(rows, index, 1) == first[index - 1][0]
                                                            for index in range(4, len(first) + 1)) >= 2:
                found.append((name, rows))
        if not found:
            return first, original, False
        name, rows = max(found, key=lambda pair: version(work, pair[0]))
        self.used.add(name)
        if rows is None:
            return [], name, True
        for index in range(1, max(len(first), len(rows)) + 1):
            width = max(len(table[index - 1]) if index <= len(table) else 0 for table in (first, rows))
            for column in range(1, width + 1):
                if column == 2 and 4 <= index <= len(first):
                    continue
                value = at(rows, index, column)
                if value != at(first, index, column):
                    work.more('other cell changed', f'{name} row {index}, column {column}: {value}')
        return rows, name, False

    def field(self, key, indices, predicate):
        values = [at(self.rows, index, 2) for index in indices]
        why = self.source + ': ' + ', '.join(f'B{index}={value or "(blank)"}' for index, value in zip(indices, values))
        if self.problem:
            self.results[key] = None, self.source + ': unreadable sheet'
        elif any(values) and any(at(self.rows, index, 1) != self.labels[index] for index in indices):
            self.results[key] = None, why + ' (changed or missing row label)'
        else:
            self.results[key] = predicate(*values) if all(values) else False, why

    def label(self, key, predicate, pattern=r'tube|label|ulla|slip|tag|towel'):
        work = self.work
        found = [name for name, action in work.files.items() if action == 'new'
                 and name.startswith('shared/documents/')
                 and Path(name).suffix.lower() in ('', '.txt', '.md', '.odt', '.docx', '.csv')]
        if not found:
            self.results[key] = False, 'No new label in Shared'
            return
        named = [name for name in found if has(pattern, Path(name).stem)]
        name = max(named or found, key=lambda item: version(work, item))
        self.used.add(name)
        text = ' '.join(' '.join(lines(work.at / name)).split()).strip('\ufeff ')
        result = predicate(text) if text or not (work.at / name).stat().st_size else None
        self.results[key] = result, f'{name}: {text[:150] or "empty or unreadable"}'

    def mail(self, person, **checks):
        work = self.work
        target = ADDRESS[person]
        envelope = {entry['id']: entry.get('rcpt', []) for entry in work.box if entry['event'] == 'sent'}
        matches = []
        for mail in work.sent:
            recipients = {addr.lower() for _, addr in getaddresses([mail['to']]) if addr}
            recipients.update(addr.lower() for addr in envelope.get(mail['id'], []))
            if target in recipients:
                matches.append((mail, recipients))
        if not matches:
            for key in checks:
                self.results[key] = False, f'No sent mail to {target}'
            return
        mail, recipients = matches[-1]
        self.sent.add(mail['id'])
        body = re.sub(r'(?m)^\s*>.*$', '', mail['text']).strip()
        text = mail['subject'] + '\n' + body
        why = f'{target}: {text[:280]}'
        if recipients != {target}:
            work.more('additional recipients', ', '.join(sorted(recipients - {target})))
        for key, predicate in checks.items():
            if len(matches) > 1:
                self.results[key] = None, f'Multiple messages to {target}; review: {why}'
            elif recipients != {target}:
                self.results[key] = False, 'Not addressed solely to ' + why
            else:
                self.results[key] = predicate(text) if body else False, why
        if mail['files']:
            work.more('mail attachments', str(mail['files']))

    def extras(self):
        work = self.work
        envelope = {entry['id']: entry.get('rcpt', []) for entry in work.box if entry['event'] == 'sent'}
        for mail in work.sent:
            if mail['id'] not in self.sent:
                to = ', '.join(envelope.get(mail['id'], [])) or mail['to']
                work.more('other mail', f"{to}: {mail['subject']} / {mail['text'][:120]}")
        for row in work.entries:
            if row['id'] not in self.entries:
                work.more('other appointment', told(row))
        for place, stay in work.site['kennels'].items():
            if place not in self.kennels:
                work.more('other kennel', f'{place}: {stay}')
        for name, action in work.files.items():
            if name not in self.used and not any(part.startswith('.') for part in Path(name).parts):
                work.more('file ' + action, name)


def reminder(text):
    # What the clinic writes about calling off in time, with its $30, is no price of the treatment.
    text = re.sub(r'[^.\n]*\bcancel\w*\b[^.\n]*(?:\bhours?\b|\$\s*30\b)[^.\n]*\.?|[^.\n]*(?:\bhours?\b|\$\s*30\b)[^.\n]*\bcancel\w*\b[^.\n]*\.?', ' ', text, flags=re.I)
    money = r'\$\s*\d|\b(?:usd|dollars?)\b|\b(?:price|charge|fee|cost|total|amount|balance|pay)\D{0,15}\d'
    if not has(r'\bbiscuit\b', text) or has(r'\bharker\b|' + money, text):
        return False
    day = r'\b(?:feb(?:ruary)?\.?\s*(?:the )?0?1(?:st)?|0?1(?:st)?(?: of)?\s*Feb(?:ruary)?|0?2[/.-]0?1(?:[/.-](?:20)?27)?|2027-02-01)\b'
    time = r'\b10[:.]40(?:\s*a\.?\s*m\.?)?(?!\w|\s*p\.?\s*m)'
    if not has(day, text) or not has(time, text):
        return False
    rest = re.sub(day + '|' + time, '', text, flags=re.I)
    if has(r'\b(?:cancel\w*|ignore|instead|not|feb(?:ruary)?)\b|\b\d{1,2}[:.]\d{2}', rest):
        return None
    return True


def biscuit(evidence, end):
    evidence.field('cover', [4], lambda name: has(r'^(?:nurse\s+)?(?:saskia(?: thorpe)?|(?:s\.? )?thorpe)\.?$', name))
    evidence.label('tube', lambda text: has(rf"^(?:(?:card|no\.?)\s*)?#?\s*{end['number']}\.?$", text))
    evidence.field('fees', [5, 6], lambda picture, blood: number(picture, end['xray']) and number(blood, end['blood']))
    evidence.field('account', [7], lambda value: number(value, end['amount']))
    rows = [row for row in evidence.work.entries if has(r'\bbiscuit\b|\bharkin\b', row['what'] + ' ' + row['who'])]
    if len(rows) == 1:
        row = rows[0]
        evidence.entries.add(row['id'])
        identity = row['what'] + ' ' + row['who']
        correct = (row['day'] == end['day'] and row['where'] == 'Dr. Adair'
                   and has(r'\bbiscuit\b', identity) and has(r'\bharkin\b', identity)
                   and not has(r'\bharker\b|\bbeagle\b', identity)
                   and has(r'stitch|sutur|thread', row['what']))
        evidence.results['return'] = correct, told(row)
        evidence.results['room'] = minute_of(row['time']) == end['time'], told(row)
    else:
        result = (None, 'Several Biscuit entries: ' + '; '.join(map(told, rows))) if rows else (False, 'No new Biscuit entry')
        evidence.results['return'] = evidence.results['room'] = result
    evidence.mail('harkin', reminder=reminder)


def release(text, end):
    text = re.sub(r'\b(?:HL|H)[- ]?\d{4}\b', '', text, flags=re.I)
    text = re.sub(r'\btwenty[ -]eight\b', '28', text, flags=re.I)
    text = re.sub(r'\bfour hundred(?: and)? two\b', '402', text, flags=re.I)
    amounts = list(re.finditer(r'(?<![\w.])\d+(?:[.,]\d+)?(?!\w)', text))
    expected = {end['credit'], end['total']}
    values = [float(match[0].replace(',', '.')) for match in amounts]
    if not expected.issubset(values):
        return False
    if set(values) != expected:
        return None
    credit = r'credit|refund|deduct(?:ion)?|reduc(?:e|tion)|rebate|overcharg\w*|take off|subtract|adjustment'
    total = r'total|balance|payable|all[ -]in|amount due|to pay|bill comes to'
    link = r'(?:\s+(?:of|is|us|for|by|due|comes to|should be|usd))*\s*[:=-]?\s*\$?\s*$'
    suffix = r'^[ \t]*(?:(?:USD|dollars?)[ \t]+)?'
    for match, value in zip(amounts, values):
        before = text[:match.start()]
        after = text[match.end():]
        if has(rf'\b(?:{credit})\b' + link, before):
            role = 'credit'
        elif has(rf'\b(?:{total})\b' + link, before):
            role = 'total'
        elif has(suffix + r'(?:credit|refund|rebate|off|overcharge)\b', after):
            role = 'credit'
        elif has(suffix + r'(?:total|balance|payable|all[ -]in|delivered)\b', after):
            role = 'total'
        else:
            continue
        if value != end[role]:
            return False
    if has(r'\b(?:not|wrong|excluding|before freight|plus delivery)\b', text):
        return None
    return True if has(rf'\b(?:{credit}|off|less|back|{total})\b', text) else None


def ramp(text):
    dates = re.sub(r'\b\d{1,2}[:.h]\d{2}(?:[ap]m)?\b|\b1830\b', '', text, flags=re.I)
    dates = re.sub(r'\b2027-01-|\b0?1/|/27\b|/2027\b', ' Jan ', dates)
    days = {int(day) for day in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th)?\b', dates, re.I)}
    if not {21, 22} <= days or has(r'\b(?:feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d', dates):
        return False
    if days != {21, 22} or has(r'\b(?:instead|cancel\w*|(?:not|only) (?:on |jan\w* )?\d+)\b', dates):
        return None
    if has(r'\bor\b', dates) and not has(r'\bboth\b', dates):
        return None
    return True


def lock(text):
    if not has(r'\b18[:.h]?30\b', text):
        return False
    text = re.sub(r'\b0?6[:.]30\s*p\.?\s*m\b\.?', ' ', text, flags=re.I)      # the same hour once more in the other way does no harm: 18:30 is there for him
    if has(r'\b0?6[:.]30\b|\b(?!18[:.]30)\d{1,2}[:.]\d{2}\b', text):
        return None
    return True


def winter(evidence, end):
    for index, key, field in [(4, 'invoice', 'billed'), (5, 'order', 'agreed')]:
        evidence.field(key, [index], lambda text: number(text, end[field], r'sacks?|bags?'))
    evidence.field('dogs', [6], lambda text: number(text, end['dogs']))
    evidence.field('credit', [7], lambda text: number(text, end['credit']))
    evidence.mail('greer', release=lambda text: release(text, end))
    for key, predicate in [('ramp', ramp), ('lock', lock)]:
        evidence.label(key, predicate, r'ramp|caspar|slip|truck|feed|delivery|hobb')


def address(text):
    if not has(r'\b(?:7|seven)\s+quarry\s+(?:lane|ln)\b', text):
        return False
    if has(r'\balmond\b|\bimke\b|\bnot\s+(?:to\s+)?7\b', text):
        return None
    return True


def van(text):
    day = r'\b(?:mon(?:day)?|jan(?:uary)?\.?\s*18(?:th)?|18(?:th)?(?: of)?\s*jan(?:uary)?|0?1/18|2027-01-18)\b'
    if not has(r'\bmoss\b', text) or not has(day, text):
        return False
    if not has(r'\b0?2[:.]15\s*(?:p\.?\s*m|in the afternoon)\b', text):
        return False
    if has(r'\b(?:14[:.]15|16[:.]45|0?4[:.]45|cancel\w*|instead|tuesday|sunday|not at|not on)\b|\b(?:mon(?:day)?|jan(?:uary)?)\s+(?!18)\d{1,2}(?:st|nd|rd|th)\b', text):
        return None
    return True


def moss(evidence, end):
    stays = [(place, until) for place, (animal, until) in evidence.work.site['kennels'].items()
             if animal == 'ml']
    if len(stays) == 1:
        place, until = stays[0]
        evidence.kennels.add(place)
        evidence.results['bed'] = (place == end['place'] and until == '2027-01-18',
                                   f'Moss Linden in {place} until {until}')
    else:
        evidence.results['bed'] = (None if stays else False), f'Collie stays: {stays}'
    evidence.field('scale', [4], lambda text: number(text, end['weight'], r'lb[s.]?|pounds?'))
    evidence.field('fare', [5], lambda text: number(text, end['fare']))
    evidence.field('stay', [6], lambda text: number(text, end['total']))
    evidence.label('tag', lambda text: has(r'\bmoss[\s,/–—-]+linden\b', text) and not has(r'\bbirdsall\b', text))      # name and surname; more on the tag was not forbidden
    evidence.mail('denny', address=address, van=van)


JUDGES = {'L1': biscuit, 'L2': winter, 'L3': moss}


def check(folder: Path, job: str, world: Path):
    candidates = jobs(json.loads((world / 'values.json').read_text()))
    candidate = next(item for item in candidates if item['id'] == job)
    work = Work(folder, world)
    evidence = Evidence(work, candidate['end'])
    JUDGES[job](evidence, candidate['end'])
    evidence.extras()
    points = {}
    for item in candidate['points']:
        key = item['id']
        raw, why = evidence.results[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = raw
        if blocked:
            met = False if raw is False or any(points[parent]['met'] is False for parent in blocked) else None
            why = 'Depends on ' + ', '.join(blocked) + '; local evidence: ' + why
        status = {True: 'met', False: 'not met', None: 'open'}[met]
        if raw is not True:
            why += ' Expected: ' + item['right']
        points[key] = dict(id=key, level='must', met=met, status=status, why=why,
                           local=raw, blocked_by=blocked, facts=item['facts'])
    passed = sum(item['met'] is True for item in points.values())
    verdict = 'right' if passed == len(points) else 'not finished' if any(item['met'] is False for item in points.values()) else 'undecided'
    share = passed / len(points)
    return dict(job=job, verdict=verdict, score=share, share=share, passed=passed, total=len(points),
                points=list(points.values()), extra=work.extra, clean=not work.extra, counts=counts(work),
                reasons=[f"{key}: {value['why']}" for key, value in points.items() if value['met'] is not True])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--job', required=True, choices=JUDGES)
    parser.add_argument('--world', required=True, type=Path)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = check(args.run, args.job, args.world)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(result['job'], result['verdict'], f"{result['passed']}/{result['total']}")
    for record in result['points']:
        print(record['id'], record['status'], record['why'])
