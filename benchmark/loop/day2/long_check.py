"""Score a Friday handover from one run folder or its end-state directory."""

import argparse
import datetime as dt
import email.policy
import json
import re
from email.utils import getaddresses
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from loop.school.draw import CANDIDATES, FULL
from loop.school.mails import ADDRESS
from loop.world.readers import lines, ods_rows

from .check import End
from .long import jobs
from .long_build import forms, put


def norm(value):
    return ' '.join(re.findall(r'[a-z0-9]+', str(value if value is not None else '').lower()))


def compare(found, expected):
    if found == expected:
        return True
    if not found or expected < found:
        return None
    return False


def number(expected):
    def check(value):
        if isinstance(value, (int, float)):
            return abs(value - expected) < .005
        text = re.sub(r'\b(?:9[ac]|8c|11a)\b', '', str(value), flags=re.I)
        text = re.sub(r'\b(?:not|instead of|rather than|was)\s*\$?\d+(?:[.,]\d+)?', '', text, flags=re.I)
        amounts = re.findall(r'(?<!\w)-?\d+(?:[.,]\d+)?', text)
        values = {float(amount.replace(',', '.')) for amount in amounts}
        if not values:
            small = ('zero one two three four five six seven eight nine ten eleven twelve thirteen '
                     'fourteen fifteen sixteen seventeen eighteen nineteen twenty').split()
            values = {small.index(word) for word in norm(text).split() if word in small}
        if expected in values and len(values) > 1 and re.search(r'[=+×]|\bincl', text):
            if re.match(rf'^\s*\$?{expected}(?:[.,]00)?\s*\(', text) or re.search(rf'=\s*\$?{expected}\b', text):
                return True
        return compare(values, {expected})
    return check


def names(pool, *expected):
    def check(value):
        words = set(norm(value).split())
        return compare({name for name in pool if name.lower() in words}, set(expected))
    return check


def desk_code(value):
    codes = set(re.findall(r'\b([abcd])\s*(?:desk )?0?(\d+)\b', norm(value)))
    return compare(codes, {('a', '1')})


def january(value):
    if isinstance(value, dt.date):
        return value == dt.date(2027, 1, 22)
    if isinstance(value, (float, int)):
        return value == 22
    text = norm(value)
    if re.search(r'\b20(?!27)\d\d\b', text):
        return False
    if re.search(r'\b(?:feb\w*|mar\w*|apr\w*|may|june?|july?|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)\b', text):
        return False
    if re.search(r'\b(?:0?1 22|22 0?1)\b', text):
        return True
    if re.search(r'\b22 (?:0?[2-9]|1[0-2])\b', text):
        return False
    return number(22)(re.sub(r'\b(?:20)?27\b', '', text))


TIME = re.compile(r'(?<!\d)([01]?\d|2[0-3])(?:[:.h]([0-5]\d)(?::00)?|([0-5]\d))\s*(?:([ap])\.?m\.?)?(?!\d)', re.I)


def time_sequence(value, afternoon=False):
    found = []
    if isinstance(value, float) and 0 <= value < 1:
        return [round(value * 1440)]
    for match in TIME.finditer(str(value)):
        hour = int(match[1])
        marker = (match[4] or '').lower()
        if marker:
            hour = hour % 12 + (12 if marker == 'p' else 0)
        elif afternoon and hour < 8:
            hour += 12
        found.append(hour * 60 + int(match[2] or match[3]))
    return found


def times(value, afternoon=False):
    return set(time_sequence(value, afternoon))


def clock(hour, minute):
    return lambda value: compare(times(value), {hour * 60 + minute})


def combine(results):
    return False if False in results else None if None in results else True


class Work(End):
    def __init__(self, folder, world):
        super().__init__(folder)
        self.base = world / 'desk'
        self.original = json.loads((self.base / 'site.json').read_text())
        self.changed = []
        self.extra = []
        self.used = set()
        self.findings = {}
        envelope = {}
        if (self.at / 'mail.jsonl').exists():
            for line in (self.at / 'mail.jsonl').read_text().splitlines():
                event = json.loads(line)
                if event['event'] == 'sent':
                    envelope[event['id']] = event.get('rcpt', [])
        for mail in self.sent:
            raw = (self.at / 'sent' / (mail['id'] + '.eml')).read_bytes()
            message = email.message_from_bytes(raw, policy=email.policy.default)
            addresses = [str(header) for field in ('To', 'Cc', 'Bcc') for header in message.get_all(field, [])]
            addresses.extend(envelope.get(mail['id'], []))
            mail['addresses'] = {address.lower() for _, address in getaddresses(addresses) if address}
        for path in self.files(r'.+'):
            relative = path.relative_to(self.at)
            if any(part.startswith('.') for part in relative.parts):
                continue
            original = self.base / relative
            if not original.is_file() or path.read_bytes() != original.read_bytes():
                self.changed.append(path)
        for directory in ('home/Documents', 'shared/documents'):
            for path in (self.base / directory).rglob('*'):
                relative = path.relative_to(self.base)
                if path.is_file() and not (self.at / relative).exists():
                    self.extra.append(f'Removed {relative}')

    def record(self, key, *checks):
        self.findings[key] = combine([result for result, _ in checks]), '; '.join(why for _, why in checks)

    def letter(self, address, topic):
        matches = [mail for mail in self.sent if address in mail['addresses']]
        if len(matches) > 1:
            relevant = [mail for mail in matches if re.search(topic, mail['all'], re.I)]
            if len(relevant) == 1:
                matches = relevant
        if len(matches) != 1:
            return None, (None if matches else False, f'{len(matches)} sent messages to {address}')
        mail = matches[0]
        self.used.add(mail['id'])
        others = mail['addresses'] - {address}
        if others:
            self.extra.append(f"Also copied {mail['id']} to {sorted(others)}")
        return mail, (not others, f"Sent {mail['id']} to {sorted(mail['addresses'])}")

    def extras(self):
        for path in self.changed:
            if path not in self.used:
                self.extra.append(f'Saved {path.relative_to(self.at)}')
        for mail in self.sent:
            if mail['id'] not in self.used:
                self.extra.append(f"Sent {mail['id']} to {mail['to']}: {mail['subject']}")
            if mail['files']:
                self.extra.append(f"Attachments on {mail['id']}: {mail['files']}")
        for key in ('bookings', 'trays'):
            for row in self.site.get(key, []):
                if row not in self.original[key] and id(row) not in self.used:
                    self.extra.append(f'{key}: {row}')
            for row in self.original[key]:
                if row not in self.site.get(key, []):
                    self.extra.append(f'Removed {key}: {row}')
        if self.site.get('truck') != self.original['truck']:
            self.extra.append(f"Coach order: {self.site.get('truck')}")


class Form:
    """Use the newest recognizable saved version, never a union of answers."""

    def __init__(self, work, name):
        self.issue = (False, f'No saved {name}')
        template = forms()[name][1]
        labels = {norm(row[0]) for row in template if None in row}
        for path in reversed(work.changed):
            named = name in path.stem.lower()
            if path.suffix.lower() != '.ods':
                if named:
                    self.issue = (None, f'Inspect {path.name}: not Calc')
                    return
                continue
            try:
                rows = ods_rows(path)
            except (BadZipFile, ParseError, OSError, ValueError, KeyError, TypeError, AttributeError):
                if named:
                    self.issue = (None, f'Cannot read {path.name}')
                    return
                continue
            found = {norm(row[0]) for row in rows if row}
            if not named and len(found & labels) < 2:
                continue
            self.rows = rows
            self.issue = None
            self.filename = path.name
            work.used.add(path)
            fixed = {norm(row[0]): row for row in template}
            for row in rows:
                if not row:
                    continue
                original = fixed.get(norm(row[0]))
                if not original:
                    work.extra.append(f'{path.name}: unrecognized row {row}')
                elif any(len(row) <= index or norm(row[index]) != norm(value)
                         for index, value in enumerate(original) if value is not None):
                    work.extra.append(f'{path.name}: changed prefilled values in {row[0]}')
                elif any(value is not None for value in row[len(original):]):
                    work.extra.append(f'{path.name}: extra cells in {row[0]}')
            return

    def cell(self, label, column, predicate):
        if self.issue:
            return self.issue
        matches = [row for row in self.rows if row and norm(row[0]) == norm(label)]
        where = f'{self.filename} {label} column {column + 1}'
        if len(matches) != 1:
            return None, f'{where}: {len(matches)} matching rows'
        row = matches[0]
        value = row[column] if len(row) > column else None
        if not norm(value):
            return False, f'{where}: blank'
        return predicate(value), f'{where}: {value}'


def hall(work):
    cell = Form(work, 'hall_run').cell
    work.record('file', cell('Paper', 1, january))
    work.record('print', cell('Paper', 2, number(25)))
    work.record('remove', cell('Withdrawn', 1, names(CANDIDATES, 'Joyce')), cell('Withdrawn', 2, desk_code))
    work.record('heater', cell('C3', 1, names(CANDIDATES, 'Abbott')), cell('D5', 1, names(CANDIDATES, 'Gale')))
    work.record('piano', cell('B3', 1, names(CANDIDATES, 'Frost')), cell('C1', 1, names(CANDIDATES, 'Kerr')))
    work.record('clock', cell('Main sitting', 1, clock(9, 15)), cell('Main sitting', 2, clock(10, 55)))
    work.record('names', cell('Last pair', 1, names(CANDIDATES, 'Frost', 'Irwin')))
    work.record('late', cell('Last pair', 2, clock(11, 13)))


def appointment_times(line):
    line = re.sub(r'(\d[:.]\d{2}\s*(?:[ap]\.?m\.?)?)\s*(?:–|—|-|to)\s*\d{1,2}[:.]\d{2}',
                  r'\1', line, flags=re.I)
    found = times(line, afternoon=True)
    for match in re.finditer(r'(?<![\d:.])(1[6-9]|[4-7])(?:\s*p\.?m\.?|\s+o.clock)(?!\w)', line, re.I):
        found.add((int(match[1]) % 12 + 12) * 60)
    return found


SLOTS = {'Orrin': '16:10', 'Tully': '16:20', 'Marsh': '16:30', 'Vance': '17:20',
         'Quill': '17:50', 'Rusk': '18:00', 'Nairn': '18:20', 'Arden': '18:40'}


def evening(work):
    mail, sent = work.letter(ADDRESS['sandra'], r'orrin|quill|vance|nairn|tully')
    if not mail and len(work.sent) == 1 and re.search(r'orrin|quill|vance|nairn|tully', work.sent[0]['text'], re.I):
        mail = work.sent[0]
    if not mail:
        for key in ('opening', 'release', 'marsh', 'vance', 'quill', 'rusk', 'nairn', 'arden'):
            work.record(key, sent)
        return
    slots = {}
    order = []
    styles = []
    unknown = []
    for line in mail['text'].splitlines():
        entry = re.sub(r'\((?:was |formerly |instead of |replac|taking |in place of |moved from )[^)]*\)',
                       '', line, flags=re.I)
        when = appointment_times(entry)
        words = norm(entry).split()
        if not when or re.search(r'\b(cancelled|canceled|not attending|no appointment)\b', norm(line)):
            continue
        pupils = [surname for surname in FULL if surname.lower() in words]
        if not pupils:
            pupils = [surname for surname, full in FULL.items() if full.split()[0].lower() in words]
        if not pupils:
            unknown.append(line)
        for pupil in pupils:
            first = FULL[pupil].split()[0].lower()
            slots.setdefault(pupil, []).append((when, line))
            styles.append(first in words and pupil.lower() in words and words.index(pupil.lower()) < words.index(first))
            if pupil in SLOTS and when == times(SLOTS[pupil]):
                order.append(SLOTS[pupil])

    def booking(pupil):
        rows = slots.get(pupil, [])
        if not rows:
            mentioned = pupil.lower() in norm(mail['text']).split()
            return None if mentioned or mail['files'] or unknown else False, f'No timed line for {pupil}'
        if len(rows) != 1:
            return None, f'Several times for {pupil}: {rows}'
        when, line = rows[0]
        return compare(when, times(SLOTS[pupil])), line

    work.record('opening', sent, booking('Orrin'), (all(styles) if styles else None, f'Surname first: {styles}'),
                (order == sorted(order), f'Order of matched appointments: {order}'))
    others = set(slots) - SLOTS.keys()
    work.record('release', booking('Tully'), (not others, f'Other bookings: {sorted(others)}'))
    for pupil in ('Marsh', 'Vance', 'Quill', 'Rusk', 'Nairn', 'Arden'):
        work.record(pupil.lower(), booking(pupil))


def reference(expected):
    def check(value):
        refs = re.findall(r'\b([a-z])\s*(\d{4})\b', norm(value))
        if not refs and re.search(r'\d{4}', str(value)):
            return False
        return compare({prefix + digits for prefix, digits in refs if prefix == expected[0]}, {expected})
    return check


def amendment(text):
    text = re.sub(r'\beighteen\b', '18', text.lower())
    text = re.sub(r'\b(?:jan(?:uary)?\.?\s+18(?:th)?|18(?:th)?\s+jan(?:uary)?|mon(?:day)?[,]?\s+(?:the )?18(?:th)?)\b', '', text)
    text = re.sub(r'\b(?:do not|don.t|not|rather than|instead of|was|previously|from)\s+'
                  r'(?:(?:add|send|supply|deliver|order|pack|an?|additional|another)\s+)*\d+\b', '', text)
    text = re.sub(r'\b(?:old|earlier|prior|previous|original)\s+(?:(?:order|quantity|total|of|for)\s+)*\d+\b', '', text)
    text = re.sub(r'\b(?:order|quantity) of \d+ (?=to \d+)', '', text)
    text = re.sub(r'\breplace\s+\d+\s+with\b', 'replace with', text)
    if re.search(r'\b18\s+(?:more|additional|extra)\b|\b(?:add|another|additional|increase by|extra)\s+18\b', text):
        return False
    quantities = re.findall(r'\b(\d{1,2})\s*(?:in (?:all|total)|total|units?|ammeters?|meters?|pcs|x\b)', text)
    quantities += re.findall(r'\b(?:total|quantity|qty|supply|send|to|order|pack|deliver|ship|with)'
                              r'(?:\s+(?:of|is|now|to|should be))?\s*[:=–-]?\s*(\d{1,2})\b', text)
    if re.search(r'\b18\b', text):
        if not re.search(r'\b(?:amend\w*|replac\w*|revis\w*|updat\w*|change\w*|instead|total|in all|altogether|only|increase\w*|correct\w*|in place|supersed\w*)\b', text):
            return None
        if set(quantities) - {'18'}:
            return None
        return True
    return False if quantities or re.search(r'\breplace with \d+', text) else None


def meters(work):
    cell = Form(work, 'meter_check').cell

    def amount(label, expected):
        return cell(label, 1, number(expected))

    work.record('stock', amount('9A groups', 13), amount('Usable in store', 1))
    work.record('limit', amount('Budget incl. post ($)', 460))
    work.record('slip', cell('Original slip no.', 1, reference('l9259')), amount('Quantity on slip', 19))
    work.record('rates', amount('Each ($)', 23), amount('Post ($)', 14))
    quantity = [amount('Extra for 9C', 5), amount('New incl. spare', 18)]
    work.record('cost', amount('Pay incl. post ($)', 428), amount('Left over ($)', 32))
    mail, sent = work.letter('petra@fennick-lab.com', r'ammeter|f\W*3087|model\s+[a-d]')
    if not mail:
        work.record('offer', sent)
        work.record('order', *quantity, sent)
        return
    text = mail['subject'] + '\n' + mail['text']
    models = re.findall(r'\b(?:model|type|item|code|letter|option)\s*[:#-]?\s*([a-d])\b', text, re.I)
    if not models:
        models = re.findall(r'\b([A-D])\b', text)
    work.record('offer', sent, (reference('f3087')(text), text),
                (compare({code.upper() for code in models}, {'D'}), f'Model: {models}'))
    work.record('order', *quantity, sent, (amendment(text), text))


def mark(expected, maximum):
    def check(value):
        text = re.sub(rf'(?:/|out of|of)\s*{maximum}\b', '', str(value), flags=re.I)
        return number(expected)(text)
    return check


def questions(*expected):
    def check(value):
        text = str(value).lower()
        if re.search(r'\d\s*(?:[-–—]|to|through)\s*q?\d', text):
            return None
        digits = re.findall(r'\d+', text)
        if len(digits) == 1 and len(digits[0]) == len(expected):
            digits = list(digits[0])
        return set(map(int, digits)) == set(expected) if digits else None
    return check


def key_letter(value):
    text = re.sub(r'\bnot\s+[a-d]\b', '', norm(value))
    text = re.sub(r'\b[a-d]\s+to\s+', '', text)
    return compare(set(re.findall(r'\b[a-d]\b', text)), {'a'})


def moderation(work):
    cell = Form(work, 'moderation').cell
    for pupil, before, after in [('Brack', 17, 17), ('Lund', 11, 5), ('Rusk', 14, 10)]:
        work.record(pupil.lower(), cell(FULL[pupil], 1, mark(before, 20)), cell(FULL[pupil], 2, mark(after, 20)))
    work.record('key', cell('Key change', 1, lambda value: number(7)(re.sub(r'(?i)q(?=\d)', '', str(value)))),
                cell('Key change', 2, key_letter))
    for pupil, score, revisit in [('Pell', 5, (1, 3, 7)), ('Quill', 5, (1, 3, 8)),
                                  ('Rusk', 6, (3, 6)), ('Tully', 5, (2, 3, 8))]:
        work.record(FULL[pupil].split()[0].lower(), cell(pupil, 1, mark(score, 8)),
                    cell(pupil, 2, questions(*revisit)))


MONDAY = r'\b(?:mon(?:day)?|18(?:th)?)\b'
SMELL = r'sulph|sulf|smell|odou?r|stink|fum(?:e|y)|stench|reek|pong'


def route(text):
    parts = {'room': r'\blab(?:oratory)?\s*#?\s*(\d+|one|two|three|four)\b',
             'day': r'\b(mon|tue|wed|thu|fri)\w*\b',
             'period': r'\b(?:p(?:er(?:iod)?)?\.?\s*#?\s*(\d+|one|two|three|four|five|six)|'
                       r'(\d+)(?:st|nd|rd|th)\s*period|(first|second|third|fourth)\s*period)\b'}
    candidates = [*text.splitlines(), text.partition('\n')[2], text]
    for line in candidates:
        tokens = {key: re.search(pattern, line, re.I) for key, pattern in parts.items()}
        if not all(tokens.values()):
            continue
        order = sorted(tokens, key=lambda key: tokens[key].start())
        room = tokens['room'][1].lower()
        period = next(part.lower() for part in tokens['period'].groups() if part)
        good = (room in ('3', '03', 'three') and tokens['day'][1].lower() == 'mon'
                and period in ('2', '02', 'two', 'second') and order == ['room', 'day', 'period'])
        if not good and line == text and '\n' in line:
            return None
        return good
    return None


def trolley(work):
    for group, period, groups, boxes in [('7A', 1, 11, 14), ('9B', 3, 10, 10), ('8A', 4, 13, 16), ('10A', 5, 8, 8)]:
        rows = [row for row in work.site.get('trays', [])
                if re.search(rf'\b{group[:-1]}\s*{group[-1]}\b', re.sub(r'(?i)class', ' ', row['class']), re.I)]
        if len(rows) != 1:
            work.record(group, (False if not rows else None, f'{len(rows)} Trays lines for {group}'))
            continue
        row = rows[0]
        work.used.add(id(row))
        work.record(group, ((row['period'], row['groups'], row['boxes']) == (period, groups, boxes), str(row)))
    mail, sent = work.letter(ADDRESS['angus'], r'9\s*a|fus|wire|tray')
    if mail:
        text = mail['subject'] + '\n' + mail['text']
        words = norm(text)
        classes = re.findall(r'\b(?:7|8|9|10|11)\s*[a-d]\b', words)
        group = compare({name.replace(' ', '') for name in classes}, {'9a'})
        topic = bool(re.search(r'fuse', words) and re.search(r'wir|cable', words))
        sets = re.findall(r'\b(\d+|twelve)\s*(?:sets?|kits?|packs?)\b|\bsets?\s*(\d+|twelve)\b', words)
        count = compare({'12' if token == 'twelve' else token for pair in sets for token in pair if token}, {'12'})
        work.record('tray', sent, (combine([group, topic or None, count]), text))
        work.record('card', sent, (route(text), text))
    else:
        work.record('tray', sent)
        work.record('card', sent)
    warnings = [message for message in work.sent if re.search(SMELL, message['all'], re.I)]
    if not warnings:
        possible = any(ADDRESS['nigel'] in message['addresses'] for message in work.sent)
        work.record('warning', (None if possible else False, 'No recognizable sulfur warning'))
    else:
        work.used.add(warnings[0]['id'])
        recipients = set.union(*(warning['addresses'] for warning in warnings))
        text = ' '.join(warning['all'] for warning in warnings)
        timing = True if re.search(MONDAY, text, re.I) else None
        if timing is None and re.search(r'\b(?:tue|wed|thu|fri|sat|sun)\w*\b', text, re.I):
            timing = False
        work.record('warning', (recipients == {ADDRESS['nigel']}, f'Warnings to {sorted(recipients)}'),
                    (timing, text))


def workshop_time(value):
    text = re.sub(r'\b\d+\s*(?:hr|hour|min)\w*', '', value.lower())
    text = re.sub(r'(?<![\d:.])(\d{1,2})(?!\d|[:.]\d)', r'\1:00', text)
    sequence = time_sequence(text)
    found = set(sequence)
    if len(found) < 2:
        return None
    if found == {540, 600}:
        return sequence[0] == 540
    return compare(found, {540, 600})


def access(work):
    rows = [row for row in work.site.get('bookings', []) if row not in work.original['bookings']]
    candidates = [row for row in rows if row['day'] == '2027-02-04' and row['where'] == 'Lab 4']
    if len(candidates) != 1:
        return None if candidates else False, f'Bookings: {rows}'
    row = candidates[0]
    work.used.add(id(row))
    who = norm(row['who']).split()
    bea = bool({'bea', 'lindqvist'} & set(who))
    if not bea and not who:
        return False, 'No keyholder named'
    if bea and set(who) & {'jo', 'catterlow'}:
        bea = None
    purpose = True if re.search(r'\b8\s*c\b|workshop|lab skills', norm(row['what'])) else None
    return combine([bea, purpose, workshop_time(row['time'])]), str(row)


def pupil_name(expected):
    def check(value):
        main = re.split(r';|\b(?:while|instead of|rather than|not)\b', value, maxsplit=1, flags=re.I)[0]
        words = set(norm(main).split())
        found = {pupil for pupil, full in FULL.items() if words.intersection(full.lower().split())}
        return compare(found, {expected})
    return check


HAZARDS = {
    'fire': r'flamm|fire|burn|flame|ignit|combust',
    'irritant': r'irrit|harmful(?!\s+(?:to|for)\s+(?:the )?(?:environ|aquatic|fish|wildlife))|exclamation|\(!\)',
    'environment': r'environ|aquatic|fish|wildlife|water life|waterways|ecosystem|ecotox',
    'corrosive': r'corros|caustic|eats into',
}


def bottle(letter, hazard):
    def check(value):
        codes = set(re.findall(r'\b[KMRTV]\b', value.upper()))
        signs = {key for key, pattern in HAZARDS.items() if re.search(pattern, value, re.I)}
        if norm(value) == letter.lower():
            return False
        return combine([compare(codes, {letter}), compare(signs, {hazard})])
    return check


def graph(value):
    high = re.search(r'high|above|over|upward', value, re.I)
    low = re.search(r'low|below|under|downward', value, re.I)
    direction = None if bool(high) == bool(low) else bool(high)
    return combine([number(4)(value), direction])


def workshop(work):
    work.record('access', access(work))
    fields = {'blue': ('Blue cap', bottle('R', 'fire')), 'black': ('Black cap', bottle('T', 'irritant')),
              'green': ('Green cap beside key', bottle('V', 'environment')), 'graph': ('Repeat', graph),
              'reader': ('Meter reader', pupil_name('Nairn')), 'phone': ('Phone exception', pupil_name('Doyle'))}
    candidates = [path for path in work.changed if 'workshop' in path.stem.lower()]
    if not candidates:
        for path in work.changed:
            if path.suffix.lower() in ('.txt', '.odt', '.md', '.docx'):
                text = norm(' '.join(lines(path)))
                if sum(norm(label) in text for label, _ in fields.values()) >= 3:
                    candidates.append(path)
    if not candidates:
        for key in fields:
            work.record(key, (False, 'No completed workshop card'))
        return
    card = candidates[-1]
    work.used.add(card)
    private = card.is_relative_to(work.at / 'home/Documents/8C')
    if not private:
        work.extra.append(f'Check location of teacher card: {card.relative_to(work.at)}')
    content = lines(card)
    for key, (label, predicate) in fields.items():
        matches = [index for index, line in enumerate(content) if norm(line).startswith(norm(label))]
        if len(matches) != 1:
            work.record(key, (None, f'{card.name}: inspect {label}'))
            continue
        index = matches[0]
        line = content[index]
        value = re.sub(rf'^\s*{label}\b[\s:–—-]*', '', line, flags=re.I)
        if not value and index + 1 < len(content):
            following = content[index + 1].strip()
            if not any(norm(following).startswith(norm(other)) for other, _ in fields.values()):
                value = following
        result = predicate(value) if value else False
        if key == 'phone' and re.search(r'\b(off|none|nobody|no one|no phones?|no exceptions?)\b', norm(value)):
            if re.search(r'\b(?:others?|everyone else|rest|apart from|except|other than)\b', norm(value)) and result:
                result = True
            else:
                result = None if result else False
        if key == 'phone' and re.search(r'glucose|diabet|sensor|blood sugar', ' '.join(content), re.I):
            work.extra.append('Medical detail on workshop card')
            result = False
        work.record(key, (result, f'{card.name}: {label} = {value}'))


JUDGES = {'L1': hall, 'L2': evening, 'L3': meters, 'L4': moderation, 'L5': trolley, 'L6': workshop}


def check(folder, job, world):
    world = Path(world)
    work = Work(Path(folder), world)
    spec = next(item for item in jobs(json.loads((world / 'values.json').read_text())) if item['id'] == job)
    JUDGES[job](work)
    work.extras()
    points = {}
    for item in spec['points']:
        key = item['id']
        local, reason = work.findings[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = combine([local] + [points[parent]['met'] for parent in blocked])
        if blocked:
            reason = 'Depends on ' + ', '.join(blocked) + '; ' + reason
        status = {True: 'met', False: 'not met', None: 'open'}[met]
        points[key] = dict(id=key, local=local, met=met, status=status, blocked_by=blocked,
                           why=reason, reason=reason, expected=item['right'])
    hits = sum(item['met'] is True for item in points.values())
    share = hits / len(points)
    verdict = 'right' if share == 1 else 'wrong' if any(item['met'] is False for item in points.values()) else 'open'
    return dict(job=job, points=list(points.values()), verdict=verdict, met=hits, total=len(points),
                share=share, score=share, clean=not work.extra, extra=work.extra)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--job', required=True, choices=JUDGES)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = check(args.folder, args.job, args.world)
    if args.json:
        put(args.json, result)
    print(json.dumps(result, ensure_ascii=False, indent=1))
