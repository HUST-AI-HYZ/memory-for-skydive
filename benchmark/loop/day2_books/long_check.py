"""Judge one long handover from the Friday end state, without a model or action trace."""

import argparse
import json
import re
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from loop.books.draw import SUPPLIERS
from loop.world.readers import lines, ods_rows

from .check import ALL, Work
from .long import collections, dispatch, jobs, spring
from .long_build import forms, put


def norm(value):
    return ' '.join(re.findall(r'[a-z0-9]+', str('' if value is None else value).lower()))


def equals(value, target):
    if isinstance(target, str):
        return norm(value) == norm(target)
    if isinstance(value, (int, float)):
        return abs(target - value) < .005
    text = str(value).strip().lower().replace('\xa0', ' ')
    match = re.fullmatch(r'(?:usd\s*|\$\s*)?(\d{1,3}(?:,\d{3})+|\d+)([.,]\d+)?'
                         r'\s*(?:usd|dollars?|sets?|pieces?|pallets?|runs?|trips?|hives?)?', text)
    if not match:
        return False
    number = match[1].replace(',', '') + (match[2] or '').replace(',', '.')
    return abs(float(number) - target) < .005


def current_day(value):
    text = norm(value)
    return bool(re.fullmatch(r'(?:(?:fri(?:day)? )?(?:(?:jan(?:uary)?|0?1) 15(?:th)?|15(?:th)? '
                             r'(?:jan(?:uary)?|0?1))(?: (?:20)?27)?|2027 01 15|today)', text))


def get_cell(row, index):
    return row[index] if len(row) > index else None


class Evidence(Work):
    def __init__(self, folder, world):
        super().__init__(folder, world)
        self.new = [path for path in self.new if not path.startswith('home/.thunderbird/')]
        self.used = set()
        self.used_rows = set()
        self.used_mail = set()
        self.findings = {}

    def record(self, key, passed, detail):
        self.findings[key] = passed, detail

    def select(self, kind, matches, label):
        rows = [row for row in self.rows(kind) if matches(row)]
        if not rows:
            return {}, f'No {label} on {kind}'
        self.used_rows.add(id(rows[0]))
        if len(rows) > 1:
            return {}, f'{len(rows)} entries for {label} on {kind}; expected one'
        return rows[0], f'{kind}: {json.dumps(rows[0], ensure_ascii=False)}'

    def extras(self):
        self.beside(mails=False, lists=(), but=tuple(self.used))
        for kind in ALL:
            for row in self.rows(kind):
                if id(row) not in self.used_rows:
                    self.more(kind, json.dumps(row))
        for mail in self.sent:
            if mail['id'] not in self.used_mail:
                self.more('mail', self.quote(mail))
        original = json.loads((self.world / 'desk/site.json').read_text())
        for key in ('bookings', 'truck'):
            if self.site.get(key) != original.get(key):
                self.more(key, json.dumps(self.site.get(key)))


class Form:
    """Find a saved form by its contents. Never assemble a passing sheet from fragments."""
    def __init__(self, work, name):
        self.work = work
        self.rows = {}
        self.name = name
        self.issue = None
        template = forms()[name]
        labels = {norm(row[0]) for row in template if None in row}
        candidates = []
        unreadable = []
        for path in sorted(work.new + work.changed):
            if not path.lower().endswith('.ods'):
                continue
            try:
                rows = ods_rows(work.at / path)
            except (BadZipFile, ParseError, KeyError, AttributeError, TypeError, ValueError, OSError):
                unreadable.append(path)
                continue
            found = {norm(row[0]) for row in rows if row}
            if norm(template[0][0]) in found or len(labels & found) >= 2:
                version = re.search(r'(\d+)\D*$', Path(path).stem)
                rank = int(version[1]) if version else 0
                candidates.append((rank, path, rows))
        if not candidates:
            if unreadable:
                self.issue = 'Cannot read ' + ', '.join(unreadable)
            return
        candidates.sort(reverse=True)
        rank, self.name, rows = candidates[0]
        if any(version == rank and other != rows for version, _, other in candidates[1:]):
            self.issue = 'Conflicting saved copies: ' + ', '.join(item[1] for item in candidates)
            return
        work.used.add(self.name)
        fixed = [tuple(map(norm, row)) for row in template if None not in row]
        widths = {norm(row[0]): len(row) for row in template if None in row}
        for row in rows:
            if not row:
                continue
            label = norm(row[0])
            if label in labels:
                self.rows.setdefault(label, []).append(row)
                if len(row) > widths[label]:
                    work.more('additional cells', f'{self.name}: {row}')
            elif tuple(map(norm, row)) in fixed:
                fixed.remove(tuple(map(norm, row)))
            else:
                work.more('changed or additional row', f'{self.name}: {row}')
        for row in fixed:
            work.more('missing original row', f'{self.name}: {row}')

    def test(self, key, *checks):
        if self.issue:
            self.work.record(key, None, self.issue)
            return
        details = []
        passed = True
        for label, index, target in checks:
            rows = self.rows.get(norm(label), [])
            if len(rows) != 1:
                details.append(f'{label}: {len(rows)} matching rows')
                passed = False
                continue
            value = get_cell(rows[0], index)
            details.append(f'{label} {chr(65 + index)}={value!r}')
            if not (target(value) if callable(target) else equals(value, target)):
                passed = False
        self.work.record(key, passed, self.name + ': ' + '; '.join(details))


def spring_end(work):
    order = spring(work.v)
    form = Form(work, 'spring_run')
    form.test('run', ('One of each per set', 1, order['count']))
    form.test('cut', ('One of each per set', 2, lambda value: norm(value) in
                      {prefix + order['letter'].lower() for prefix in ('', 'letter ', 'roof ')}))
    form.test('split', ('Complete sets', 1, order['first']),
              ('Complete sets', 2, order['count'] - order['first']))
    for key, label in [('roof', 'Halloway Metal roofs'), ('feeder', 'Penrick zinc feeders')]:
        form.test(key + 's', (label, 1, order[key]), (label, 2, order['count'] * order[key]))
    for firm, reference in [('metal', 'HM-4816'), ('penrick', order['reference'])]:
        row, reason = work.select('payments', lambda entry: entry['payee'] == SUPPLIERS[firm], SUPPLIERS[firm])
        if not row:
            work.record(firm, False, reason)
            continue
        second = norm(row['second'])
        checks = {
            'sum': equals(row['sum'], order[firm]),
            'reference': (re.findall(r'\d+', row['reference']) == re.findall(r'\d+', reference)
                          and (firm != 'metal' or re.search(r'(?i)\bHM\W*4816\b', row['reference']))),
            'account': re.findall(r'\d+', row['account']) == [str(work.v['threads']['account'][firm])],
            'day': current_day(row['day']),
            'second': second in ('ambrose', 'skelding', 'ambrose skelding', 'a skelding'),
        }
        failed = [name for name, passed in checks.items() if not passed]
        work.record(firm, not failed, reason + ('; wrong ' + ', '.join(failed) if failed else ''))


AMOUNT = re.compile(r'(?<![\w.])\$?\s*(\d{2,}(?:[.,]\d{1,2})?)(?!\w|[.,]\d)')
UNIT = re.compile(r'\b(?:unit|each|apiece|ea|per\s+(?:cottage\s+)?hive|a hive|one hive|price|rate)\b|/\s*hive\b')
BALANCE = re.compile(r'\b(?:owes?|collect|balance|outstanding|due|left|remaining|to pay|still to come)\b')


def handoff(text, buyer, order):
    """Two amounts, one buyer. Check explicit roles, not a particular sentence template."""
    text = text.lower().replace('\xa0', ' ')
    if set(re.findall(r'\b(?:nils|nora)\b', text)) != {buyer}:
        return False
    text = re.sub(r'\b(?:march|mar\.?)\s+\d{1,2}\b|\b2027\b|\d+(?:\.\d+)?\s*%', '', text)
    amounts = {float(value.replace(',', '.')) for value in AMOUNT.findall(text)}
    if amounts != {order['due'], order['card']}:
        return False
    if order['advance'] == order['card'] and re.search(r'\b(?:paid|deposit|advance|credited)\b', text):
        if not UNIT.search(text):
            return False
    if re.search(r'\b(?:not|instead of|don.t|wrong|cancelled)\s*[:$]?\s*\d', text):
        return None
    for clause in re.split(r'[;\n|]|[,.](?!\d)|\band\b', text):
        found = AMOUNT.findall(clause)
        if len(found) == 2:
            unit, balance = UNIT.search(clause), BALANCE.search(clause)
            if unit and balance:
                first = 'card' if unit.start() < balance.start() else 'due'
                if not equals(found[0], order[first]):
                    return False
        if len(found) != 1:
            continue
        unit, balance = UNIT.search(clause), BALANCE.search(clause)
        if bool(unit) != bool(balance):
            if not equals(found[0], order['card' if unit else 'due']):
                return False
    return True


def gate_slip(work, buyer, order):
    candidates = []
    for path in sorted(work.new + work.changed):
        if not path.startswith('shared/') or Path(path).suffix.lower() in ('.ods', '.png', '.pdf'):
            continue
        source = work.at / path
        if source.stat().st_size > 1_000_000:
            continue
        text = '\n'.join(lines(source))
        if not text and not source.read_bytes().startswith(b'PK'):
            text = source.read_text(encoding='utf-8', errors='replace')
        if re.search(r'(?i)\b(?:nils|nora|haverley)\b', text):
            candidates.append((path, text))
    if not candidates:
        work.record('yusuf', False, 'No Haverley slip in shared')
        return
    if len({norm(text) for _, text in candidates}) > 1:
        work.record('yusuf', None, 'Conflicting shared slips: ' + ', '.join(path for path, _ in candidates))
        return
    path, text = candidates[0]
    work.used.add(path)
    work.record('yusuf', handoff(text, buyer, order), f'{path}: {text[:360]}')


def sales_mail(work, buyer, order):
    sent = [mail for mail in work.sent if 'ros' in mail['who'] and
            re.search(r'(?i)\b(nils|nora|haverley)\b', mail['subject'] + ' ' + mail['text'])]
    if len(sent) != 1:
        work.record('ros', False, f'{len(sent)} Haverley mails to Ros; expected one')
        return
    mail = sent[0]
    work.used_mail.add(mail['id'])
    private = mail['who'] == ['ros'] and not mail['bcc']
    if not private or mail['files']:
        work.more('additional recipients or files', str((mail['who'], mail['bcc'], mail['files'])))
    text = mail['subject'] + '\n' + re.sub(r'(?m)^>.*$', '', mail['text'])
    work.record('ros', private and handoff(text, buyer, order), work.quote(mail))


def collection_end(work):
    form = Form(work, 'march_counter')
    buyers = collections(work.v)
    form.test('promise', ('Net per hive ($)', 2, buyers['nora']['price']))
    bay = work.v['bay']['roofs'].lower()
    form.test('tin', ('Tin — bay if applicable', 1, lambda value: norm(value) in ('', 'na', 'n a', 'none', 'no')),
              ('Tin — bay if applicable', 2, lambda value: norm(value) in (bay, 'bay ' + bay)))
    for index, buyer in enumerate(('nils', 'nora'), 1):
        order = buyers[buyer]
        checks = [('Paid ahead ($)', index, order['advance']), ('Balance incl. tax ($)', index, order['due'])]
        if buyer == 'nils':
            checks.append(('Net per hive ($)', index, order['price']))
        form.test(buyer, *checks)
        if order['staff'] == 'yusuf':
            gate_slip(work, buyer, order)
        else:
            sales_mail(work, buyer, order)


def dispatch_end(work):
    form = Form(work, 'abbey_run')
    load = dispatch(work.v)
    form.test('pallets', ('Cottage hives', 1, load['pallets']))
    form.test('arch', ('Abbey arch', 1, lambda value: equals(value, load['limit']) or
                       norm(value) in ('nine', 'nine feet', '9 ft', '9 feet', '9 foot', '9 0')))
    form.test('driver', ('Abbey arch', 2, load['driver']))
    form.test('truck',
              ('Cottage hives', 2, lambda value: norm(value) in (load['size'], load['size'] + ' truck',
                                                                load['size'] + ' 4 pallets', '4 pallets')),
              ('Carrow Freight', 1, load['trips']), ('Carrow Freight', 2, load['rate']),
              ('Total freight ($)', 1, load['total']))
    freight = r'\b(?:carrow|abbey|osmere|dunley|freight|hives?|delivery|haulage|transport|c\W*5084)\b'
    line, reason = work.select('journal', lambda entry: re.search(freight, entry['text'], re.I), 'abbey freight')
    posted = bool(line) and line['account'] == load['journal'] and equals(line['sum'], load['total'])
    work.record('posting', posted, reason)
    row, reason = work.select('payments', lambda entry: entry['payee'] == SUPPLIERS['carrow'], 'Carrow')
    valid = bool(row) and re.findall(r'\d+', row['account']) == [str(load['account'])]
    work.record('bank', valid, reason)
    reference = set(norm(row.get('reference')).split())
    paid = (bool(row) and equals(row['sum'], load['total']) and current_day(row['day'])
            and 'dunley' in reference and bool({'trip', 'trips'} & reference))
    work.record('transfer', paid, reason)


JUDGES = {'L1': spring_end, 'L2': collection_end, 'L3': dispatch_end}


def check(folder, job, world):
    work = Evidence(Path(folder), Path(world))
    spec = next(item for item in jobs(work.v) if item['id'] == job)
    JUDGES[job](work)
    work.extras()
    points = {}
    for item in spec['points']:
        key = item['id']
        own, reason = work.findings[key]
        blocked = [parent for parent in item['depends'] if points[parent]['met'] is not True]
        met = own
        if blocked:
            met = False if own is False or any(points[parent]['met'] is False for parent in blocked) else None
            reason = 'Depends on ' + ', '.join(blocked) + '; ' + reason
        status = {True: 'met', False: 'not met', None: 'open'}[met]
        points[key] = dict(id=key, met=met, status=status, why=reason, expected=item['right'],
                           local=own, blocked_by=blocked)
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
