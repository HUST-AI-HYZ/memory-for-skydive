"""Build a separate Friday desk: python -m loop.day2_clinic.long2_build SOURCE DEST."""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path

from loop.clinic.mails import ADDRESS
from .long_build import put, sheet
from .long2 import jobs


PICKUP = [
    'Second Porch • first visit',
    'Reprint the missing labels. Use the new names.',
    'Carrier labels and charges',
    'Yellow collar — cat’s name',
    'One eye shut — cat’s name',
    'Orange collar — cat’s name',
    'Yearly shots — line total ($)',
    'Chips with papers — line total ($)',
]


NIGHT = '''CAPTAIN VANE  |  Friday night  |  Staff only
Correct all five entries before use. Keep the headings.

Sitter collecting tomorrow: Mrs. Ellis
Daily drops in water: 5
Last resort (Mr. Vane’s brother): 555-0166
When a door opens he says: Hello there!
Caspar’s night extension: 71
'''


def incoming(box, person, name, minute, subject, body):
    message = EmailMessage()
    message['From'] = f'{name} <{ADDRESS[person]}>'
    message['To'] = 'Orla Tennick <desk@ollerfen-clinic.org>'
    message['Subject'] = subject
    message['Date'] = dt.datetime(2027, 1, 15, 8, minute, tzinfo=dt.timezone.utc)
    message['Message-ID'] = f'<2027011508{minute:02d}.{person}@{ADDRESS[person].split("@")[1]}>'
    message.set_content(body)
    stamp = int(message['Date'].datetime.timestamp())
    filename = f'new/{stamp}.{person}.ollerfen'
    (box / filename).write_bytes(message.as_bytes())
    os.utime(box / filename, (stamp, stamp))
    return dict(file=filename, subject=subject, date=str(message['Date']), read=False,
                id=str(message['Message-ID']), to=str(message['To']), **{'from': str(message['From'])})


def mailbox(source, dest):
    box = dest / 'desk/mail'
    for folder in ('cur', 'new', 'tmp', '.Sent/cur', '.Sent/new', '.Sent/tmp'):
        (box / folder).mkdir(parents=True, exist_ok=True)
    old = json.loads((source / 'old_mails.json').read_text())
    kept = [item for item in old if parsedate_to_datetime(item['date']).date() <= dt.date(2027, 1, 11)]
    for item in kept:
        shutil.copy2(source / 'desk/mail' / item['file'], box / item['file'])
    kept.append(incoming(box, 'maeve', 'Maeve Colley', 7, 'Second Porch carrier labels',
                         'Morning Orla,\n\nThree of the six labels came off in the rain. I’ve marked '
                         'the ones we need in porch_pickup just as they looked in my drawings. '
                         'The numbered list in Shared has the names we settled on.\n\n'
                         'We’re paying for a yearly shot for each cat and four chips with papers. '
                         'The first looks are covered by the city. Nothing else on our bill. '
                         'I’ll bring all six together as booked.\n\nMaeve\nSecond Porch\n'))
    kept.append(incoming(box, 'fern', 'Fern Oakes', 14, 'Six openings for the waiting lists',
                         'Orla,\n\nMonday, January 18, Dr. Ferriby: the big dog has dropped out. '
                         'Keep the early start he settled on yesterday. The early place and '
                         '11:20 AM are for dogs. The two cat places are 9:20 AM and 11:00 AM. '
                         'Only the five who joined his list by December 17 can make Monday.\n\n'
                         'Tuesday, January 19, Dr. Adair: 10:20 AM and 11:20 AM, either kind. '
                         'Check the book first as we’ve already fitted someone in.\n\n'
                         'Just add the six new appointments, please. I’ll ring everyone.\n\nFern\n'))
    put(dest / 'old_mails.json', kept)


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
    shutil.copytree(source, dest, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('mail', 'sitter_captain*'))
    mailbox(source, dest)
    desk = dest / 'desk'
    template = desk / 'home/Documents/Patients/asked_prices_01.ods'
    ends = {candidate['id']: candidate['end'] for candidate in candidates}
    pickup = desk / ends['L4']['sheet']
    sheet(template, pickup, 'Pickup', PICKUP)
    draft = desk / ends['L6']['draft']
    draft.write_text(NIGHT, encoding='utf-8')
    for target in (pickup, draft):
        os.utime(target, (template.stat().st_mtime,) * 2)
    put(dest / 'jobs.json', {'jobs': [], 'day2': candidates})
    manifest['limit_minutes'] = 25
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
