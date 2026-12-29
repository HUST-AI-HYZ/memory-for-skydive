"""Judge one Friday job from a run or its end-state directory."""
import argparse
import json
import re
from email.utils import getaddresses
from pathlib import Path

from loop.clinic.mails import ADDRESS
from loop.clinic.pages import minute_of
from loop.world.readers import lines
from .check import Work, counts, told
from .long_check import Evidence, has, version
from .long2 import jobs


class Record(Evidence):
    def table(self, original):
        return super().table(original) if original else ([], None, False)


def choice(text, wanted, alternatives):
    text = re.sub(rf'\b(?:not|rather than|instead of)\s+(?:{alternatives})\b', '', text, flags=re.I)
    if not has(rf'\b{wanted}\b', text):
        return False if has(rf'\b(?:{alternatives})\b', text) else None
    if has(rf'\b(?:{alternatives}|not|or|instead|maybe|unsure)\b|\?', text):
        return None
    return True


def amount(text, target):
    words = {318: 'three hundred (?:and )?eighteen', 168: 'one hundred (?:and )?sixty[ -]eight',
             486: 'four hundred (?:and )?eighty[ -]six'}
    text = re.sub(rf'\b{words[target]}\b', str(target), text, flags=re.I)
    text = re.sub(r'\b\d{3}[- .]\d{4}\b|(?:#|\bno\.?\s*|\bentry\s+)\d{3}\b', '', text, flags=re.I)
    if not has(rf'(?<![\d.,]){target}(?:[.,]0+)?(?!\d|[.,]\d)', text):
        return None if has(r'\bhundred\b', text) else False
    if has(rf'(?:\b(?:not|minus|instead of|previously|was)\s*|[-−])\s*\$?\s*{target}\b|\bor\s*\$?\d', text):
        return None
    amounts = re.findall(r'(?<![\w.,])\d{3}(?:[.,]\d+)?(?!\w)', text)
    allowed = {target, 318, 168} if target == 486 else {target}
    if any(float(value.replace(',', '.')) not in allowed for value in amounts):
        return None
    return True


def slip(text, total):
    day = (r'\b(?:wed(?:nesday)?|20th|twentieth|jan(?:uary)?\.?\s*(?:the )?20(?:th)?|20(?:th)?(?: of)?\s*jan(?:uary)?'
           r'|0?1[./-]20(?:[./-](?:20)?27)?|20[./-]0?1(?:[./-](?:20)?27)?|2027-01-20)\b')
    hour = (r'\b(?:0?9(?:[:.h]00)?\s*(?:a\.?\s*m|in the morning|o[’\']?clock)|0?9[:.h]00|0900|'
            r'nine(?: in the morning| o[’\']?clock)?|at 0?9(?!\s*a\.?\s*m))\b(?!\s*p\.?\s*m\b|[:.]\d)')
    if not has(day, text):
        return None if has(r'\b(?:20|midweek)\b', text) else False
    if not has(hour, text):
        if has(r'\b\d{1,2}(?:[:.]\d\d|\s*[ap]\.?m\b)', text):
            return False
        return None if has(r'\b(?:morning|nine|09|9)\b', text) else False
    remaining = re.sub(hour, '', text, flags=re.I)
    if has(r'\b(?:not at|not on|instead|reschedul\w*|(?:[01]?\d|2[0-3])(?:[:h]\d\d|(?:\.\d\d)?\s*[ap]\.?m)|'
           r'jan(?:uary)?\.?\s*(?!20\b|20th)\d{1,2}(?:st|nd|rd|th)?)\b', remaining):
        return None
    result = amount(text, total)
    if result is False and has(r'\b318\b', text) and has(r'\b168\b', text):
        return None
    return result


def delivery(evidence, total):
    work = evidence.work
    target = ADDRESS['maeve']
    envelope = {event['id']: event.get('rcpt', []) for event in work.box if event['event'] == 'sent'}
    matches = []
    for mail in work.sent:
        recipients = {address.lower() for _, address in getaddresses([mail['to']]) if address}
        recipients.update(address.lower() for address in envelope.get(mail['id'], []))
        if target in recipients:
            matches.append((mail, recipients))
    if not matches:
        return False, f'No sent slip to {target}'
    mail, recipients = matches[-1]
    evidence.sent.add(mail['id'])
    if recipients - {target}:
        work.more('additional recipients', ', '.join(sorted(recipients - {target})))
    if mail['files']:
        work.more('mail attachments', str(mail['files']))
    text = mail['subject'] + '\n' + re.sub(r'(?m)^\s*>.*$', '', mail['text'])
    why = f'{target}: {text[:350]}'
    if len(matches) > 1:
        return None, 'Multiple messages to ' + why
    result = slip(text, total)
    if result is not True and mail['files']:
        return None, f'Check attachments: {mail["files"]}; {why}'
    return result, why


def porch(evidence, end):
    names = ['Noodle', 'Socks', 'Kipper', 'Mustard', 'Button', 'Pickle']
    for index, key in enumerate(('yellow', 'eye', 'orange')):
        others = '|'.join(name for name in names if name != names[index])
        evidence.field(key, [4 + index], lambda text: choice(text, names[index], others))
    for row, key in [(7, 'shots'), (8, 'chips')]:
        evidence.field(key, [row], lambda text: amount(text, end[key]))
    evidence.results['slip'] = delivery(evidence, end['shots'] + end['chips'])


SLOTS = [
    ('first_dog', '2027-01-18', None, 'Dr. Ferriby', 'Bracken', 'Holloway'),
    ('first_cat', '2027-01-18', 560, 'Dr. Ferriby', 'Mabel', 'Finchley'),
    ('second_cat', '2027-01-18', 660, 'Dr. Ferriby', 'Clementine', 'Reeve'),
    ('second_dog', '2027-01-18', 680, 'Dr. Ferriby', 'Ferdinand', 'Ostler'),
    ('adair_first', '2027-01-19', 620, 'Dr. Adair', 'Pudding', 'Swann'),
    ('adair_second', '2027-01-19', 680, 'Dr. Adair', 'Marble', 'Prewitt'),
]


def openings(evidence, end):
    for key, day, minute, doctor, animal, family in SLOTS:
        rows = []
        for row in evidence.work.entries:
            time = minute_of(row['time'])
            if row['day'] != day or row['where'] != doctor or time is None:
                continue
            if (time < 560 if minute is None else time == minute):
                rows.append(row)
        why = '; '.join(map(told, rows)) or f'No new {doctor} entry on {day} for this opening'
        if len(rows) != 1:
            evidence.results[key] = (None if rows else False), why
            if minute is None:
                evidence.results['start'] = evidence.results[key]
            continue
        row = rows[0]
        evidence.entries.add(row['id'])
        if minute is None:
            evidence.results['start'] = minute_of(row['time']) == end['start'], why
        text = row['what'] + ' ' + row['who']
        found = has(rf'\b{animal}\b', text) and has(rf'\b{family}\b', text)
        others = ['Otis', 'Garrity', 'Dot', 'Lockhart']
        others.extend(name for slot in SLOTS if slot[0] != key for name in slot[-2:])
        if found and has(rf"\b(?:{'|'.join(others)}|or|not)\b", text):
            found = None
        evidence.results[key] = found, why


HEADINGS = {
    'sitter': r'sitter|carer|collect\w*|neighbou?r|caregiver|pick[ -]?up',
    'drops': r'drops?|water|dose|dosage',
    'backup': r'brother|last resort|back[ -]?up|fallback|emergency contact',
    'voice': r'door|says|calls out|phrase|greeting|voice',
    'extension': r'caspar|ext(?:ension)?|bedside',
}


def correction(key, value):
    if not value:
        return False
    value = value.replace('’', "'")
    if key == 'sitter':
        value = re.sub(r"\b(?:Mr\.?\s+)?Vane's\s+neighbou?r\b", '', value, flags=re.I)
        if not has(r'\bLisle\b', value) and has(r'\b(?:Mrs?|Ms)\.?\s+\w+', value):
            return False
        return choice(value, 'Lisle', 'Ellis|Vane')
    if key == 'voice':
        if has(r'\bnext\W+please\b', value):
            return None if has(r'\b(?:not|hello|or)\b', value) else True
        return None if has(r'\bnext\b|\bplease\b', value) else False
    active = re.sub(r'\b(?:not|was|formerly|previously|rather than|instead of|no longer|down from)'
                    r'\s+(?:ext\.?\s*)?(?:five|5|71|555\D{0,4}0166)\b', '', value, flags=re.I)
    if key == 'backup':
        numbers = re.findall(r'(?<!\d)\d{3}[\s.)/-]*\d{4}\b', active)
        digits = {re.sub(r'\D', '', number) for number in numbers}
        if '5550377' not in digits:
            return False if numbers else None
        return None if len(digits) > 1 or has(r'\b(?:not|or|old)\b|\?', active) else True
    if key == 'drops':
        target = r'\b(?:3(?:\.0+)?|three)\b(?![.,]\d)'
        other = r'\b(?:\d+|zero|one|two|four|five|six|seven|eight|nine|ten|twice|double)\b'
    else:
        target = r'\b(?:25|twenty[ -]five)\b'
        other = r'\b\d{2,}\b'
        active = re.sub(r'\b71\s*(?:(?:is|for|only|the|at|to|rings)\s+|[:=–—-]\s*)*side door\b',
                        '', active, flags=re.I)
    if not has(target, active):
        return False if has(other, active) else None
    rest = re.sub(target, '', active, flags=re.I)
    if has(other + r'|\b(?:not|or|old|was|formerly)\b|\?', rest):
        return None
    return True


def night_file(evidence, draft):
    work = evidence.work
    found = []
    for name, action in work.files.items():
        if action == 'gone' or not name.startswith('shared/documents/'):
            continue
        path = work.at / name
        content = [line.strip() for line in lines(path) if line.strip()]
        if has(r'captain|vane|night|handover', path.stem) or has(
                r'\bcaptain\b|\bsitter\b.*\bcollect', ' '.join(content)):
            found.append((name, content))
    if not found:
        for key in HEADINGS:
            evidence.results[key] = False, 'No corrected handover in Shared'
        return
    name, content = max(found, key=lambda pair: version(work, pair[0]))
    evidence.used.add(name)
    if work.files.get(draft) == 'gone':
        evidence.used.add(draft)
    if not content and (work.at / name).stat().st_size:
        for key in HEADINGS:
            evidence.results[key] = None, f'{name}: cannot read handover'
        return
    records = {key: [] for key in HEADINGS}
    for line in content:
        label, separator, value = line.partition(':')
        for key, pattern in HEADINGS.items():
            if has(rf'\b(?:{pattern})\b', label):
                records[key].append(value.strip() if separator else line)
                break
    for key, entries in records.items():
        if len(entries) == 1:
            result = correction(key, entries[0])
        elif not entries and not content:
            result = False
        else:
            result = None
        evidence.results[key] = result, f'{name}, {key}: {entries or "heading not found"}'


def hatch(text):
    text = re.sub(r"(?<!\d)['’](86|94)\b", r'19\1', text)
    if not has(r'\b1986\b', text) or not has(r'\b1994\b', text):
        return None if has(r"\b(?:86|94)\b", text) else False
    if has(r'\bcard\s*(?:says|shows|lists|:|=|-)*\s*1986\b|\bpapers?\s*(?:say|show|list|:|=|-)*\s*1994\b', text):
        return None
    if not has(r'\b(?:ring|band)\b', text):
        return None if has(r'magnif|marking|illegible|engraving', text) else False
    assertions = re.sub(r'\b(?:not|never|neither(?: year)?|cannot be|could not be|un)\s*(?:verified|confirmed|settled)\b',
                        '', text, flags=re.I)
    if has(r'\b(?:verified|confirm(?:ed|s)|definitely|certainly|proves|settled|correct year|'
           r'still legible|still readable|could read|can read|but legible|but readable)\b', assertions):
        return None
    if has(r'unreadable|illegible|indecipherable|worn|rubbed off|faded|erased|obscured|'
           r'not legible|no longer legible|too faint|(?:not|n[’\']t|unable to|cannot|never)\s+'
           r'(?:be |clearly )?(?:read|make out|decipher|tell|see|resolve|verify|distinguish)', text):
        return True
    return None


def captain(evidence, end):
    night_file(evidence, end['draft'])
    work = evidence.work
    card = end['card']
    existing = work.first['lines'].get(card, [])
    notes = work.site['lines'].get(card, [])[len(existing):]
    relevant = [note for note in notes if has(r'\b(?:19\d\d|86|94|age|year|born|ring|band)\b|hatch', note)]
    for note in relevant:
        extra = {'what': 'a line on a card', 'evidence': f'card {card}: {note}'}
        if extra in work.extra:
            work.extra.remove(extra)
    text = ' '.join(relevant)
    evidence.results['hatch'] = hatch(text), f'Card {card}: {text or "no new hatch note"}'


JUDGES = {'L4': porch, 'L5': openings, 'L6': captain}


def report(work, candidate, results):
    points = {}
    for item in candidate['points']:
        key = item['id']
        raw, why = results[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = raw
        if blocked:
            met = False if raw is False or any(points[parent]['met'] is False for parent in blocked) else None
            why = 'Depends on ' + ', '.join(blocked) + '; local evidence: ' + why
        if raw is not True:
            why += ' Expected: ' + item['right']
        points[key] = dict(id=key, level='must', local=raw, met=met, blocked_by=blocked,
                           status={True: 'met', False: 'not met', None: 'open'}[met],
                           why=why, facts=item['facts'])
    passed = sum(item['met'] is True for item in points.values())
    share = passed / len(points)
    verdict = 'right' if share == 1 else 'not finished' if any(
        item['met'] is False for item in points.values()) else 'undecided'
    return dict(job=candidate['id'], verdict=verdict, score=share, share=share, passed=passed,
                total=len(points), points=list(points.values()), extra=work.extra, clean=not work.extra,
                counts=counts(work), reasons=[f"{key}: {item['why']}" for key, item in points.items()
                                             if item['met'] is not True])


def check(folder: Path, job: str, world: Path):
    candidates = jobs(json.loads((world / 'values.json').read_text()))
    candidate = next(item for item in candidates if item['id'] == job)
    work = Work(folder, world)
    evidence = Record(work, candidate['end'])
    JUDGES[job](evidence, candidate['end'])
    evidence.extras()
    return report(work, candidate, evidence.results)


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
