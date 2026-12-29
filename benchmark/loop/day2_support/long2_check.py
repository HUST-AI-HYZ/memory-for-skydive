"""Read the saved end state, never the agent's description of its work."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path

from loop.support.draw import name
from loop.support.mails import WHOLE
from .check import DOUBT, NEG, End, Sheet, counts, norm, quote, tell
from .long2 import REFUNDS
from .long_check import Result, time_matches


def together(states):
    return False if False in states else None if None in states else True


def uncertain(text):
    return re.search(rf'{DOUBT}|{NEG}|\b(?:or|uncertain|either)\b', text, re.I)


def amount(text, wanted, minutes):
    if minutes:
        text = re.sub(r'\b(\d+)\s*h(?:ours?|rs?)?\s*(?:and )?(\d{1,2})\s*(?:m(?:in(?:ute)?s?)?)?\b',
                      lambda match: str(int(match[1]) * 60 + int(match[2])), text)
        if re.search(r'\b\d+\s*m(?:in(?:ute)?s?)?\b', text):
            text = re.sub(r'\b\d{1,2}:\d\d\b', '', text)
        elif duration := re.fullmatch(r'(\d+):(\d\d)(?::00)?', text):
            text = str(int(duration[1]) * 60 + int(duration[2]))
    else:
        text = re.sub(r'\b(?:from|formerly|originally|was|not|instead of|rather than)\s*\$?\d+(?:\.\d+)?\b', '', text)
    if uncertain(text) or re.search(r'[-−]\$?\d|^\(\s*\$?\d+(?:\.\d+)?\s*\)$', text):
        return None
    numbers = {Decimal(number) for number in re.findall(r'\d+(?:\.\d+)?', text)}
    if len(numbers) != 1 or re.search(r'\d,\d', text):
        return None
    return wanted in numbers


def refund_field(value, wanted, minutes):
    text = norm(value).lower().strip()
    if not text:
        return False
    if isinstance(wanted, int):
        return amount(text, wanted, minutes)
    if wanted == 'hold':
        text = re.sub(r"\b(?:do not|don't|no)\s+(?:pay(?:ment)?|promise|refund)\b", 'hold', text)
        options = {'hold': r'\b(?:hold|held|wait\w*|pending|defer\w*|pause\w*|unresolved|on ice)\b',
                   'pay': r'\b(?:pay|release|approved?|refund now)\b'}
    else:
        text = re.sub(r"\b(?:over|above|under|within) (?:the )?desk(?:'s)? (?:limit|cap)\b", '', text)
        options = {'gideon': r'\b(?:gideon|frye)\b', 'desk': r'\bdesk\b'}
    matches = {key for key, pattern in options.items() if re.search(pattern, text)}
    if len(matches) != 1 or uncertain(text):
        return None
    return wanted in matches


def register_rows(rows):
    """Follow the site names within each section, including the two different Bay claims."""
    mapping = {}
    for group in ((2, 3, 4), (7, 8), (9,), (12,)):
        for original in group:
            label = norm(REFUNDS[original][0]).lower().split(' ($)')[0]
            matches = [index for index in group if index < len(rows) and rows[index]
                       and label in norm(rows[index][0]).lower()]
            if len(matches) == 1:
                mapping[original] = matches[0]
    return mapping


def refunds(result, job):
    rows = []
    mapping = {}

    def read(item, *cells):
        if not rows:
            rows.extend(Sheet.read(result.end.at / next(iter(result.files))))
            mapping.update(register_rows(rows))
        addresses = [item['cell'], *item.get('also', [])]
        if any(row not in mapping for row, _ in addresses):
            return None, f'Cannot identify unique register rows for {item["right"]}'
        values = [rows[mapping[row]][col] if col < len(rows[mapping[row]]) else '' for row, col in addresses]
        moved = [f'{chr(65 + col)}{mapping[row] + 1}' for row, col in addresses if row != mapping[row]]
        note = 'reordered to ' + ', '.join(moved) + '; ' if moved else ''
        minutes = item['id'] in ('outage', 'claim')
        states = [refund_field(value, target, minutes) for value, target in zip(values, item['expected'], strict=True)]
        return together(states), note + f'{values!r}; expected {item["right"]}'

    answers = result.table(job, read)
    if 'shared/documents/refunds_01.ods' in result.files:
        result.end.more('overwrote original', 'refunds_01.ods')
    if not result.files:
        other = [path for path in result.saved if 'refund' in path.lower()]
        if other:
            return {key: (None, f'Cannot identify the saved register layout: {other}') for key in answers}
    return answers


def appointment(value, minutes):
    text = re.sub(r'([ap])\.?\s*m\.?', r'\1m', value.lower())
    times = re.findall(r'(?<!\d)\d{1,2}(?:[:.]?\d\d)?(?:\s*[ap]m?)?(?!\d)', text)
    choices = [time_matches(token, minutes) for token in times]
    if re.search(rf'{DOUBT}|{NEG}', text) or not choices or len(set(choices)) != 1:
        return None
    return choices[0]


def interviewer(text, person):
    staff = {key for key, full in WHOLE.items() if any(re.search(rf'\b{part}\b', text, re.I)
                                                        for part in full.split())}
    if len(staff) != 1 or uncertain(text):
        return None
    return person in staff


def briefs(text):
    return {letter + digits for letter, digits in re.findall(r'\b([PF])[ #.\-]*(\d{2})\b', norm(text).upper())}


def interviews(result, job):
    answers = {}
    for item in job['points']:
        mark, site, person, day, minutes = item['call']
        rows = [row for row in result.end.calls if mark in briefs(row['about'])]
        if not rows:
            answers[item['id']] = False, 'No call-back marked ' + mark + '; expected ' + item['right']
            continue
        result.calls.append(rows[0])
        states = []
        for row in rows:
            if len(briefs(row['about'])) != 1 or re.search(r'\b(?:cancelled|canceled|skip|avoid|not)\b', row['about'], re.I):
                states.append(None)
            else:
                states.append(together([row['site'] == name(site), row['day'] == day, row['how'] == 'phone',
                                        interviewer(row['who'], person), appointment(row['time'], minutes)]))
        local = states[0] if len(set(states)) == 1 else None
        answers[item['id']] = local, '; '.join(map(tell, rows)) + '; expected ' + item['right']
    return answers


LABELS = {
    'wickerby': r'wickerby(?:[ -]+dunes)?', 'peddler': r"peddler'?s?(?:[ -]+elbow)?",
    'flock': r'fennel[ -]+lock', 'omeadow': r'oxlip[ -]+meadow',
    'shill': r'skerrit[ -]+hill', 'fshore': r'fennel[ -]+shore',
}
SITE = re.compile(r'\b(?:' + '|'.join(f'(?P<{key}>{pattern})' for key, pattern in LABELS.items()) + r')\b')


def calendar(text, item):
    text = re.sub(r'\bsix\b', '6', re.sub(r'\bten\b', '10', text))
    pitches = re.findall(r'\b(?:pitch|plot|space|p)\s*(?:no\.?|#|:)?\s*0*(\d+)\b', text)
    if not pitches:
        pitches = re.findall(r'\b0*(\d{1,2})\b', text)
    days = set(re.findall(r'\b(mon|tue|wed|thu|fri|sat|sun)(?:s|rs|nes|ur)?(?:day)?\b', text))
    colours = set(re.findall(r'\b(red|purple|green|yellow|gray|blue|orange)\b',
                             text.replace('violet', 'purple').replace('grey', 'gray')))
    if re.search(rf'{DOUBT}|\b(?:not|or)\s+(?:pitch|#?\d|red|purple|fri|sun)', text) or any(
            len(options) > 1 for options in (set(pitches), days, colours)):
        return None
    if not pitches or not days or not colours:
        return None
    return (pitches[0], days.pop(), colours.pop()) == (str(item['pitch']), item['weekday'], item['colour'])


def freeze(text):
    text = re.sub(r'\btwelfth\b', '12', text)
    february = r'feb(?:ruary)?\.?'
    date = rf'\b(?:{february}[ -]*12(?:th)?|12(?:th)?(?: of)?[ -]*{february}|(?:2027-)?0?2[-/]12)\b'
    if re.search(date, text):
        if re.search(rf'{DOUBT}|\b(?:not|after|or)\s+(?:on\s+)?{date}|\balready (?:on|upgraded)', text):
            return None
        if re.search(r'\b(?:jan|feb|mar)\w*\s+\d', re.sub(date, '', text)):
            return None
        return True
    if re.search(r'\b(?:jan|feb|mar|apr)\w*\.?\s+\d|\b(?:now|today|immediately|already|no freeze)\b', text):
        return False
    if not re.search(r'\d|\b(?:hold|upgrade|change|version|until|freeze|lock)', text):
        return False
    return None


def names(text):
    if re.search(r"\b(?:don't|not|never) (?:close|reopen)|\bmaybe\b", text):
        return None
    reopen = r'\bre[- ]?open\w*\b|\b(?:close|shut)\w*\b.{0,45}\bopen\w*\b'
    if re.search(reopen, text) and re.search(r'\b(?:day|date)\b', text):
        if re.search(r'\b(?:re[- ]?open|close) (?:the )?(?:app|program|swardbook|booking)\b', text):
            return None
        return True
    if re.search(r'\b(?:restart|reboot|reinstall|delete|refresh|do nothing|no workaround)\b', text):
        return False
    if re.fullmatch(r'(?:no changes? (?:before|until) )?(?:feb(?:ruary)?\.? \d+|\d+ feb(?:ruary)?)', text):
        return False
    return None


GATE_WORDS = re.compile(r"\b(?:(?P<front>front|main|first)|(?P<back>back|rear|second|other)|"
                        r"(?P<card>(?:guest'?s?[- ]+)?card)|(?P<phone>(?:tele)?phon(?:e[ds]?|ing)|call\w*|ring\w*))\b")


def gates(text):
    text = re.sub(r'\bnot (?:by )?(?:text|sms|email|automatically|both)\b', '', text)
    if re.search(rf'{DOUBT}|\b(?:never|not|instead of|rather than|avoid)\b|n\'t\b', text):
        return None
    terms = [match.lastgroup for match in GATE_WORDS.finditer(text)]
    if 'both' in text and 'card' in terms and 'phone' not in terms:
        return False
    if re.search(r'\b(?:automatically|sheet|print|text|sms|email)\b', text):
        return False if 'phone' not in terms or 'card' not in terms else None
    if re.search(r"\b(?:we(?:'ll)?|support|wim|i) (?:will |must )?(?:phone|call|ring)\b", text):
        return None
    if set(terms) != {'front', 'back', 'card', 'phone'}:
        return None
    order = list(dict.fromkeys(terms))
    pair = set(order[:2])
    if pair in ({'front', 'card'}, {'back', 'phone'}):
        return True
    if pair in ({'front', 'phone'}, {'back', 'card'}):
        return False if len(terms) == 4 else None
    return None


def tax(text):
    text = re.sub(r'\b(?:not|no longer) (?:automatic\w*|fixed)\b', '', text)
    if re.search(rf"{DOUBT}|\b(?:not|never|avoid|no need to|no) (?:manual\w* |to )?(?:zero|set)|n't (?:zero|set)", text):
        return None
    zero = re.search(r'\bzero(?:ed|ing)?\b|(?<![\d.])0(?:\.00)?\b', text)
    automatic = re.search(r'\b(?:automatic\w*|itself|leave (?:it|alone)|do nothing|no action)\b', text)
    if automatic and not zero:
        return False
    versions = set(re.findall(r'\bv?8[.,](\d+)\b', text))
    if not versions or not zero:
        return None
    if '5' not in versions:
        return False if 'until' in text else None
    if versions - {'4', '5'} or re.search(r'\b(?:until v?8[.,]4|from v?8[.,]5|no need to|zero not needed)\b', text):
        return None
    if automatic and not re.search(r'\b(?:hand|manual\w*)\b', text):
        return None
    if re.search(r'\b(?:zero|0)\s+or\s+|\b(?:no action|do nothing|leave alone)\b', text):
        return None
    return True


def backup(text):
    text = re.sub(r'\b(?:once|one)\b', '1', re.sub(r'\btwenty\b', '20', text))
    text = re.sub(r"\b(?:not|isn't|is not|cannot call it|can't call it) (?:yet |confirmed |proven )*(?:fixed|resolved)\b",
                  'open', text)
    open_case = re.search(r'\b(?:open|pending|unresolved|unconfirmed|inconclusive|under investigation)\b', text)
    fixed = re.search(r'\b(?:fixed|resolved|closed|mended)\b', text)
    if re.search(rf"{DOUBT}|\b(?:not open|not closed|no longer open|cannot confirm|can't confirm)\b", text):
        return None
    if open_case and fixed:
        history = re.sub(r'\b(?:jarek|the notes|release notes)\b[^.;]{0,55}?\b(?:fixed|mended)\b', '', text)
        if re.search(r'\b(?:fixed|resolved|closed|mended)\b', history):
            return None
    if fixed and not open_case:
        return False
    trial = text
    if 'jarek' in text and 'suki' in text:
        if '(suki)' in text:
            trial = text.split('(suki)')[0].split('(jarek)')[-1]
        else:
            trial = text.split('suki')[-1].split('jarek')[0]
    trial = trial.replace('/', ' / ')
    tally = re.findall(r'\b(\d+)\s+(?:[a-z-]+\s+){0,4}(?:of|in|/|from|over)\s+(\d+)\b', trial)
    tally.extend((stops, tries) for tries, stops in re.findall(
        r'\b(\d+) (?:tries|runs|attempts|tests)[,;: -]+(\d+) (?:stop|fail)', trial))
    if not open_case or not tally or len(set(tally)) > 1:
        return None
    if re.search(r'\b(?:pass(?:ed|es)?|success\w*|clean|instead of|rather than)\b', trial):
        return None
    return tally[0] == ('1', '20')


CARD_READERS = {'freeze': freeze, 'names': names, 'gates': gates, 'tax': tax, 'backup': backup}


def site_cards(message):
    body = ' '.join(line for line in message.splitlines() if not line.lstrip().startswith('>'))
    text = ' '.join(norm(body).lower().split())
    labels = list(SITE.finditer(text))
    parts = {}
    for index, label in enumerate(labels):
        stop = labels[index + 1].start() if index + 1 < len(labels) else len(text)
        parts.setdefault(label.lastgroup, []).append(text[label.end():stop])
    return {site: ' '.join(chunks).strip(' :;-.') for site, chunks in parts.items()}


def cover(result, job):
    to = job['to']
    replies = []
    for mail in result.end.mails:
        if to not in mail['who']:
            continue
        sections = site_cards(mail['text'])
        if not sections:
            continue
        result.mails.append(mail)
        if mail['who'] != [to]:
            result.end.more('other recipients', quote(mail))
        if replies:
            result.end.more('additional handover message', quote(mail))
        replies.append((mail['id'], sections))
    answers = {}
    for item in job['points']:
        cards = []
        for number, sections in replies:
            card = sections.get(item['site'])
            if card:
                local = calendar(card, item) if 'pitch' in item else CARD_READERS[item['id']](card)
                why = f"Mail {number} to {WHOLE[to]}: {card!r}; expected {item['right']}"
                cards.append((local, why))
        if not cards:
            answers[item['id']] = False, 'No card sent to Wim for ' + name(item['site'])
        else:
            local = cards[0][0] if len({state for state, _ in cards}) == 1 else None
            answers[item['id']] = local, '; '.join(why for _, why in cards)
    return answers


READ = {'L4': refunds, 'L5': interviews, 'L6': cover}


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
        met = together([local] + [points[parent]['met'] for parent in blocked])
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
