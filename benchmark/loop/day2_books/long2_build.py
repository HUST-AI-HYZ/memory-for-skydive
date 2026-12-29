"""Build a separate Friday desk: python -m loop.day2_books.long2_build FRIDAY NEW."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

from .draw import friday
from .long_build import put, sheet
from .long2 import jobs


ARCHIVED = {
    'Twice the same', 'Second $690 payment for North Gate', 'The second payment', 'Are we even?',
    'Your invoice comes back', 'I am not that kind of man', 'From Monday on',
    'Another name over the door', 'Return Greenfold gate key by January 22',
    'The box', 'The boards', 'The service of the planer', 'The yard', 'The fair in March',
    'Lasse on Wednesday', 'The boards, for the last time', 'Carrow, and the telephone',
    'Cartons, and labels', 'The proof of your label', 'The label goes into the machine',
    'What leaves us today',
}

BRIDGE = [
    ('Customer receipts / carry forward',),
    ('Thursday bank lists', 'Invoice to clear', 'Full receipt ($)'),
    ('Greenfold first', None, None),
    ('Greenfold second', None, None),
    ('City Parks total', None, None),
    ('Lower Vale', None, None),
    ('Fennock Dairy', None, None),
    ('Mill Lane', 'Bill delivery to', 'Greenfold credit ($)'),
    ('February 2 delivery', None, None),
    ('Trace only', 'Claimed ($)', 'Bank confirmed ($)'),
    ('Jasper Dray', None, None),
    ('Slip due (Jan day)', None),
]


def build(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use two disjoint folders')
    meta = json.loads((source / 'world.json').read_text())
    if (meta['seed'], meta['day'], meta['after']) != (26842122, 2, 'books-take-01'):
        raise ValueError('Use the supplied books-take-01 Friday world')
    values = friday(source)
    shutil.copytree(source, target, dirs_exist_ok=target.is_dir() and not any(target.iterdir()))
    desk = target / 'desk'
    kept = []
    for mail in json.loads((target / 'old_mails.json').read_text()):
        if re.sub(r'^(?:Re:\s*)+', '', mail['subject'], flags=re.I) in ARCHIVED:
            (desk / 'mail' / mail['file']).unlink()
        else:
            kept.append(mail)
    put(target / 'old_mails.json', kept)
    site = json.loads((desk / 'site.json').read_text())
    site['calendar'] = [row for row in site['calendar'] if row['id'] not in range(13)]
    put(desk / 'site.json', site)
    books = desk / 'home/Documents/books'
    for ledger in books.glob('open_items_*.ods'):
        ledger.unlink()
    sheet(books / 'march_hives_01.ods', books / 'bank_bridge_01.ods', BRIDGE)
    put(target / 'jobs.json', dict(jobs=[], day2=jobs(values)))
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
