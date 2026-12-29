"""Build an isolated long-job desk: python -m loop.day2_books.long_build FRIDAY NEW."""

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile

from .draw import friday
from .long import TRUCKS, jobs


ARCHIVED = {
    'Roofs, our offer', 'Feeders of zinc', 'Roofs for the spring', 'Fewer hives',
    'Mesh', 'Found', 'Spring production revised to 120 hives',
    'Smokers, and a scratch', 'Walt has got his hives', 'Two who are late',
    'The count', 'The boards, for the last time', 'The barrels, once more',
    'Your trip to Greenfold Gardens', 'Barrels', 'Our bill for your trip',
    'Our bank', 'Carrow, and the telephone',
}


def forms():
    return {
        'spring_run': [
            ('Spring run     /     workshop copy',),
            ('Whole delivery', 'Sets', 'Roof letter'),
            ('One of each per set', None, None),
            ('Reserve', 'By Easter', 'Later'),
            ('Complete sets', None, None),
            ('Cost before settlement', 'Each ($)', 'Line ($)'),
            ('Halloway Metal roofs', None, None),
            ('Penrick zinc feeders', None, None),
        ],
        'march_counter': [
            ('March collections     /     Cottage pairs',),
            ('Two apiece', 'Nils Haverley', 'Nora Haverley'),
            ('Net per hive ($)', None, None),
            ('Paid ahead ($)', None, None),
            ('Balance incl. tax ($)', None, None),
            ('Tin — bay if applicable', None, None),
        ],
        'abbey_run': [
            ('Abbey, Dunley     /     Carrow dispatch',),
            ('Access', 'Limit (feet)', 'Driver'),
            ('Abbey arch', None, None),
            ('Loading', 'Pallets in all', 'Truck size'),
            ('Cottage hives', None, None),
            ('Transport', 'Runs', 'Cost per run ($)'),
            ('Carrow Freight', None, None),
            ('Total freight ($)', None),
            ('Fleet heights, loaded', 'Size', 'Feet'),
            *(('Carrow', size.title(), str(height)) for size, height in TRUCKS.values()),
        ],
    }


def sheet(template, target, rows):
    """Reuse the Friday Calc package, its print/view settings and three cell styles."""
    def render(index, row):
        style = 'ce0' if not index else 'ce2' if None in row else 'ce1'
        cells = []
        for value in row:
            if value is None:
                cells.append('<table:table-cell table:style-name="ce2"/>')
            else:
                cells.append(f'<table:table-cell table:style-name="{style}" office:value-type="string">'
                             f'<text:p>{escape(value)}</text:p></table:table-cell>')
        return '<table:table-row table:style-name="ro1">' + ''.join(cells) + '</table:table-row>'

    with ZipFile(template) as source, ZipFile(target, 'w') as output:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'content.xml':
                xml = data.decode()
                begin = xml.index('<table:table-row ')
                end = xml.index('</table:table>', begin)
                body = ''.join(render(index, row) for index, row in enumerate(rows))
                xml = xml[:begin] + body + xml[end:]
                data = xml.replace('style:column-width="6.0cm"', 'style:column-width="7.2cm"').encode()
            output.writestr(entry, data)
    os.utime(target, (template.stat().st_mtime,) * 2)


def put(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def build(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use two disjoint world folders')
    meta = json.loads((source / 'world.json').read_text())
    values = friday(source)
    if meta['seed'] != 26842122 or meta['day'] != 2:
        raise ValueError('The evidence and correspondence are for books-take-01 only')
    shutil.copytree(source, target, dirs_exist_ok=target.is_dir() and not any(target.iterdir()))
    desk = target / 'desk'
    kept = []
    for mail in json.loads((target / 'old_mails.json').read_text()):
        if re.sub(r'^Re: ', '', mail['subject']) in ARCHIVED:
            (desk / 'mail' / mail['file']).unlink()
        else:
            kept.append(mail)
    put(target / 'old_mails.json', kept)
    books = desk / 'home/Documents/books'
    for ledger in books.glob('open_items_*.ods'):
        ledger.unlink()
    for name, rows in forms().items():
        sheet(books / 'march_hives_01.ods', books / f'{name}_01.ods', rows)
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
