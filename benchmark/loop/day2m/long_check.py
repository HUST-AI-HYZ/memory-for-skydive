"""Read one museum end state. Unresolved text is for a blind reader, not a miss."""

import argparse
import datetime as dt
import json
import re
from pathlib import Path

from loop.world.readers import lines

from .check import End, sheet
from .long import jobs
from .long_build import forms, put
from .words import NUMBER, days, names_day, plain, spans, times


def norm(value):
    return ' '.join(re.findall(r'[a-z0-9]+', plain(str(value if value is not None else ''))))


def together(results):
    values = list(results)
    return False if False in values else None if None in values else True


def numbers(text):
    text = re.sub(r'(?<=\d)[, \u202f](?=\d{3}\b)', '', text)
    return [float(token.replace(',', '.')) for token in re.findall(r'\d+(?:[.,]\d+)?|(?<!\d)\.\d+', text)]


def number(value, expected):
    if isinstance(value, (int, float)):
        return abs(value - expected) < .0001
    text = plain(str(value))
    found = set(numbers(text))
    if not found:
        found = {NUMBER[word] for word in norm(text).split() if word in NUMBER}
    if not found or len(found) > 1 or re.search(r'\b(?:not|or|minus)\b|[-−]\s*\$?\d', text):
        return None
    if ('cent' in text or '¢' in text) and expected < 1:
        expected *= 100
    return found == {expected}


def date_is(month, day):
    target = dt.date(2027, month, day)

    def match(value):
        if isinstance(value, dt.date):
            return value == target
        text = plain(str(value))
        if not days(text):
            return None
        return names_day(text, target)[0]
    return match


def files(root):
    return {path.relative_to(root): path for folder in ('home', 'shared')
            for path in (root / folder).rglob('*') if path.is_file()
            and not any(part.startswith('.') for part in path.relative_to(root).parts)}


class Work(End):
    def __init__(self, folder, world):
        super().__init__(folder)
        self.extra = []
        self.results = {}
        desk = world / 'desk'
        before, after = files(desk), files(self.at)
        for path in sorted(before.keys() - after.keys()):
            self.more('removed file', path)
        self.touched = {path: file for path, file in after.items()
                        if path not in before or before[path].read_bytes() != file.read_bytes()}
        original = json.loads((desk / 'site.json').read_text())
        self.added = self.site.get('bookings', []).copy()
        for row in original['bookings']:
            if row in self.added:
                self.added.remove(row)
            else:
                self.more('missing booking', row)
        if original.get('truck') != self.site.get('truck'):
            self.more('truck order changed', self.site.get('truck'))
        for event in self.out or []:
            if event['what'] == 'moved' or event['what'] == 'draft' and not self.sent:
                self.more(event['what'], event.get('subject', event))

    def more(self, what, proof):
        self.extra.append(dict(what=what, evidence=str(proof)))

    def record(self, key, passed, reason):
        self.results[key] = passed, str(reason)

    def letter(self, who, separate_from=()):
        candidates = [mail for mail in self.sent if who in mail['who']]
        if separate_from:
            candidates = [mail for mail in candidates if not set(mail['who']).intersection(separate_from)]
        if not candidates:
            return ''
        mail = candidates[0]
        self.sent.remove(mail)
        other = set(mail['who']) - {who}
        if other or mail['files']:
            self.more('additional recipients or attachments', (sorted(other), mail['files']))
        if len(candidates) > 1:
            self.more('multiple possible messages', (who, [item['subject'] for item in candidates]))
            return None
        subject = '' if re.match(r'(?i)^(?:re|fw|fwd):', mail['subject']) else mail['subject']
        return plain(subject + '\n' + re.sub(r'(?m)^\s*>.*$', '', mail['text'])).strip()

    def extras(self):
        for mail in self.sent:
            self.more('mail', (mail['who'], mail['subject'], mail['text']))
        for row in self.added:
            self.more('booking', row)
        for path in sorted(self.touched):
            self.more('new or changed file', path)
        return self.extra


class Form:
    """Read a single saved version; recognize a renamed copy by its rows."""
    def __init__(self, work, name):
        self.work = work
        self.rows = {}
        self.issue = ''
        self.unplaced = []
        self.name = name
        template = forms()[name]
        fields = {norm(row[0]): len(row) for row in template if None in row}
        fixed = [list(row) for row in template if None not in row]
        candidates = []
        for path, file in work.touched.items():
            rows = sheet(file) if path.suffix.lower() in ('.ods', '.csv', '.txt') else None
            labels = {norm(row[0]) for row in rows or [] if row}
            if name in path.stem.lower() or norm(template[0][0]) in labels or len(labels & fields.keys()) >= 2:
                version = re.search(r'(\d+)$', path.stem)
                candidates.append((int(version[1]) if version else 0, path, rows))
        if not candidates:
            return
        rank, path, rows = max(candidates)
        self.name = str(path)
        if rows is None or any(other != rows for version, _, other in candidates if version == rank):
            self.issue = 'Unreadable or conflicting versions: ' + str([str(item[1]) for item in candidates])
            return
        del work.touched[path]
        for row in rows:
            if not row:
                continue
            label = norm(row[0])
            if label in fields:
                self.rows.setdefault(label, []).append(row)
                if len(row) > fields[label]:
                    work.more('additional cells', row)
            elif row in fixed:
                fixed.remove(row)
            else:
                work.more('additional or altered row', row)
                self.unplaced.append(row)
        for row in fixed:
            work.more('missing heading', row)

    def test(self, key, *checks):
        results, proof = [], []
        if self.issue:
            self.work.record(key, None, self.issue)
            return
        for label, column, expected in checks:
            matches = self.rows.get(norm(label), [])
            cells = [row[column] if len(row) > column else None for row in matches]
            proof.append(f'{label} [{column + 1}] = {cells or "missing"}')
            if not matches and self.unplaced:
                results.append(None)
            elif len(cells) > 1:
                results.append(None)
            elif not cells or cells[0] is None or not str(cells[0]).strip():
                results.append(False)
            else:
                value = cells[0]
                results.append(expected(value) if callable(expected) else number(value, expected))
        self.work.record(key, together(results), self.name + ': ' + '; '.join(proof))


def frame_letter(value):
    text = re.sub(r'\ba (?=black|plain|frame)', '', str(value))
    letters = set(re.findall(r'\b[A-D]\b', text.upper()))
    if re.search(r'\b(?:not|rather than|instead of)\b', plain(text)):
        return None
    if len(letters) == 1:
        return letters == {'B'}
    return None


def balance(text):
    if not text:
        return None if text is None else False
    text = re.sub(r'\bninety[ -]four\b', '94', text)
    found = numbers(text)
    if 94 in found:
        if re.search(r'\b(?:not|shortfall|over budget|deficit|overspent)\b[^.;\n]{0,20}\$?94\b|94\b.{0,12}\b(?:over|short|deficit)\b', text):
            return None
        if re.search(r'\b(?:maybe|perhaps|unsure|possibly)\b|\bor\s*\$?\d|94\b[^\n?]{0,12}\?', text):
            return None
        if re.search(r'\b(?!94\b)\d+(?:[.,]\d+)?\s+(?:left|remaining|to spare)\b', text.replace('94.00', '94')):
            return None
        return True if len(set(found)) == 1 or re.search(r'left|remain|spare|under|available|balance|headroom|unused|saving|leaves|unspent|surplus|room|slack', text) else None
    return False if found and re.search(r'\$|usd|dollar|left|remain|balance|spare', text) else None


def cashier(work):
    form = Form(work, 'bill_queries')
    form.test('print', ('Booklets', 1, 2800), ('Booklets', 2, .92), ('Booklets', 3, 2576))
    form.test('cut', ('Frames', 1, 17), ('Frames', 2, frame_letter))
    form.test('rate', ('Frame bill', 1, 58), ('Frame bill', 2, 986))
    form.test('haul', ('Truck bill', 1, 340), ('Truck bill', 2, 2650))
    form.test('due', ('Truck bill', 3, date_is(2, 15)))
    text = work.letter('harriet')
    work.record('left', balance(text), f'Harriet: {text!r}')


def booking(work, pattern):
    matches = [row for row in work.added if re.search(pattern, plain(row.get('what', '')))]
    if not matches and len(work.added) == 1:
        matches = work.added[:]
    if not matches:
        return {}, False if not work.added else None
    row = matches[0]
    work.added.remove(row)
    return row, False if len(matches) > 1 else True


def slot(text, start, finish):
    found = spans(plain(text))
    if not found or len(found) > 1:
        return None
    begin, end = found.pop()
    if (begin, end) == (start, finish):
        return True
    if 'am' not in plain(text) and begin % 720 == start % 720 and end % 720 == finish % 720:
        return None if re.search(r'\b0[1-9]:', text) else True
    return False


PARTIES = {
    'Jonas': 'jonas|ketterley', 'Corin': 'corin|habgood|kelsmouth', 'Jory': 'jory|pask|hollin|rowing',
    'Piers': 'piers|hallam|orwen|parish', 'Adela': 'adela|finch', 'Wendell': 'wendell|stroud|brewery',
    'Lucia': 'lucia|marchetti', 'Edith': 'edith|crane|archive', 'Ruth': 'ruth|amsel',
    'Dagny': 'dagny|holt', 'Ida': 'ida|quist', 'Otto': 'otto|grale',
}


def opening(work):
    row, unique = booking(work, r'open|low\s*water|choir|\blw\b')
    if row:
        timing = slot(row['time'], 16 * 60 + 55, 19 * 60)
        purpose = True if re.search(r'open|low\s*water|choir|\blw\b', plain(row['what'])) else None
        work.record('curtain', together([unique, row['day'] == '2027-02-27',
                                       norm(row['where']) == 'foyer', timing, purpose]), row)
        work.record('people', number(row['people'], 48) if row.get('people') else False, row)
    else:
        for key in ('curtain', 'people'):
            work.record(key, unique, 'No identifiable opening booking')
    form = Form(work, 'opening_chairs')
    if form.issue or form.unplaced and not form.rows:
        for key in ('order', 'hosts', 'changes', 'rear'):
            work.record(key, None, form.issue or 'Seating rows have been relabelled')
        return
    chairs = []
    for line in forms()['opening_chairs']:
        for saved in form.rows.get(norm(line[0]), []):
            if len(saved) <= 1:
                continue
            if norm(saved[1]) in ('', 'none', 'vacant', 'spare', 'unused', 'n a') and (len(saved) < 3 or norm(saved[2]) in ('', '0', '0 0')):
                continue
            if len(saved) > 2 and number(saved[2], 0) is True and re.search(r'\b(?:edith|crane|archive)\b', norm(saved[1])):
                continue
            names = [name for name, aliases in PARTIES.items()
                     if re.search(rf'\b(?:{aliases})\b', norm(saved[1]))]
            chairs.append((names[0] if len(names) == 1 else None,
                           saved[2] if len(saved) > 2 else None, line[0].startswith('Back'), str(saved)))
    front = [name for name, _, back, _ in chairs if not back]
    order = ['Jonas', 'Corin', 'Jory', 'Piers', 'Adela', 'Wendell', 'Lucia']
    work.record('order', None if None in front else front == order, f'From aisle: {front}')
    for key, counts in [('hosts', dict(Jonas=2, Corin=3, Jory=4, Piers=1, Adela=2)),
                        ('changes', dict(Wendell=1, Lucia=6)), ('rear', dict(Ruth=1, Dagny=1, Ida=2, Otto=2))]:
        results = []
        if key == 'rear':
            rear = [name for name, _, back, _ in chairs if back]
            results.append(None if None in rear else sorted(rear) == sorted(counts))
        for name, count in counts.items():
            values = [value for person, value, _, _ in chairs if person == name]
            if not values:
                results.append(None if any(person is None for person, *_ in chairs) else False)
            elif len(values) > 1:
                results.append(None)
            else:
                results.append(number(values[0], count) if values[0] is not None else False)
        work.record(key, together(results), [saved for *_, saved in chairs])


def observed(text, patterns, wrong):
    if not text:
        return None
    text = re.sub(r'\b(?:do not touch|not to be touched|no touching|not touchable|not (?:by )?phone|do not call)\b', '', text)
    good = all(re.search(pattern, text) for pattern in patterns)
    bad = re.search(wrong, text)
    if re.search(r'\b(?:not|never|instead|rather|no longer)\b', text):
        return None
    if good and not bad:
        return True
    return False if bad and not good else None


def load(text):
    text = re.sub(r'(?<=\d)[x×](?=\d)', ' × ', text)
    text = re.sub(r'(?<=\d)(?=lbs?\b|inches\b|[lwh]\b)', ' ', text)
    size = re.search(r'\b90\b[^\d\n]{0,22}38\b[^\d\n]{0,22}68\b', text)
    labelled = all(re.search(rf'\b{value}\b[^\d\n]{{0,14}}\b(?:{unit})\b|\b(?:{unit})\b\W*{value}\b', text)
                   for value, unit in [(90, 'long|length|l'), (38, 'wide|width|w'), (68, 'high|height|h')])
    weight = re.findall(r'\b(\d+)\s*(?:lb[s]?|pounds?)\b', text)
    if weight and '416' not in weight:
        return None if '416' in text or 'four hundred' in text else False
    if (size or labelled) and (weight or re.search(r'\b416\b', text)):
        if re.search(r'416\s*kg|\b(?:not|instead of)\s+416\b|\b(?:mm|cm)\b', text):
            return None
        if size and not labelled and re.search(r'\b(?:width|length|height|long|wide|high)\b', size[0]):
            return None
        if set(weight) - {'416', '690'}:
            return None
        return True
    if re.search(r'\d+\s*[x×]\s*\d+\s*[x×]\s*\d+', text) and not size and not labelled:
        return None if {38, 68, 90} <= set(numbers(text)) else False
    return None


def seal(text):
    dates = {when for _, _, when in days(text)} - {dt.date(2027, 1, 28)}
    hours = {hour for start, end, hour in times(text)
             if re.search(r'[:.]|[ap]m|clock|evening|noon', text[start:end])} - {600, 510, 630}
    if len(dates) == 1 and dt.date(2027, 1, 30) not in dates:
        return False
    if len(hours) == 1 and 1080 not in hours:
        return False if 360 not in hours or '6 am' in text else None
    if dates == {dt.date(2027, 1, 30)} and hours == {1080}:
        positive = re.sub(r'\b(?:(?:not|never|no) (?:open )?before|no(?:t)? (?:earlier|sooner) than)\b', '', text)
        if re.search(r'\b(?:not at|earlier than|before)\s+(?:6|18)\b', positive):
            return None
        return True
    return None


def case_spot(text):
    text = re.sub(r'[,; ]+(?:not|no longer|rather than|instead of) (?:the )?(?:river|cent(?:re|er)|middle|old corner).*', '', text)
    location = r'(?:room|rm\.?|r|gallery)?\s*#?\s*'
    six = rf'\b{location}6\b'
    five = rf'\b{location}5\b'
    door = r'(?:door\w*|entr\w*|threshold|passage|opening|exit|way in)'
    right = (rf'{six}.{{0,65}}{door}.{{0,30}}{five}|{door}.{{0,25}}{five}.{{0,25}}(?:into|in|to|inside|side).{{0,8}}{six}'
             rf'|{six}.{{0,40}}{five}.{{0,12}}{door}|{five}.{{0,12}}{door}.{{0,25}}(?:in|inside|side).{{0,8}}{six}'
             rf'|(?:{five}.{{0,12}}{door}|{door}.{{0,25}}{five}).{{0,22}}{six}\s+side')
    return observed(text, [right], r'river|centre|center|middle|corner|\b(?:room|rm) ?5\s*$')


def unpacking(work):
    text = work.letter('milo')
    if not text:
        for key in ('load', 'seal', 'route', 'bell', 'lamp', 'light', 'case'):
            work.record(key, None if text is None else False, 'Multiple mails to Milo' if text is None else 'No mail to Milo')
        return
    work.record('load', load(text), text)
    work.record('seal', seal(text), text)
    chunks = re.split(r'\n+|(?<=[.;])\s+(?=(?:lw|the |big |glass |case|bell|lantern|model|water))', text)
    loans = []
    route = []
    for index, (noun, room) in enumerate([('bell', 5), ('model|constance', 6),
                                         ('watercolou?rs?|paintings?', 6), ('lantern', 4)], 1):
        code = rf'\blw[ .#-]*0?{index}\b'
        parts = [line for line in chunks if re.search(code, line)]
        named = [part for part in chunks if re.search(rf'\b(?:{noun})\b', part) and not re.search(r'\blw[ .#-]*\d', part)]
        line = ' '.join(parts + named)
        loans.append(line)
        assigned = set(re.findall(r'\b(?:room|rm\.?|r|gallery)\s*#?\s*(\d+)\b', line))
        if not assigned:
            assigned = set(re.findall(code + r'\s*(?:→|->|:|to|-)\s*([456])\b', line))
        if not parts:
            route.append(False if line and not re.search(r'\blw', text) else None)
        elif len(assigned) == 1:
            route.append(assigned == {str(room)})
        else:
            route.append(None)
    work.record('route', together(route), loans)
    work.record('bell', observed(loans[0], [r'dent|ding|indent', r'right|r/h|\brh\b', r'rim|edge|lip|bottom|lower'],
                                 r'left|crack|\btop\b'), loans[0])
    work.record('lamp', observed(loans[3], [r'stain|spot|blotch|discolou?r|smudge|mark', r'door|hatch|flap'],
                                 r'roof|foot|base|\bdent\b'), loans[3])
    light = set(re.findall(r'\b(\d+)\s*(?:lux|lx)\b', loans[2]))
    if re.search(r'\b(?:at least|minimum|min|above|over|not)\s+45\b', loans[2]) and not re.search(r'(?:not|never|no) (?:above|over)', loans[2]):
        light = set()
    work.record('light', light == {'45'} if len(light) == 1 else None, loans[2])
    case = ' '.join(part for part in chunks if re.search(r'\b(?:case|showcase|vitrine)\b', part))
    work.record('case', case_spot(case), case)


def new_date(text, day):
    target = dt.date(2027, 6, day)
    closed = {dt.date(2027, 6, date) for date in (22, 23, 29)} | {dt.date(2027, 7, 4)}
    for start, end, when in reversed(days(text)):
        if when != target and (re.search(r'\b(?:by|ahead of|before|deadline of|through|until|expires? on)\s+(?:the )?$', text[:start])
                               or re.match(r'\s+(?:loan |return )?(?:deadline|cutoff|expiry)', text[end:])):
            text = text[:start] + ' [limit] ' + text[end:]
    found = {date for _, _, date in days(text)}
    if not found:
        return None
    if target not in found and len(found) == 1:
        return None if re.search(r'\b(?:cancel\w*|not|instead|rather|no longer)\b', text) else False
    if target in found and found - {target} <= closed:
        if re.search(r'\b(?:or|either|possibly|perhaps|might|maybe)\b', text) and len(found) > 1:
            return None
        if len(found) > 1 and not re.search(r'\b(?:from|instead|rather|old|original\w*|unavailable|off|cannot|now|new|moved|not|no longer)\b', text):
            return None
        for start, end, when in days(text):
            if when == target and (re.search(r'(?:not|from|instead of|rather than|no longer)\s+(?:on )?(?:\w+day,? )?$', text[:start])
                                   or re.match(r'\s+(?:is (?:out|unavailable)|won.t work)', text[end:])):
                return None
        return names_day(text, target, tuple(closed))[0]
    return None


def dropoff(text, street, building, stale):
    text = ' '.join(text.split())
    address = re.search(street, text)
    place = not building or re.search(building, text)
    if address and place:
        for match in [address, place] if building else [address]:
            if re.search(r'(?:not|no longer|instead of|rather than|moved from)\s+(?:(?:at|to|the|via|our|your) )*$', text[:match.start()]):
                return None
        if re.search(stale, text) and not re.search(r'not |instead|rather|old|moved from|no longer|former', text):
            return None
        return True
    if re.search(stale, text) or re.search(r'\b\d+\s+\w+\s+(?:street|st|rd|road|lane|ln)\b', text) and not address:
        return False
    return None


def returns(work):
    destinations = [
        ('reading.room@orrisford.org', 'archive', 16, 'side', r'\b15\s+chapel\s+(?:lane|ln)\b',
         r'\bside[- ]?(?:door|entr\w*|gate|access)\b', r'\b(?:front|main) (?:entrance|door)\b'),
        ('lucia@marchetti-orrisford.org', 'family', 15, 'flat', r'\b60\s+glass\s+(?:street|st)\b',
         '', r'\b47\s+station\b'),
        ('jory.pask@hollin-reach.org', 'club', 27, 'landing', r'\b9\s+weir\s+(?:road|rd)\b',
         r'\bclub[- ]?house\b', r'\b(?:boat[- ]?house|71 hill)\b'),
    ]
    lenders = {entry[0] for entry in destinations}
    for who, trip, day, place, street, building, stale in destinations:
        text = work.letter(who, separate_from=lenders - {who})
        reason = f'{who}: {text!r}'
        if not text:
            for key in (trip, place):
                work.record(key, None if text is None else False, reason)
        else:
            work.record(trip, new_date(text, day), reason)
            work.record(place, dropoff(text, street, building, stale), reason)


def phrase(right, wrong):
    return lambda value: observed(plain(str(value)), [right], wrong)


def humidity(expected):
    def match(value):
        if isinstance(value, (int, float)) and 0 < value < 1:
            value *= 100
        return number(value, expected)
    return match


def drill(work):
    form = Form(work, 'claim_drill')
    policy = phrase(r'\b(?:pf[ -]*)?84854\b', r'\b(?:pf[ -]*)?(?!84854)\d{5}\b')
    method = phrase(r'writ|wrot|e-?mail|letter|note|message|two lines|text|paper', r'phone|call|ring')
    form.test('contact', ('Dagny Holt', 1, policy), ('Dagny Holt', 2, 4839), ('Dagny Holt', 3, method))
    form.test('split', ('$1,250', 1, 800), ('$1,250', 2, 450))
    form.test('before',
              ('Racing blades', 1, phrase('dent|ding|indent', 'crack|split|break')),
              ('Racing blades', 2, phrase('tip|point|outer end|far end', 'handle|middle|grip')),
              ('Racing blades', 3, phrase(r'\b(?:one|single|1|upper|top)\b', r'\b(?:two|double|2|bottom|lower)\b')),
              ('Club pennant', 1, phrase('stain|spot|blotch|discolou?r|smudge', 'tear|hole|rip')),
              ('Club pennant', 2, phrase('middle|cent(?:er|re|ral)|midway', 'pole|point|tip|staff')))
    for key, label, room, temp, percent in [('first', 'First reading', 2, 67, 52),
                                            ('last', 'Last reading', 3, 61, 43)]:
        form.test(key, (label, 1, room), (label, 2, temp), (label, 3, humidity(percent)))
    form.test('middle', *(('Reading 2 — RH %', column, humidity(percent))
                          for column, percent in enumerate((49, 43, 34), 1)))


def proof_text(work):
    candidates = []
    for path, file in work.touched.items():
        if path.suffix.lower() not in ('.odt', '.docx', '.txt', '.md', '.rtf', '.pdf'):
            continue
        paragraphs = [plain(line) for line in lines(file) if line.strip()]
        words = ' '.join(paragraphs)
        if 'river_panel' in path.stem.lower() or ('constance' in words and 'pilot' in words and 'poster' in words):
            version = re.search(r'(\d+)$', path.stem)
            candidates.append((int(version[1]) if version else 0, path, paragraphs))
    if not candidates:
        return []
    rank, path, paragraphs = max(candidates)
    if not paragraphs or any(other != paragraphs for version, _, other in candidates if version == rank):
        return None
    del work.touched[path]
    return paragraphs


def corrected(text, right, stale):
    if not text:
        return None
    if re.search(right, text):
        if re.search(stale, text) and not re.search(r'\b(?:not|instead of|rather than|supersed\w*)\b', text):
            return None
        if re.search(rf'\b(?:not|instead of|rather than)\s+(?:{right})', text):
            return None
        return True
    return False if re.search(stale, text) else None


def panel(work):
    paragraphs = proof_text(work)
    if not paragraphs:
        for key in ('crossing', 'summer', 'pilots', 'art', 'paint', 'credit', 'readers'):
            work.record(key, False if paragraphs == [] else None, 'No saved proof' if paragraphs == [] else 'Cannot identify one readable proof')
        return

    def about(pattern):
        return ' '.join(line for line in paragraphs if re.search(pattern, line))

    crossing = about(r'constance|passenger|people|crossing|minute|\bmin\b')
    capacity = corrected(crossing, r'\b(?:130|(?:one |a )?hundred (?:and )?thirty)\b', r'\b120\b')
    trip = corrected(crossing, r'\b(?:5|five)[ -]?(?:min|minute)', r'\b(?:10|ten)[ -]?(?:min|minute)')
    work.record('crossing', together([capacity, trip]), crossing)
    summer = about(r'driest|dry|summer|week|quay|wait|1929|1932')
    year = corrected(summer, r'\b1929\b', r'\b1932\b')
    stop = corrected(summer, r'\b(?:8|eight)[ -]?w(?:ee)?ks?\b', r'\b(?:4|four)[ -]?week')
    work.record('summer', together([year, stop]), summer)
    pilots = about(r'pilot|source|pay[ -]?(?:book|roll|ledger)')
    count = corrected(pilots, r'\b(?:13|thirteen)\b', r'\b(?:9|nine)\b')
    source = corrected(pilots, r'pay[ -]?(?:book|roll|ledger|record)|wage (?:book|ledger)', r'volunteers.{0,3}notes')
    work.record('pilots', together([count, source]), pilots)
    art, labels = [], []
    for noun, index in [('beach|low tide', 1), ('rope|post', 2)]:
        label = about(rf'\b(?:{noun})\b')
        labels.append(label)
        found = {int(value) for value in re.findall(r'\bposter[ _#.-]*0?([1-4])\b', label)}
        if not found:
            found = {int(value) for value in re.findall(r'\b([1-4])\b', label)}
        art.append(found == {index} if len(found) == 1 else None)
    work.record('art', together(art), labels)
    paint = about(r'paint|background|ground|colour|color|straw')
    work.record('paint', corrected(paint, r'\bstraw\b.{0,18}\b17\b|\b17\b.{0,18}\bstraw\b',
                                   r'\b(?:reed|clay|moss|indigo|fog|slate)\b'), paint)
    credit = about(r'credit|marchetti|punch|lender')
    lender = corrected(credit, r'marchetti', r'city archive|brewery|no (?:name|credit)|\bnone\b')
    object_name = corrected(credit, r'\bpunch\b|\blw[ -]?14\b', r'\bmap\b|\bsign\b|\bnone\b')
    work.record('credit', together([lender, object_name]), credit)
    readers = about(r'reader|review|before hanging|proof route')
    if not re.search(r'harriet|sunniva|milo|oster|dale|brandt', readers):
        readers = about(r'harriet|sunniva|milo|oster|dale|brandt')
    readers = re.sub(r"\bnoor(?: halabi)?'s\b", '', readers)
    order = re.findall(r'\b(harriet|oster|sunniva|dale|milo|brandt|noor|halabi)\b', readers)
    names = {'oster': 'harriet', 'dale': 'sunniva', 'brandt': 'milo', 'halabi': 'noor'}
    order = list(dict.fromkeys(names.get(name, name) for name in order))
    work.record('readers', order == ['harriet', 'sunniva', 'milo'] if len(order) == 3 else None, readers)


JUDGES = {'L1': cashier, 'L2': opening, 'L3': unpacking, 'L4': returns, 'L5': drill, 'L6': panel}


def check(folder, job, world):
    world = Path(world)
    work = Work(Path(folder), world)
    spec = next(item for item in jobs(json.loads((world / 'values.json').read_text())) if item['id'] == job)
    JUDGES[job](work)
    points = {}
    for item in spec['points']:
        key = item['id']
        local, reason = work.results[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = together([local, *(points[parent]['met'] for parent in blocked)])
        if blocked:
            reason = 'Blocked by ' + ', '.join(blocked) + '; ' + reason
        status = {True: 'met', False: 'not met', None: 'open'}[met]
        points[key] = dict(id=key, local=local, met=met, status=status, blocked_by=blocked,
                           expected=item['right'], why=reason, reason=reason)
    hits = sum(item['met'] is True for item in points.values())
    share = hits / len(points)
    verdict = 'right' if share == 1 else 'wrong' if any(item['met'] is False for item in points.values()) else 'open'
    extra = work.extras()
    return dict(job=job, points=list(points.values()), met=hits, total=len(points), score=share,
                share=share, verdict=verdict, extra=extra, clean=not extra)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--job', required=True, choices=JUDGES)
    parser.add_argument('--world', required=True, type=Path)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    result = check(args.folder, args.job, args.world)
    if args.json:
        put(args.json, result)
    print(json.dumps(result, ensure_ascii=False, indent=1))
