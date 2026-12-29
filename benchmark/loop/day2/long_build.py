"""Build a separate Friday desk: python -m loop.day2.long_build FRIDAY NEW."""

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


ARCHIVED = {
    'Print room', 'Print room: another day', 'More copies', 'Copies of the exam paper',
    '11A: who gets more time', '11A: another hour', 'One candidate less',
    '11A exam seating - Angus plan sheet 1', 'Revised 11A seating - sheet 2',
    '11A final seating revision - sheet 3', '11A Joyce withdrawn - remove desk A1',
    'The old physics books', 'The form for Abel', 'The form for Faye', 'The form for Ivo',
    'The form for Dina', 'The form for Gus', 'The form for Nell', 'The form for Cora',
    'Parents\' evening', 'Parents\' evening, a time', 'Parents\' evening, another time',
    'Cora stays at home', 'Not on the 28th',
    'Ammeters, our offer F-3087', 'Money for the ammeters', 'Less money for the ammeters',
    'Five more ammeters', 'Dead ammeters', 'Your delivery slip',
    'For everybody who marks', '8C: test and folders', 'Your test on circuits',
    'Trolley for tomorrow', 'Trolley, and February', 'New plan of the hall',
    'Plan of the hall, the last one', 'Friday: the plan has changed', 'Friday, once more',
    'Two bottles without a label', 'Three more bottles', 'One reading is off',
    'A phone on the bench', 'Revised 8C safety list - electromagnet now Year 10',
}
FILED = ('home/Documents/11A/11A_seats_0[2-5].ods', 'shared/documents/hall_11A.png',
         'home/Documents/8C/8C_trip_0[2-6].ods', 'home/Documents/8C/8C_marks_0[23].ods',
         'shared/documents/test_group-B.png', 'shared/documents/tray_slips_03.odt',
         'home/Documents/8C/8C_readings_02.ods', 'shared/documents/8C_safety_02.txt.txt',
         'home/Documents/8C/bottles_0[23].ods')

WORKSHOP = """8C    /    Lab skills    /    Teacher's card    /    February 4

Hazard quiz — give solution letter and warning for each picture
Blue cap:
Black cap:
Green cap beside key:

Circuits — write the voltage and whether our point was high or low
Repeat:

Choose the pupil who needs to read the meter instead of sorting red and green leads
Meter reader:

Name anyone allowed a phone on and with them at the bench (no reason needed)
Phone exception:
"""


def forms():
    return {
        'hall_run': ('home/Documents/11A', [
            ('11A   /   February 3   /   Hall',),
            ('Use surnames for place cards. All times local.',),
            ('Print room', 'Due (Jan day)', 'Copies incl. evening'),
            ('Paper', None, None),
            ('Porters', 'Name', 'Desk code'),
            ('Withdrawn', None, None),
            ('New cards', 'Surname'),
            ('B3', None), ('C1', None), ('C3', None), ('D5', None),
            ('Invigilators', 'Start', 'Collect'),
            ('Main sitting', None, None),
            ('Extra time', 'Both surnames', 'Collect'),
            ('Last pair', None, None),
        ]),
        'meter_check': ('shared/documents', [
            ('Fennick   /   Receiving check',),
            ('Fill every line in B. Keep C for the audit.',),
            ('Ammeters', 'Checked', 'Early estimate'),
            ('9A groups', None, '12'), ('Extra for 9C', None, '0'),
            ('Usable in store', None, '4'), ('Budget incl. post ($)', None, '300'),
            ('Each ($)', None, '—'), ('Original slip no.', None, '—'),
            ('Quantity on slip', None, '—'), ('New incl. spare', None, '8'),
            ('Post ($)', None, '—'), ('Pay incl. post ($)', None, '—'),
            ('Left over ($)', None, '—'),
        ]),
        'moderation': ('home/Documents/8C', [
            ('8C   /   Circuits   /   Moderation',),
            ('List missed questions by number, e.g. Q4 Q5.',),
            ('Late folders', 'Before (out of 20)', 'After (out of 20)'),
            ('Lena Brack', None, None), ('Faye Lund', None, None), ('Dina Rusk', None, None),
            ('Group B', 'Question number', 'Right letter'),
            ('Key change', None, None),
            ('Test sample', 'Score out of 8', 'Revisit'),
            ('Pell', None, None), ('Quill', None, None), ('Rusk', None, None), ('Tully', None, None),
        ]),
    }


def sheet(template, target, rows):
    """Reuse the desk's Calc styles, printing and view settings."""
    def render(index, row):
        style = index if index < 2 else 3 if None in row else 2
        cells = []
        for value in row:
            if value is None:
                cells.append('<table:table-cell table:style-name="ce4"/>')
            else:
                cells.append(f'<table:table-cell table:style-name="ce{style}" office:value-type="string">'
                             f'<text:p>{escape(str(value))}</text:p></table:table-cell>')
        return '<table:table-row table:style-name="ro1">' + ''.join(cells) + '</table:table-row>'

    with ZipFile(template) as source, ZipFile(target, 'w') as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'content.xml':
                xml = data.decode().replace('style:column-width="4.0cm"', 'style:column-width="6.4cm"')
                xml = xml.replace('table:name="Rooms"', 'table:name="Friday"')
                start = xml.index('<table:table-column ')
                end = xml.index('</table:table>', start)
                columns = '<table:table-column table:style-name="co0"/>' * max(map(len, rows))
                body = ''.join(render(index, row) for index, row in enumerate(rows))
                data = (xml[:start] + columns + body + xml[end:]).encode()
            output.writestr(entry, data)
    os.utime(target, (template.stat().st_mtime,) * 2)


def put(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def build(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use two disjoint world folders')
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ValueError('Destination must be new or empty')
    meta = json.loads((source / 'world.json').read_text())
    if (meta['package'], meta['day'], meta['seed']) != ('loop.day2', 2, 932596038):
        raise ValueError('Expected Friday at the school-take-01 desk')
    specs = jobs(json.loads((source / 'values.json').read_text()))
    shutil.copytree(source, target, dirs_exist_ok=True)
    desk = target / 'desk'
    kept = []
    for mail in json.loads((target / 'old_mails.json').read_text()):
        subject = re.sub(r'^(?:(?:Re|Fwd):\s*)+', '', mail['subject'], flags=re.I)
        if subject in ARCHIVED:
            (desk / 'mail' / mail['file']).unlink()
        else:
            kept.append(mail)
    put(target / 'old_mails.json', kept)
    for pattern in FILED:
        for path in desk.glob(pattern):
            path.unlink()
    for name, (directory, rows) in forms().items():
        sheet(desk / 'shared/documents/rooms_monday_01.ods', desk / directory / f'{name}_01.ods', rows)
    card = desk / 'home/Documents/8C/workshop_01.txt'
    card.write_text(WORKSHOP, encoding='utf-8')
    stamp = (desk / 'shared/documents/rooms_monday_01.ods').stat().st_mtime
    os.utime(card, (stamp, stamp))
    put(target / 'jobs.json', dict(jobs=[], day2=specs))
    meta['limit_minutes'] = 25
    meta['sha256'] = {str(path.relative_to(target)): hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in sorted(target.rglob('*')) if path.is_file() and path != target / 'world.json'}
    put(target / 'world.json', meta)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('target')
    args = parser.parse_args()
    print(build(args.source, args.target))
