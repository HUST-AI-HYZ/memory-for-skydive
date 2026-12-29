"""Copy the short Friday desk and publish the long jobs in the copy only."""
import argparse
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from loop.world.readers import O, T, X
from .long import PRESS_SLIP, STOCK, bench_rows, jobs, trace_rows


def sheet(folder, title, rows, headers, widths):
    """Use Friday's own Calc styles and ODF package, without Docker or odfpy."""
    template = folder / 'repairs_01.ods'
    output = folder / f'{title}_01.ods'
    style = '{urn:oasis:names:tc:opendocument:xmlns:style:1.0}'
    with zipfile.ZipFile(template) as source, zipfile.ZipFile(output, 'w') as dest:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == 'content.xml':
                root = ET.fromstring(data)
                sheet_node = root.find('.//' + X + 'table')
                sheet_node.clear()
                sheet_node.set(X + 'name', title.capitalize())
                for size, props in zip((5, 6, 5), root.iter(style + 'table-column-properties'), strict=True):
                    props.set(style + 'column-width', f'{size}cm')
                for index in widths:
                    ET.SubElement(sheet_node, X + 'table-column', {X + 'style-name': f'co{index}'})
                for index, row in enumerate(rows):
                    line = ET.SubElement(sheet_node, X + 'table-row', {X + 'style-name': 'ro1'})
                    fmt = 'ce0' if not index else 'ce1' if index in headers else 'ce2'
                    for value in row:
                        cell = ET.SubElement(line, X + 'table-cell', {X + 'style-name': fmt})
                        if value is not None:
                            cell.set(O + 'value-type', 'string')
                            ET.SubElement(cell, T + 'p').text = value
                data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
            dest.writestr(entry, data)
    stamp = (folder / 'rooms_01.ods').stat().st_mtime
    os.utime(output, (stamp, stamp))


def build(source: Path, target: Path):
    source, target = source.resolve(), target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Use separate world folders, not one inside the other.')
    manifest = json.loads((source / 'world.json').read_text())
    values = json.loads((source / 'values.json').read_text())
    catalog = jobs(values)
    if manifest['seed'] != values['seed'] or manifest['package'] != 'loop.day2_support':
        raise ValueError('Not the matching support Friday')
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f'Not an empty destination: {target}')
    shutil.copytree(source, target, dirs_exist_ok=True)
    folder = target / 'desk/shared/documents'
    sheet(folder, 'trace', trace_rows(), {1, 5}, [0, 1, 2, 1])
    sheet(folder, 'bench', bench_rows(), {1, 4}, [0, 1, 1, 2])
    stamp = (folder / 'trace_01.ods').stat().st_mtime
    for filename, body in [('press_slip.txt', PRESS_SLIP), ('bench_stock.txt', STOCK)]:
        slip = folder / filename
        slip.write_text(body, encoding='utf-8')
        os.utime(slip, (stamp, stamp))

    def put(filename, obj):
        (target / filename).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

    put('jobs.json', {'jobs': [], 'day2': catalog})
    manifest['sha256'] = {str(path.relative_to(target)): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(target.rglob('*')) if path.is_file() and path.name != 'world.json'}
    put('world.json', manifest)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    print(build(args.source, args.target))
