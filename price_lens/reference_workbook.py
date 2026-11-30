"""Import a downloaded GMS Hub Classic World monster workbook for local use."""
import argparse
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .domain import WORLD
from .reference_drop_notes import DROP_WORKBOOK_FILE, WORKBOOK_BYTES, WORKBOOK_REPORTS


WORKSHEET_LIMIT = 4 * 1024 * 1024
XML = {'sheet': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ROOT = 'https://gms-hub.com/en/'
LINK = re.compile(r'HYPERLINK\("(https://gms-hub\.com/en/[^" ]+)","(?:Open|Item|Price)"\)')
ITEM_PATH = re.compile(r'(?:items/(\d+)-[\w-]+/|tools/market/\?item=(\d+))')
MONSTER_PATH = re.compile(r'monsters/(\d+)/')
MONSTER_LABEL = re.compile(r'(.+) Lv\.(\d+)')


def worksheet(book, number):
    member = book.getinfo(f'xl/worksheets/sheet{number}.xml')
    if member.file_size > WORKSHEET_LIMIT:
        raise ValueError('Worksheet exceeds the import size limit')
    raw = book.read(member).decode('utf-8')
    if '<!DOCTYPE' in raw or '<!ENTITY' in raw:
        raise ValueError('Unexpected XML declaration in workbook')
    table = ElementTree.fromstring(raw).find('sheet:sheetData', XML)
    if table is None:
        raise ValueError('Missing data in worksheet')
    result = []
    for row in table.findall('sheet:row', XML):
        cells = row.findall('sheet:c', XML)
        values = [''.join(node.text or '' for node in cell.findall('.//sheet:t', XML))
                  or cell.findtext('sheet:v', '', XML) for cell in cells]
        formula = cells[-1].findtext('sheet:f', '', XML) if cells else ''
        link = LINK.fullmatch(formula)
        result.append((values, link[1].removeprefix(ROOT) if link else ''))
    return result


def import_reports(workbook, database):
    if workbook.stat().st_size > WORKSHEET_LIMIT:
        raise ValueError('Workbook exceeds the import size limit')
    with ZipFile(workbook) as book:
        overview = worksheet(book, 1)
        drops = worksheet(book, 3)
    if (len(overview) < 4 or len(drops) < 4 or overview[2][0][:4] != ['Monster', 'Level', 'HP', 'EXP']
            or drops[2][0][:5] != ['Item', 'Type', 'Monsters', 'Monsters (level)', 'Lowest level']):
        raise ValueError('Expected the English GMS Hub monster workbook')
    banner = ' '.join(overview[1][0])
    stamp = re.search(r'\bas of (\d{4}-\d{2}-\d{2})\b', banner)
    if not stamp or WORLD not in banner or date.fromisoformat(stamp[1]) > date.today():
        raise ValueError('Workbook lacks a valid Classic World publication date')

    with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        monsters = {identity: (name, level, json.loads(body).get('hp')) for identity, name, level, body in db.execute(
            "SELECT id,name,level,body FROM entities WHERE kind='monsters'")}
        items = {identity: name for identity, name in db.execute("SELECT id,name FROM entities WHERE kind='items' "
                                                               "AND NOT COALESCE(json_extract(body,'$.cash'),0)")}

    seen_monsters = {}
    for cells, link in overview[3:]:
        match = MONSTER_PATH.fullmatch(link)
        if match and len(cells) >= 4 and cells[1].isdecimal() and cells[2].isdecimal():
            identity = int(match[1])
            fields = cells[0], int(cells[1]), int(cells[2])
            if monsters.get(identity) == fields:
                seen_monsters.setdefault(fields[:2], set()).add(identity)

    records = {}
    for cells, link in drops[3:]:
        match = ITEM_PATH.fullmatch(link)
        if not match or len(cells) < 5 or not cells[2].isdecimal():
            continue
        item_id = int(match[1] or match[2])
        item_name = cells[0]
        if items.get(item_id) != item_name:
            continue
        labels = cells[3].split(', ')
        if len(labels) != int(cells[2]):
            continue
        for label in labels:
            name = MONSTER_LABEL.fullmatch(label)
            ids = seen_monsters.get((name[1], int(name[2])), ()) if name else ()
            if len(ids) != 1:
                continue
            monster_id = next(iter(ids))
            record = dict(monster_id=monster_id, monster_name=name[1], item_id=item_id, item_name=item_name,
                          source_name='GMS Hub workbook · NiaDB community reports',
                          source_url=ROOT+f'monsters/{monster_id}/', checked_on=stamp[1], quest=cells[1]=='Quest')
            records[monster_id, item_id] = record
    if not records or len(records) > WORKBOOK_REPORTS:
        raise ValueError('Workbook has no matching Classic World drops or exceeds the report limit')
    return [records[key] for key in sorted(records)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path, help='Downloaded English monster workbook (.xlsx)')
    parser.add_argument('database', type=Path, help='Path to Lupin’s reference-v1.sqlite')
    parser.add_argument('--dry-run', action='store_true', help='Validate and count without saving')
    args = parser.parse_args()
    try:
        reports = import_reports(args.workbook, args.database)
        data = json.dumps(dict(schema_version=1, market=WORLD, reports=reports), ensure_ascii=False,
                          separators=(',', ':')).encode('utf-8')
        if len(data) > WORKBOOK_BYTES:
            raise ValueError('Imported notes exceed the local file size limit')
        if not args.dry_run:
            destination = args.database.with_name(DROP_WORKBOOK_FILE)
            with NamedTemporaryFile(dir=destination.parent, delete=False) as output:
                temporary = Path(output.name)
                try:
                    output.write(data)
                    output.close()
                    temporary.replace(destination)
                finally:
                    temporary.unlink(missing_ok=True)
    except (OSError, ValueError, KeyError, sqlite3.Error, BadZipFile, ElementTree.ParseError) as error:
        parser.exit(1, f'Workbook import failed. {error}\n')
    print(f'{len(reports):,} matched drops across {len({row["monster_id"] for row in reports}):,} monsters.')


if __name__ == '__main__':
    main()
