"""Make a fresh Friday desk for the second set of handovers."""
import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime
from pathlib import Path

from loop.support.mails import ME, STAFF
from .long2 import MINUTES, REFUNDS, TRIALS, WEEKEND, jobs
from .long_build import sheet


FILED = {
    'Old tickets, second round', 'Generosity', 'Before I go to lunch',
    'French invoice requests: Skerrit Hill and Hobnail Cove',
    'Number-plate field requests from two sites', 'One more on notes',
    'A receipt that somebody has lost', 'Re: A receipt that somebody has lost',
    'Tax and backup', 'I have seen it, too',
    'Hold 8.4 for Fennel Lock: no changes before February 12',
    'Season letter ready; rollout constraints and training dates',
    "Technical follow-up: Peddler's Elbow only 3 GB free",
    "4155: children's tax still present in 8.4 at Skerrit Hill",
}


def put(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def weekend_message(box):
    when = datetime(2027, 1, 15, 8, 8, tzinfo=timezone.utc)
    stamp = int(when.timestamp())
    message = EmailMessage(policy=SMTP)
    message['From'] = STAFF['wim']
    message['To'] = ME
    message['Date'] = format_datetime(when)
    message['Subject'] = 'Weekend cover'
    message['Message-ID'] = f'<{stamp}.cover@thrushwell.com>'
    message.set_content(WEEKEND)
    filename = f'new/{stamp}.F01.thrushwell'
    path = box / filename
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(message.as_bytes())
    os.utime(path, (stamp, stamp))
    return {'file': filename, 'from': str(message['From']), 'to': str(message['To']),
            'subject': str(message['Subject']), 'date': str(message['Date']),
            'id': str(message['Message-ID']), 'read': False}


def build(source: Path, target: Path):
    source, target = source.resolve(), target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use separate, non-overlapping world folders.')
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f'Not an empty destination: {target}')
    manifest = json.loads((source / 'world.json').read_text())
    values = json.loads((source / 'values.json').read_text())
    if manifest['package'] != 'loop.day2_support' or manifest['seed'] != values['seed']:
        raise ValueError('Not the matching support Friday')
    catalog = jobs(values)
    mail = json.loads((source / 'old_mails.json').read_text())
    if FILED - {entry['subject'] for entry in mail}:
        raise ValueError('Expected the unmodified Friday mailbox')
    shutil.copytree(source, target, dirs_exist_ok=True)
    desk = target / 'desk'
    for entry in mail:
        if entry['subject'] in FILED:
            (desk / 'mail' / entry['file']).unlink()
    kept = [entry for entry in mail if entry['subject'] not in FILED]
    kept.append(weekend_message(desk / 'mail'))
    put(target / 'old_mails.json', kept)
    folder = desk / 'shared/documents'
    sheet(folder, 'refunds', REFUNDS, {1, 6, 11}, [0, 1, 1, 2])
    stamp = (folder / 'rooms_01.ods').stat().st_mtime
    slip = folder / 'trials.txt'
    slip.write_text(TRIALS, encoding='utf-8')
    os.utime(slip, (stamp, stamp))
    put(target / 'jobs.json', {'jobs': [], 'day2': catalog})
    manifest['limit_minutes'] = MINUTES
    manifest['sha256'] = {str(path.relative_to(target)): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(target.rglob('*')) if path.is_file() and path.name != 'world.json'}
    put(target / 'world.json', manifest)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    print(build(args.source, args.target))
