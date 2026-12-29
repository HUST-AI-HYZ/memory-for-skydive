"""Build a separate long-job museum world: python -m loop.day2m.long_build FRIDAY NEW."""

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile

from .long import jobs


FILED = {
    'bills': 'M08 M13 M14 A10 A11 A17 A20 A22 A24 A32 A42 A44 A46 '
             'S000 S001 S009 S011 S016 S019 S022 S025 S028 S036 S038 S039 S047 S049',
    'opening': 'M06 M07 M11 M16 A02 A06 A14 A19 A23 A25 A27 A30 A34 A40 A43 A50 '
               'S024 S026 S029 S030 S031 S035 S040 S043 S044',
    'unpacking': 'A00 A35 A45 S008 S033',
    'returns': 'M01 M03 M17 A49 S004 S014 S015 S017 S034 S042',
    'drill': 'S045 S046',
    'panel': 'M09 A03 A21 A33 A38 S003',
}
OFFLINE = ['home/Documents/bills_January.ods', 'home/Documents/low-water/LW_guests_0[23].ods',
           'home/Documents/low-water/LW_condition_0[234].ods', 'home/Documents/low-water/LW_rooms_0[2345].ods',
           'shared/documents/rooms_4-5-6.png', 'home/Documents/low-water/LW_way-home_0[23].ods',
           'home/Documents/low-water/forms/loan-form_*.pdf', 'home/Documents/low-water/LW_insurance_0[234].ods',
           'home/Documents/low-water/LW_climate_0[234].ods', 'home/Documents/store_rooms_Thursday.ods',
           'shared/documents/river_notes*.odt', 'home/Documents/low-water/LW_wall-text_03.odt']

PROOF = [
    'When the river runs low',
    'Wall copy   /   children’s trail',
    'The Constance could carry 120 people. A crossing took ten minutes.',
    'The driest summer was 1932. People walked across the river!',
    'Once the ferry had to wait at the quay for four weeks.',
    'At most nine pilots worked on the river at a time.',
    'Production notes   /   not for the wall',
    'Source for pilot count: volunteers’ notes',
    'Beach at low tide: poster-4.jpg',
    'Rope round the post: poster-3.jpg',
    'Background paint: Reed 24',
    'Wall credit (lender and object): City Archive beside the map',
    'Readers before hanging: Milo, Noor, Sunniva',
]


def forms():
    return {
        'bill_queries': [
            ('Low Water   /   queried bills — agreed figures only',),
            ('Printer   LS-4392', 'Copies', 'Each ($)', 'Total ($)'),
            ('Booklets', None, None, None),
            ('Grale   G-3039', 'Quantity', 'Pattern letter'),
            ('Frames', None, None),
            ('Grale cost', 'Each ($)', 'Total ($)'),
            ('Frame bill', None, None),
            ('Varrow   R-7554', 'Upstairs ($)', 'Total ($)', 'Pay by'),
            ('Truck bill', None, None, None),
        ],
        'opening_chairs': [
            ('Low Water   /   opening — reserved seats',),
            ('Front row', 'Party name', 'Chairs incl. guest'),
            ('1  Aisle', None, None),
            *((f'{slot}  Next', None, None) for slot in range(2, 9)),
            ('Behind them', 'Party name', 'Chairs incl. guest'),
            *((f'Back {slot}', None, None) for slot in range(1, 6)),
        ],
        'claim_drill': [
            ('Hollin Reach   /   damp claim — practice only',),
            ('Contact', 'Policy no.', 'Extension', 'Routine: call/write'),
            ('Dagny Holt', None, None, None),
            ('One loss', 'Museum ($)', 'Insurer ($)'),
            ('$1,250', None, None),
            ('Already there', 'Mark', 'Where', 'Which blade'),
            ('Racing blades', None, None, None),
            ('Club pennant', None, None),
            ('Humidity outside limits', 'Store room no.', 'Temp °F', 'Humidity %'),
            ('First reading', None, None, None),
            ('Last reading', None, None, None),
            ('Between breaches', 'Store 1', 'Store 2', 'Store 3'),
            ('Reading 2 — RH %', None, None, None),
            ('Limits by store', '45–55%', '40–50%', '25–40%'),
        ],
    }


def sheet(template, target, rows):
    """Use the desk's four-column Calc package, retaining styles and view settings."""
    def render(index, row):
        style = 'ce0' if not index else 'ce3' if None in row else 'ce1'
        cells = []
        for value in row:
            if value is None:
                cells.append('<table:table-cell table:style-name="ce3"/>')
            else:
                cells.append(f'<table:table-cell table:style-name="{style}" office:value-type="string">'
                             f'<text:p>{escape(str(value))}</text:p></table:table-cell>')
        return '<table:table-row table:style-name="ro1">' + ''.join(cells) + '</table:table-row>'

    table = ''.join(render(index, row) for index, row in enumerate(rows))
    with ZipFile(template) as source, ZipFile(target, 'w') as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'content.xml':
                xml = data.decode()
                xml = xml[:xml.index('<table:table-row ')] + table + xml[xml.index('</table:table>'):]
                widths = iter(['6.1', '5.0', '4.8', '4.6'])
                data = re.sub(r'style:column-width="[\d.]+cm"',
                              lambda match: f'style:column-width="{next(widths)}cm"', xml).encode()
            if entry.filename in ('content.xml', 'settings.xml'):
                data = data.replace(b'table:name="Groups"', b'table:name="Low Water"')
            output.writestr(entry, data)
    os.utime(target, (template.stat().st_mtime,) * 2)


def put(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def proof(template, target, paragraphs):
    def render(index, text):
        if index in (0, 1, 6):
            style = 'Heading' if index else 'Title'
            return f'<text:h text:outline-level="1" text:style-name="{style}">{escape(text)}</text:h>'
        return f'<text:p text:style-name="Text">{escape(text)}</text:p>'

    body = ''.join(render(index, text) for index, text in enumerate(paragraphs))
    with ZipFile(template) as source, ZipFile(target, 'w') as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'content.xml':
                xml = data.decode()
                data = (xml.split('<office:text>')[0] + '<office:text>' + body + xml[xml.index('</office:text>'):]).encode()
            output.writestr(entry, data)
    os.utime(target, (template.stat().st_mtime,) * 2)


def build(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use disjoint world folders')
    meta = json.loads((source / 'world.json').read_text())
    if meta['day'] != 2 or meta['package'] != 'loop.day2m' or meta['after'] != 'long-take-01':
        raise ValueError('Expected the museum Friday')
    specs = jobs(json.loads((source / 'values.json').read_text()))
    shutil.copytree(source, target, dirs_exist_ok=target.is_dir() and not any(target.iterdir()))
    desk = target / 'desk'
    filed = set(' '.join(FILED.values()).split())
    kept = []
    for mail in json.loads((target / 'old_mails.json').read_text()):
        code = Path(mail['file']).name.split('.')[1]
        if code in filed:
            (desk / 'mail' / mail['file']).unlink()
            filed.remove(code)
        else:
            kept.append(mail)
    if filed:
        raise ValueError(f'Missing museum correspondence: {sorted(filed)}')
    put(target / 'old_mails.json', kept)
    for pattern in OFFLINE:
        for path in desk.glob(pattern):
            path.unlink()
    docs = desk / 'home/Documents'
    for name, rows in forms().items():
        sheet(docs / 'groups_January.ods', docs / f'{name}.ods', rows)
    proof(docs / 'low-water/LW_wall-text_01.odt', docs / 'river_panel.odt', PROOF)
    put(target / 'jobs.json', dict(jobs=[], day2=specs))
    put(target / 'evidence.json', dict(take=meta['after'], facts={item['id']: item['facts'] for item in specs}))
    meta['limit_minutes'] = max(item['minutes'] for item in specs)
    meta['sha256'] = {str(path.relative_to(target)): hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in sorted(target.rglob('*')) if path.is_file() and path != target / 'world.json'}
    put(target / 'world.json', meta)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    print(build(args.source, args.target))
