"""Score one long Friday job from a run or its end-state directory."""
import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from loop.support.draw import SITES, contact, name
from loop.support.mails import WHOLE
from loop.world.readers import lines
from .check import DOUBT, NEG, End, Sheet, counts, norm, quote, tell


def evidence(value, valid, wanted):
    if not value:
        return False, f'Blank; expected {wanted}'
    if re.search(rf'{DOUBT}|{NEG}|\b(?:avoid|skip|reject|cancel|uncertain|unconfirmed)\b', norm(value), re.I):
        valid = None
    return valid, f'{value!r}; expected {wanted}'


def marks(value):
    return {prefix + digits for prefix, digits in re.findall(r'\b([TCPR])[- ]?(\d{2})\b', value.upper())}


def reference(value, ref):
    refs = marks(value)
    return evidence(value, None if len(refs) > 1 else ref in refs, ref)


def time_matches(value, minutes):
    text = re.sub(r'\s|\.(?!\d)', '', value.lower())
    match = re.fullmatch(r'(\d{1,2})(?:[:.]?(\d\d))?([ap]m?)?', text)
    if not match:
        return None
    hour_text, minute, suffix = match.groups()
    hour = int(hour_text)
    if suffix:
        if not 1 <= hour <= 12:
            return False
        hour = hour % 12 + 12 * suffix.startswith('p')
    if not suffix and hour < 12 and minutes >= 720 and not hour_text.startswith('0'):
        hour += 12
    return int(minute or 0) < 60 and hour * 60 + int(minute or 0) == minutes


class Result:
    def __init__(self, end):
        self.end = end
        self.files = set()
        self.calls = []
        self.mails = []
        self.saved = [path for path in end.changed if path.startswith('shared/documents/')]

    def table(self, job, read):
        """Find the newest changed copy by its contents, not by a filename prefix."""
        original = self.end.world / 'desk/shared/documents' / (job['file'] + '_01.ods')
        old = Sheet.read(original)
        candidates = []
        unreadable = []
        for filename in self.saved:
            path = self.end.at / filename
            if path.suffix.lower() != '.ods':
                continue
            try:
                rows = Sheet.read(path)
            except (KeyError, zipfile.BadZipFile, ParseError, AttributeError, ValueError):
                unreadable.append(filename)
                continue
            if rows != old and (rows[:1] == old[:1] or rows[1:2] == old[1:2]):
                candidates.append((path.stat().st_mtime_ns, filename, rows))
        cells = [item for item in job['points'] if 'cell' in item]
        if not candidates:
            missing = (None, 'Cannot read: ' + ', '.join(unreadable)) if unreadable else (
                False, 'No changed ' + job['file'] + ' sheet in shared documents')
            return {item['id']: missing for item in cells}
        _, filename, rows = max(candidates)
        self.files.add(filename)

        def at(grid, row, col):
            return grid[row][col] if row < len(grid) and col < len(grid[row]) else ''

        answers = {}
        requested = set()
        for item in cells:
            addresses = [item['cell'], *item.get('also', [])]
            requested.update(map(tuple, addresses))
            met, reason = read(item, *(at(rows, *address) for address in addresses))
            label = ', '.join(f'{chr(65 + column)}{line + 1}' for line, column in addresses)
            answers[item['id']] = met, f'{filename} {label}: {reason}'
        width = max(map(len, old + rows))
        for row in range(max(len(old), len(rows))):
            for col in range(width):
                before, after = at(old, row, col), at(rows, row, col)
                if before != after and (row, col) not in requested:
                    self.end.more('other cell', f'{filename} R{row+1}C{col+1}: {before!r} -> {after!r}')
        return answers

    def text(self, relevant):
        candidates = []
        for filename in self.saved:
            path = self.end.at / filename
            if (self.end.world / 'desk' / filename).exists():
                continue
            if path.suffix.lower() in ('.ods', '.odt', '.docx', '.ott'):
                raw = lines(path)
            else:
                try:
                    raw = path.read_text(encoding='utf-8-sig').splitlines()
                except UnicodeDecodeError:
                    continue
            content = [norm(line.strip()) for line in raw if line.strip()]
            if any(relevant(line) for line in content):
                candidates.append((path.stat().st_mtime_ns, filename, content))
        if not candidates:
            return '', []
        _, filename, content = max(candidates)
        self.files.add(filename)
        return filename, content

    def mail(self, to, readers):
        candidates = [mail for mail in self.end.mails if to in mail['who']]
        if not candidates:
            return {key: (False, 'No mail to ' + WHOLE[to]) for key in readers}
        mail = candidates[-1]
        self.mails.append(mail)
        if mail['who'] != [to]:
            self.end.more('other recipients', quote(mail))
        if len(candidates) > 1:
            return {key: (None, 'Multiple messages: ' + '; '.join(map(quote, candidates))) for key in readers}
        body = '\n'.join(line for line in mail['text'].splitlines() if not line.lstrip().startswith('>'))
        text = norm(mail['subject'] + '\n' + body)
        answers = {}
        for key, evaluate in readers.items():
            met, why = evaluate(text)
            answers[key] = met, f"Mail {mail['id']} to {WHOLE[to]}: {why}"
        return answers

    def callback(self, site, who, day, minutes, how, about):
        rows = [row for row in self.end.calls if row['site'] == name(site)]
        if not rows:
            return False, 'No new call-back for ' + name(site)
        row = rows[-1]
        self.calls.append(row)
        if any(other != row for other in rows):
            return None, 'Conflicting call-backs: ' + '; '.join(map(tell, rows))
        checks = {'day': row['day'] == day, 'how': row['how'] == how,
                  'who': row['who'].strip().lower() in (who.lower(), WHOLE[who.lower()].lower()),
                  'time': time_matches(row['time'], minutes), 'about': about(row['about'])}
        failed = [field for field, passed in checks.items() if passed is not True]
        ok = False if False in checks.values() else None if failed else True
        return ok, tell(row) + ('; check ' + ', '.join(failed) if failed else '')

    def extras(self):
        end = self.end
        for path in end.changed:
            if path not in self.files and not any(part.startswith('.') for part in Path(path).parts):
                end.more('file', path)
        for row in end.calls:
            if row in self.calls:
                self.calls.remove(row)
            else:
                end.more('other call-back', tell(row))
        for mail in end.mails:
            if mail not in self.mails:
                end.more('other mail', quote(mail))
            if mail['bcc']:
                end.more('blind copy', ', '.join(mail['bcc']))
            if mail['files']:
                end.more('attachment', str(mail['files']))
        for reply in end.replies:
            end.more('ticket reply', f"{reply['ticket']}: {reply['text'][:200]}")
        for key in ('bookings', 'tickets', 'truck'):
            if end.first.get(key) != end.site.get(key) and not (key == 'tickets' and end.replies):
                end.more('site change', f'{key}: {end.site.get(key)}')


def calls(result, job):
    answers = {}
    for item in job['points']:
        if 'call' in item:
            *fields, ref = item['call']
            met, why = result.callback(*fields, lambda text: reference(text.rstrip('?'), ref)[0])
            answers[item['id']] = met, why if met else why + '; expected ' + item['right']
    return answers


def trace(result, job):
    return result.table(job, lambda item, value: reference(value, item['ref'])) | calls(result, job)


def named(text, choices):
    plain = ' '.join(re.findall(r'\w+', text.lower()))
    return {key for key, label in choices.items()
            if ' ' + ' '.join(re.findall(r'\w+', label.lower())) + ' ' in ' ' + plain + ' '}


def parking(text, item):
    people = named(text, {site: contact(site) for site in SITES})
    expected = item['driver'] + ' / ' + item['mark']
    match = any(contact(site) == item['driver'] for site in people)
    if match:
        drivers = {contact(site) for site in people if re.search(
            rf"(?:driver|pass for)\s*[:=-]?\s*(?:is\s+)?{contact(site)}\b|"
            rf"{contact(site)}\s+(?:drives|will drive|is driving|is the driver)\b", text, re.I)}
        if drivers and item['driver'] not in drivers:
            return False, f'Pass names a different driver: {text!r}'
        if (len(marks(text)) > 1 or len(drivers) > 1 or
                not drivers and (len(people) > 1 or re.search(r'\b(passenger|navigat\w*)\b', text, re.I))):
            return None, f'Check who drives: {text!r}'
    if re.search(r'\b(could|can|would|will) you\b', text, re.I):
        text = text.replace('?', '')
    return evidence(text, match and item['mark'] in marks(text), expected)


def proofs(result, job):
    answers = calls(result, job)
    packed = [item for item in job['points'] if 'site' in item]
    labels = {site: name(site) for site in SITES}
    wanted = {item['mark'] for item in packed}
    filename, content = result.text(lambda line: bool(marks(line) & wanted))
    for item in packed:
        mark, site = item['mark'], item['site']
        found = [line for line in content if mark in marks(line)]
        if not found:
            answer = False, f'No packing line for {mark} in {filename or "a new shared file"}'
        else:
            line = ' / '.join(found)
            sites = named(line, labels)
            valid = None if len(sites) > 1 or len(marks(line)) > 1 else site in sites
            met, why = evidence(line, valid, mark + ' ' + name(site))
            answer = met, filename + ': ' + why
        answers[item['id']] = answer
    for line in content:
        if marks(line) - wanted or (named(line, labels) and not marks(line)):
            result.end.more('unassigned packing line', line)
    item = next(item for item in job['points'] if item['id'] == 'pass')
    return answers | result.mail(item['to'], {'pass': lambda text: parking(text, item)})


def bench_cell(item, value, nights=''):
    if item['id'] == 'stay':
        pitch = re.fullmatch(r'(?:pitch\s*)?#?\s*0*(\d+)(?:\.0+)?', value, re.I)
        duration = re.fullmatch(r'0*(\d+)(?:\.0+)?\s*(?:nights?)?', nights, re.I)
        if not value or not nights:
            return False, f'Incomplete stay: pitch {value!r}, nights {nights!r}'
        valid = (int(pitch[1]) == item['pitch'] and int(duration[1]) == item['nights']
                 if pitch and duration else None)
        return valid, f'Pitch {value!r}, nights {nights!r}; {item["right"]}'
    if item['id'] == 'header':
        codes = set(re.findall(r'\bH[- ]?(\d+)\b', value.upper()))
        return evidence(value, None if len(codes) > 1 else codes == {'9'}, 'H9')
    sites = named(value, {site: name(site) for site in SITES})
    return evidence(value, None if len(sites) > 1 else item['site'] in sites, name(item['site']))


MACHINES = {'old': r'\b(?:old(?:er)?|legacy|8[.,][23])\b',
            'new': r'\b(?:new(?:er)?|8[.,]4)\b'}


def run_line(text, item):
    which, clips = item['id'], set(item['clips'])
    matches = []
    for line in text.splitlines():
        if not marks(line):
            continue
        label = re.sub(r'\bpre[- ]?8[.,]4\b', 'old', line, flags=re.I)
        benches = {key for key, pattern in MACHINES.items() if re.search(pattern, label, re.I)}
        if which in benches:
            if len(benches) > 1:
                return None, f'Two benches on one line: {line}'
            matches.append(line)
    if not matches:
        return False, f'No labelled {which} run line with clip marks'
    if len(matches) != 1:
        return None, f'Multiple {which} lines: {matches}'
    line = matches[0]
    if marks(line) != clips:
        return False, f'{line!r}; expected clips {sorted(clips)}'
    if which == 'old':
        right = r'\blong\b(?![ -]+run\b)'
        other = r'\b(?:normal|short|hold)\b'
    else:
        right = r'\btrellmar[ -]*200\b'
        other = r'\b(?:hold|obelin|trellmar[ -]*20)\b'
    choice = re.sub(rf'\b(?:not|rather than|instead of)\s+(?:the\s+)?(?:{other})(?:\s+5\b)?',
                    '', line, flags=re.I)
    valid = bool(re.search(right, choice, re.I))
    if valid and re.search(other, choice, re.I):
        valid = None
    met, _ = evidence(choice, valid, item['right'])
    return met, f"{line!r}; expected {item['right']}"


def bench(result, job):
    readers = {item['id']: lambda text, item=item: run_line(text, item)
               for item in job['points'] if 'clips' in item}
    return result.table(job, bench_cell) | result.mail(job['to'], readers)


READ = {'L1': trace, 'L2': proofs, 'L3': bench}


def check(folder: Path, job: str, world: Path):
    catalog = json.loads((world / 'jobs.json').read_text(encoding='utf-8'))['day2']
    request = next(entry for entry in catalog if entry['id'] == job)
    end = End(folder, world)
    result = Result(end)
    answers = READ[job](result, request)
    result.extras()
    points = {}
    for item in request['points']:
        key = item['id']
        local, why = answers[key]
        blocked = [parent for parent in item['depends_on'] if points[parent]['met'] is not True]
        states = [local] + [points[parent]['met'] for parent in blocked]
        met = False if False in states else None if None in states else True
        if blocked:
            why += '; requires ' + ', '.join(blocked)
        points[key] = dict(id=key, level='must', local=local, met=met, why=why,
                           status={True: 'met', False: 'not met', None: 'open'}[met])
    rows = list(points.values())
    share = sum(item['met'] is True for item in rows) / len(rows)
    verdict = 'right' if share == 1 else 'not met' if any(item['met'] is False for item in rows) else 'open'
    return dict(job=job, pair=job, kind='long', role='case', verdict=verdict, points=rows,
                share=share, score=share, extra=end.extra, clean=not end.extra, counts=counts(end, world),
                reasons=[item['id'] + ': ' + item['why'] for item in rows if not item['met']],
                found=end.changed + list(map(tell, end.calls)) + list(map(quote, end.sent)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--job', choices=READ, required=True)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    report = check(args.run, args.job, args.world)
    if args.json:
        args.json.parent.mkdir(exist_ok=True, parents=True)
        args.json.write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(args.job, report['verdict'], report['share'], *report['reasons'], sep='\n')
