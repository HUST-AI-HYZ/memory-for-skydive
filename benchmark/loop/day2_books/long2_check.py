"""Judge a Friday handover from one run folder or end-state, not the action trace."""

import argparse
import datetime as dt
import html
import json
import re
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from loop.books.draw import SUPPLIERS
from loop.long.say import day, spell
from loop.world.readers import ods_rows

from .long_build import put
from .long_check import Evidence, equals, get_cell, norm
from .long2 import diary, jobs, receipts
from .long2_build import BRIDGE


def together(results):
    if False in results:
        return False
    return None if None in results else True


def without_replaced(text, pattern):
    return re.sub(r'(?i)\b(?:not|rather than|instead of|formerly|previously|was|old|bank (?:said|showed))'
                  r'\s*[:#]?\s*(?:invoice\s*)?\$?\s*(?:' + pattern + r')', ' ', text)


def money(value, target):
    if value is None or not str(value).strip():
        return False
    if isinstance(value, (float, int)) or equals(value, target):
        return equals(value, target)
    if not target and norm(value) in ('none', 'nil', 'zero', 'nothing', 'no', 'not received', 'unconfirmed'):
        return True
    text = str(value).strip()
    if re.search(r'(?:^|\s)(?:[-−]\s*\$?\s*|\$\s*[-−])\d|^\(\$?[\d.,]+\)$', text):
        return False
    if re.fullmatch(r'[\d\s$.,+−-]+=\s*\$?[\d.,]+', text):
        return equals(text.split('=')[1].strip(), target)
    text = without_replaced(text, r'\d+(?:[.,]\d+)?')
    if not text.strip():
        return None
    amounts = re.findall(r'\d+(?:[.,]\d+)?', text)
    if not amounts or re.search(r'(?i)\b(?:not|was|old|instead|or)\b|[%?]', text):
        return None
    if all(equals(amount, target) for amount in amounts):
        return True
    return False if len(amounts) == 1 else None


def invoice(value, target):
    if not value:
        return False
    code = r'(?<!\d)(\d{2})[\s./_–—-]*(\d{3})(?!\d)'
    text = without_replaced(str(value), code)
    found = set(re.findall(code, text))
    if len(found) != 1 or re.search(r'(?i)\b(?:not|ignore)\b|\?', text):
        return None
    return tuple(target.split('-')) in found


def owner(value, target):
    text = norm(value)
    text = re.sub(r'\b(?:not|formerly|instead of|rather than) greenfold(?: gardens)?\b', '', text)
    if not text:
        return False
    if re.search(r'\b(?:not|or|formerly|was)\b', text):
        return None
    if re.search(r'\b' + norm(target) + r'\b', text):
        return True if 'greenfold' not in text else None
    return False if 'greenfold' in text else None


def slip_date(value):
    if isinstance(value, dt.date):
        return value == dt.date(2027, 1, 18)
    if value is None or isinstance(value, (int, float)):
        return value == 18
    text = norm(value)
    if not text:
        return False
    if re.fullmatch(r'(?:next )?mon(?:day)?', text):
        return True
    if re.search(day(dt.date(2027, 1, 18), bare=False), str(value).lower()):
        return None if re.search(r'\bor\b|\b20(?!27)\d\d\b', text) else True
    days = re.sub(r'\b(?:mon(?:day)?|jan(?:uary)?|2027|27|due|slip|on|by)\b', '', text)
    days = re.sub(r'(\d)(?:st|nd|rd|th)\b', r'\1', days).split()
    if days in (['18'], ['01', '18'], ['1', '18'], ['18', '1'], ['18', '01']):
        return True
    return False if len(days) == 1 and days[0].isdigit() else None


def saved_form(work):
    labels = {norm(row[0]) for row in BRIDGE if None in row}
    candidates, unknown = [], []
    for name in work.new + work.changed:
        if not name.lower().endswith('.ods'):
            if 'bank_bridge' in name.lower():
                unknown.append(name)
            continue
        try:
            rows = ods_rows(work.at / name)
        except (BadZipFile, ParseError, KeyError, AttributeError, TypeError, ValueError, OSError):
            if 'bank_bridge' in name.lower():
                unknown.append(name)
            continue
        if len(labels.intersection(norm(row[0]) for row in rows if row)) < 2:
            if 'bank_bridge' in name.lower():
                unknown.append(name)
            continue
        version = re.search(r'(\d+)$', Path(name).stem)
        candidates.append((int(version[1]) if version else 0, name, rows))
    if unknown:
        return None, 'Review alternate or unreadable file: ' + ', '.join(unknown)
    if not candidates:
        return {}, 'No saved bank bridge'
    candidates.sort(reverse=True)
    rank, name, rows = candidates[0]
    if any(other == rank and cells != rows for other, _, cells in candidates[1:]):
        return None, 'Conflicting saved versions: ' + ', '.join(item[1] for item in candidates)
    work.used.add(name)
    fixed = [list(row) for row in BRIDGE if None not in row]
    fields = {}
    for row in rows:
        if not row:
            continue
        label = norm(row[0])
        if label in labels:
            fields.setdefault(label, []).append(row)
            if len(row) > (2 if label.startswith('slip') else 3):
                work.more('extra cells', str(row))
        elif row in fixed:
            fixed.remove(row)
        else:
            work.more('other row', str(row))
    for row in fixed:
        work.more('missing heading', str(row))
    return fields, name


def bridge_end(work):
    fields, source = saved_form(work)
    for key, (left, right) in receipts(work.v).items():
        index = {'north': 2, 'mill': 3, 'parks': 4, 'vale': 5, 'dairy': 6, 'credit': 8, 'trace': 10}[key]
        labels = [BRIDGE[index][0]]
        if key == 'trace':
            labels.append(BRIDGE[11][0])
        if not fields:
            work.record(key, None if fields is None else False, source)
            continue
        rows = [fields.get(norm(label), []) for label in labels]
        detail = f'{source}: {labels}: {rows}'
        if any(len(group) != 1 for group in rows):
            work.record(key, None, 'Missing or ambiguous label: ' + detail)
            continue
        row = rows[0][0]
        first = {'credit': owner, 'trace': money}.get(key, invoice)
        results = [first(get_cell(row, 1), left), money(get_cell(row, 2), right)]
        if key == 'trace':
            results.append(slip_date(get_cell(rows[1][0], 1)))
        work.record(key, together(results), detail)


LABELS = {
    'fitter': r'planer|norbeck|fitter|planing machine',
    'insurance': r'insur\w*|shed|inspector|inspection|assessor|underwriter',
    'electric': r'electric\w*|wiring|rewir\w*|wires?|saw|sparky',
    'lantern': r'lantern|newspaper|paper|reporters?|press|journalist\w*|media|interview',
    'garage': r'van|garage|vehicle|mechanic',
    'parts': r'spares?|parts|stock|inventory|supplies',
    'tour': r'walk\s*(?:a?round|through|thru)?|tour|rounds?',
}
TEAMS = {'parts': {'hugo', 'freya'}, 'tour': {'yusuf', 'ros'}}


def topics(row):
    text = norm(row['what'])
    named = set(text.split())
    matches = {key for key, words in LABELS.items() if re.search(r'\b(?:' + words + r')\b', text)}
    if len(matches) > 1 and 'parts' in matches and 'fitter' in matches and not named & {'freya', 'hugo'}:
        matches.remove('parts')
    if matches & TEAMS.keys():
        return matches & TEAMS.keys()
    teams = {key for key, people in TEAMS.items() if people <= named}
    return teams or matches


def at_hour(row, hour):
    field = row['time'].strip().lower()
    field = re.split(r'\s*(?:[-–—]|\bto\b|\buntil\b)\s*', field, maxsplit=1)[0]
    field = re.sub(r'\bthree\b', '3', field)
    field = re.sub(r'\b\d+\s*(?:h(?:ou)?rs?|hours?|h|minutes?|mins?)\b', '', field)
    field = re.sub(r'\bnine\b', '9', field)
    text = field or row['what'].lower()
    times = set()
    clock = r'(?<!\d)([01]?\d|2[0-3])(?:[:.h]?([0-5]\d))?\s*([ap])?\.?m?\.?(?!\w)'
    for match in re.finditer(clock, text):
        hours, minutes, period = match.groups()
        if not minutes and not period and not field:
            continue
        value = int(hours)
        if period:
            value = value % 12 + (12 if period == 'p' else 0)
        elif value == 3 and hour == 15:
            value = 15
        times.add((value, int(minutes or 0)))
    if not times:
        return None if field or re.search(r'(?i)\b(?:three|nine|afternoon|morning)\b', text) else False
    if len(times) > 1:
        return None
    return (hour, 0) in times


def two_hours(text):
    durations = re.findall(r'\b(\d+(?:\.\d+)?|one|two|three|four|a couple of)[ -]*'
                           r'(h(?:ou)?rs?|hours?|h|mins?|minutes?)\b', text.lower())
    if not durations:
        return None if re.search(r'(?i)\d[:.]\d|hour|noon|until|couple|\d ?[ap]\.?m.*\d', text) else False
    matches = {amount == '120' if unit.startswith('m') else amount in ('two', '2', '2.0', 'a couple of')
               for amount, unit in durations}
    return matches.pop() if len(matches) == 1 else None


def diary_end(work):
    entries = [(row, topics(row)) for row in work.rows('calendar')]
    for key, (day, hour) in diary(work.v).items():
        matches = [row for row, tags in entries if tags == {key}]
        if len(matches) != 1:
            ambiguous = [row for row, tags in entries if key in tags or not tags]
            if ambiguous:
                work.record(key, None, 'Review calendar labels: ' + json.dumps(ambiguous))
            else:
                work.record(key, False, 'No calendar entry for ' + key)
            continue
        row = matches[0]
        work.used_rows.add(id(row))
        results = [row['day'] == day.isoformat(), at_hour(row, hour)]
        if key == 'fitter':
            in_time = re.search(r'(?i)\b(?:\d+|two)[ -]*(?:h|hrs?|hours?|mins?|minutes?)\b', row['time'])
            duration = row['what'] + (' ' + in_time[0] if in_time else '')
            results.append(two_hours(duration))
        if key in TEAMS:
            outsiders = (set(norm(row['what']).split()) & set.union(*TEAMS.values())) - TEAMS[key]
            if outsiders:
                results.append(None)
        evidence = f'Calendar: expected {day} at {hour:02}:00; ' + json.dumps(row, ensure_ascii=False)
        work.record(key, together(results), evidence)


def detail(text, wanted, alternative):
    positive = re.search(r'\b(?:' + wanted + r')\b', text)
    if positive:
        if re.search(r'\b(?:not|no|without|instead of)\s+(?:a |the )?$', text[:positive.start()]):
            return False
        return True
    other = re.search(r'\b(?:' + alternative + r')\b', text)
    return False if other else None


def artwork(text, values):
    animal = detail(text, 'fox|foxes|vulpine', 'hedgehog|hen|snail|badger|owl|hare|rabbit|bear|cat|dog|deer|bird')
    edge = r'(?:border|edge|frame|trim|outline)'
    other_color = r'(?:red|blue|black|orange|yellow|brown)'
    wrong = rf'{other_color}[ -]{edge}|{edge}(?: is|:)? {other_color}'
    border = detail(text, 'green|emerald', wrong)
    if border and re.search(wrong, text):
        border = None
    old, new = values['weight_label'], values['weight']

    def pattern(number):
        return rf'(?<!\d)(?:{number}(?:\.0+)?|{spell(number)})(?!\d)'

    weights = re.sub(pattern(old), '<old>', text)
    weights = re.sub(pattern(new), '<new>', weights)
    weights = re.sub(r'\s*(?:lbs?\b\.?|pounds?\b)', '', weights)
    if re.search(r'<\w+>\s*(?:or|/|vs\.?)\s*<\w+>\s*\?', weights):
        return None
    if '<old>' not in weights or '<new>' not in weights:
        corrected = False if re.search(r'\d\s*(?:lb|pound)', text) else None
    else:
        def direction(first, second):
            return (re.search(rf'{first}.{{0,45}}?(?:\bto\b|→|->|=>|should|must|correct(?:ed)?|needs?|now|new|with|use)'
                              rf'.{{0,20}}?{second}', weights)
                    or re.search(rf'{second}.{{0,30}}?(?:\bnot\b|instead of|rather than|from|replaces?|'
                                 rf'was|wrong|original|on the proof|misprint|'
                                 rf'proof (?:has|said|says|shows|reads)|printed)'
                                 rf'.{{0,18}}?{first}', weights))

        forward = direction('<old>', '<new>')
        backward = direction('<new>', '<old>')
        if forward and backward:
            corrected = None
        elif backward:
            corrected = False
        elif not forward and re.search(r'<\w+>\s*(?:or|/|vs\.?)\s*<\w+>', weights):
            corrected = None
        elif not forward and re.search(r'(?:correct|actual|should be|use).{0,15}<new>.{0,40}<old>', weights):
            corrected = True
        elif forward or re.search(r'<old>.{0,60}<new>', weights):
            corrected = True
        else:
            corrected = None
    return together([animal, border, corrected])


def priority(text):
    january = day(dt.date(2027, 1, 19))
    march = r'\bmar(?:ch)?\b'
    posters = r'\bposters?\b'
    if not re.search(january, text) or not re.search(march, text):
        if re.search(r'\b(?:jan(?:uary)?\.?\s+(?!19\b)\d+|posters?[^.;]{0,30}\bfeb(?:ruary)?)\b', text):
            return False
        return None
    if not re.search(posters, text):
        return None
    if re.search(r'\bnot\s+(?:' + january + '|' + march + ')', text):
        return None
    if re.search(posters + r'[^;.!?]{0,24}\bfeb(?:ruary)?\b', text):
        return None
    if (re.search(january + r'\s+(?:for (?:the )?)?' + posters, text)
            and re.search(march + r'\s+for (?:the )?(?:proof|label|changes|corrections)', text)):
        return False
    if (re.search(posters + r'[^;.!?]{0,30}?' + january, text)
            and not re.search(posters + r'[^;.!?]{0,40}?' + march, text)):
        return None if re.search(march + r'[^;.!?]{0,20}' + posters, text) else False
    return True


def cutoff(text):
    ten = (r'\b(?:10(?:[:.]00)?|ten)\s*(?:a\.?\s*m\b|in the morning|o.clock)|'
           r'\b10[:.]00\b(?!\s*p\.?m)|\b1000\s*(?:h|hrs)?\b')
    old = r'\b(?:(?:2|two)(?:[:.]00)?\s*p\.?m|14[:.]00)\b'
    ten = '(?:' + ten + r'|\b(?:cut[ -]?off|by|before|closes? at)\s*(?:is |now |: )?(?:10|ten)\b(?![.:]\d|\s*p))'
    if re.search(r'(?:used to be|formerly|was)\s*' + ten + '.{0,35}' + old, text):
        return False
    if re.search(r'\b10(?::00)?\s*p\.?m\b', text):
        return None if re.search(ten, text) else False
    if re.search(r'(?:\bnot|rather than|instead of|no longer)\s+' + '(?:' + ten + ')', text):
        return False
    if re.search(ten, text):
        contrast = r'not|instead|used to|rather|old|was|page|changed|now|from|no longer|previous|usual'
        if re.search(old, text) and not re.search(contrast, text):
            return None
        return True
    if re.search(old + r'|\b\d{1,2}(?::\d\d)?\s*[ap]\.?m\b', text):
        return False
    return None


def mail_end(work):
    candidates = [mail for mail in work.sent if 'cleo' in mail['who']]
    if len(candidates) > 1:
        related = [mail for mail in candidates if re.search(r'(?i)fair|tidewell|bruno|proof|poster|print|label',
                                                            mail['subject'] + ' ' + mail['text'])]
        if len(related) == 1:
            candidates = related
    if len(candidates) != 1:
        for key in ('proof', 'priority', 'stand', 'cutoff'):
            work.record(key, None if candidates else False, f'{len(candidates)} possible handovers to Cleo')
        return
    mail = candidates[0]
    work.used_mail.add(mail['id'])
    if mail['who'] != ['cleo'] or mail['bcc'] or mail['files']:
        work.more('other recipients or attachments', str((mail['who'], mail['bcc'], mail['files'])))
    own = re.sub(r'(?m)^\s*>.*$', '', mail['text'])
    text = ' '.join(html.unescape(mail['subject'] + ' ' + own).lower().split())
    cheese = detail(text, r'cheese\w*|fromage', r'baker\w*|bread|butcher\w*|honey|fruit')
    band = detail(text, r'brass(?:[ -]band)?|band|bandsmen', 'choir|drums|orchestra')
    checks = {'proof': artwork(text, work.v), 'priority': priority(text),
              'stand': together([cheese, band]), 'cutoff': cutoff(text)}
    for key, result in checks.items():
        explanation = {True: 'Matches', False: 'Contradicts or omits', None: 'Check wording for'}[result]
        work.record(key, result, f"{explanation} {key} in mail {mail['id']} to Cleo: {text[:800]}")


def print_end(work):
    mail_end(work)
    row, why = work.select('payments', lambda entry: entry['payee'] == SUPPLIERS['tidewell'], 'Tidewell deposit')
    if not row:
        work.record('reference', False, why)
        work.record('signer', False, why)
        return
    reference = re.findall(r'\d+', row['reference'])
    account = re.findall(r'\d+', row['account'])
    expected = str(work.v['threads']['account']['tidewell'])
    work.record('reference', reference == ['3796'] and account == [expected], why)
    signer = re.sub(r'\b(?:for|covering|instead of|in place of|not) (?:ambrose|a)(?: skelding)?\b', '',
                    norm(row['second']))
    names = set(signer.split())
    freya = bool({'freya', 'ostling'} & names)
    if freya and {'ambrose', 'skelding', 'not', 'or'} & names:
        freya = None
    date = row['day'].lower()
    correct_day = bool(re.search(day(dt.date(2027, 2, 12), bare=False), date)
                       or re.fullmatch(r'0?2[.-]12(?:[.-](?:20)?27)?', date))
    if re.search(r'\bor\b|\?|\bnot\b', date) or (not correct_day and re.fullmatch(r'12[./-]0?2(?:[./-](?:20)?27)?', date)):
        correct_day = None
    if re.search(r'\b20(?!27)\d\d\b', date):
        correct_day = False
    work.record('signer', together([freya, correct_day, money(row['sum'], 1240)]), why)


JUDGES = {'L4': bridge_end, 'L5': diary_end, 'L6': print_end}


def check(folder, job, world):
    work = Evidence(Path(folder), Path(world))
    spec = next(item for item in jobs(work.v) if item['id'] == job)
    JUDGES[job](work)
    work.extras()
    points = {}
    for item in spec['points']:
        key = item['id']
        local, why = work.findings[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = together([local] + [points[parent]['met'] for parent in blocked])
        if blocked:
            why = 'Depends on ' + ', '.join(blocked) + '; ' + why
        points[key] = dict(id=key, local=local, met=met, why=why, expected=item['right'], blocked_by=blocked,
                           status={True: 'met', False: 'not met', None: 'open'}[met])
    hits = sum(item['met'] is True for item in points.values())
    share = hits / len(points)
    verdict = 'right' if share == 1 else 'wrong' if any(item['met'] is False for item in points.values()) else 'open'
    return dict(job=job, verdict=verdict, points=list(points.values()), met=hits, total=len(points),
                score=share, share=share, clean=not work.extra, extra=work.extra)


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
