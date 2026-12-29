"""Build a separate Friday world: python -m loop.day2_clinic.long_build SOURCE DEST."""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import zipfile
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from loop.world.readers import O, T, X
from loop.clinic.mails import ADDRESS
from .long import jobs


FORMS = {
    'L1': ('Day case', [
        'Biscuit, terrier • January 23',
        'Extras only. The operation itself is covered.',
        'Theatre and accounts',
        'Nurse inside X-ray (no lifting; use the rota)',
        'One X-ray picture ($)',
        'Blood for the laboratory ($)',
        'Of these charges, carry on account ($; 0 if none)',
    ]),
    'L2': ('Winter', [
        'Hobb & Linnet • HL-7471',
        'Original order: www.hobb-linnet.com/offer/H-7498',
        'Check before payment',
        'Cat sacks on bill (count)',
        'Cat sacks authorised in all (count)',
        'Dog food as ordered, before delivery ($)',
        'Credit due on cat food ($, positive amount)',
    ]),
    'L3': ('Boarding', [
        'Moss • January 15 to 18',
        'Bath already paid. One ride home with Denny.',
        'Weekend stay',
        'Dog alone on Thursday’s scales (lb)',
        'Ride with crate ($)',
        'Total for three nights and the ride ($)',
    ]),
}


def sheet(template, path, title, labels, entries=None):
    """Keep Friday's native ODS styles, settings and package, replacing the table."""
    style = '{urn:oasis:names:tc:opendocument:xmlns:style:1.0}'
    with zipfile.ZipFile(template) as source, zipfile.ZipFile(path, 'w') as dest:
        root = ET.fromstring(source.read('content.xml'))
        for prop, width in zip(root.iter(style + 'table-column-properties'), ('13cm', '7cm')):
            prop.set(style + 'column-width', width)
        table = root.find('.//' + X + 'table')
        table.clear()
        table.set(X + 'name', title)
        for column in ('co0', 'co1'):
            ET.SubElement(table, X + 'table-column', {X + 'style-name': column})
        for index, label in enumerate(labels, 1):
            row = ET.SubElement(table, X + 'table-row', {X + 'style-name': 'ro1'})
            data = [label]
            if index >= 3:
                data.append('Entry' if index == 3 else (entries or {}).get(index))
            for column, value in enumerate(data):
                cell_style = {1: 'ce0', 3: 'ce1'}.get(index, 'ce3' if column else 'ce2')
                cell = ET.SubElement(row, X + 'table-cell', {X + 'style-name': cell_style})
                if value is not None:
                    numeric = isinstance(value, (float, int))
                    cell.set(O + 'value-type', 'float' if numeric else 'string')
                    if numeric:
                        cell.set(O + 'value', str(value))
                    ET.SubElement(cell, T + 'p').text = str(value)
        for info in source.infolist():
            data = ET.tostring(root, encoding='utf-8', xml_declaration=True) if info.filename == 'content.xml' else source.read(info)
            dest.writestr(info, data)


def put(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def vans(box):
    message = EmailMessage()
    message['From'] = f"Denny Crake <{ADDRESS['denny']}>"
    message['To'] = 'Orla Tennick <desk@ollerfen-clinic.org>'
    message['Subject'] = 'The two vans'
    message['Date'] = 'Fri, 15 Jan 2027 08:12:00 +0000'
    message['Message-ID'] = '<202701150812.vans@crake-cab.com>'
    message.set_content(
        'Morning Orla,\n\nFor the collie on Monday, the ordinary van can call at a quarter past two '
        'in the afternoon. If he needs the ramp it will be a quarter to five instead. '
        'Go by the weight of the whole load as usual. His travelling crate weighs 21 pounds empty.\n\n'
        'Please send me one time and one address for the driver’s sheet.\n\nDenny\n')
    stamp = int(message['Date'].datetime.timestamp())
    name = f'new/{stamp}.V01.ollerfen'
    (box / name).write_bytes(message.as_bytes())
    os.utime(box / name, (stamp, stamp))
    return {'file': name, 'from': str(message['From']), 'to': str(message['To']),
            'subject': str(message['Subject']), 'date': str(message['Date']),
            'id': str(message['Message-ID']), 'read': False}


def build(source: Path, dest: Path):
    source, dest = source.resolve(), dest.resolve()
    if source == dest or source in dest.parents or dest in source.parents:
        raise ValueError('Use a separate destination outside the source world')
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f'Use a fresh folder: {dest}')
    manifest = json.loads((source / 'world.json').read_text())
    draw = json.loads((source / 'values.json').read_text())
    candidates = jobs(draw)
    if manifest['seed'] != draw['seed'] or manifest['day'] != 2:
        raise ValueError('Expected the Friday world')
    shutil.copytree(source, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns('mail'))
    desk = dest / 'desk'
    box = desk / 'mail'
    for part in ['cur', 'new', 'tmp', '.Sent/cur', '.Sent/new', '.Sent/tmp']:
        (box / part).mkdir(parents=True, exist_ok=True)
    old = json.loads((source / 'old_mails.json').read_text())
    kept = [item for item in old if parsedate_to_datetime(item['date']).date() <= dt.date(2027, 1, 11)]
    for item in kept:
        shutil.copy2(source / 'desk/mail' / item['file'], box / item['file'])
    kept.append(vans(box))
    put(dest / 'old_mails.json', kept)
    template = desk / 'home/Documents/Patients/asked_prices_01.ods'
    for candidate in candidates:
        target = desk / candidate['end']['sheet']
        sheet(template, target, *FORMS[candidate['id']])
        os.utime(target, (template.stat().st_mtime,) * 2)
    put(dest / 'jobs.json', {'jobs': [], 'day2': candidates})
    manifest['sha256'] = {str(path.relative_to(dest)): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(dest.rglob('*')) if path.is_file() and path != dest / 'world.json'}
    put(dest / 'world.json', manifest)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    print(build(args.source, args.dest))
