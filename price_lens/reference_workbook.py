"""Import a downloaded GMS Hub Classic World monster workbook for local use."""
import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile, TemporaryDirectory
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .domain import WORLD
from .reference_drop_notes import DROP_WORKBOOK_FILE, WORKBOOK_BYTES, WORKBOOK_REPORTS, load_drop_notes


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


def workbook_rows(path):
    index=load_drop_notes(path,max_bytes=WORKBOOK_BYTES,max_reports=WORKBOOK_REPORTS)
    return {(r['monster_id'],r['item_id']):r for (kind,_),rows in index.items()
            if kind=='monsters' for r in rows}


def fingerprint(path):
    if not path.exists():
        return None
    with path.open('rb') as stream:
        data=stream.read(WORKBOOK_BYTES+1)
    if len(data)>WORKBOOK_BYTES:
        raise ValueError('The existing workbook cache is too large')
    return hashlib.sha256(data).digest()


@dataclass(frozen=True)
class WorkbookReview:
    destination: Path
    previous: bytes | None
    content: bytes
    date: str
    total: int
    monsters: int
    added: tuple
    removed: tuple
    changed: tuple


def review_workbook(workbook,database):
    destination=database.with_name(DROP_WORKBOOK_FILE)
    previous=fingerprint(destination)
    old=workbook_rows(destination)
    if previous and not old:
        raise ValueError('Existing workbook could not be verified')
    reports=import_reports(workbook,database)
    stamp=reports[0]['checked_on']
    if old and stamp<max(r['checked_on'] for r in old.values()):
        raise ValueError('The selected workbook is older than the saved copy')
    incoming={(r['monster_id'],r['item_id']):r for r in reports}
    data=json.dumps(dict(schema_version=1,market=WORLD,reports=reports),ensure_ascii=False,
                    separators=(',',':')).encode('utf-8')
    if len(data)>WORKBOOK_BYTES:
        raise ValueError('Imported notes exceed the local file size limit')
    def labels(keys,source):
        return tuple(sorted(f"{source[k]['monster_name']} → {source[k]['item_name']}" for k in keys))
    changed=[key for key in old.keys() & incoming.keys()
             if any(old[key].get(field,False)!=incoming[key].get(field,False)
                    for field in ('monster_name','item_name','quest'))]
    return WorkbookReview(destination,previous,data,stamp,len(incoming),
                          len({k[0] for k in incoming}),labels(incoming.keys()-old.keys(),incoming),
                          labels(old.keys()-incoming.keys(),old),labels(changed,incoming))


WORKBOOK_URL='https://gms-hub.com/xlsx/monsters-en.xlsx'


def fetch_workbook(database, fetch, guard=lambda:None):
    """Download a single published English workbook for a local review."""
    guard()
    raw=fetch(WORKBOOK_URL)
    guard()
    if not isinstance(raw,bytes) or not raw.startswith(b'PK') or len(raw)>WORKSHEET_LIMIT:
        raise ValueError('No valid workbook received')
    with TemporaryDirectory(prefix='lupin-workbook-') as temp:
        path=Path(temp)/'monsters-en.xlsx'
        path.write_bytes(raw)
        return review_workbook(path,database)


def apply_workbook(review,guard=lambda:None):
    guard()
    destination=review.destination
    with NamedTemporaryFile(dir=destination.parent,delete=False) as output:
        temporary=Path(output.name)
        try:
            output.write(review.content)
            output.close()
            verified=workbook_rows(temporary)
            if len(verified)!=review.total:
                raise ValueError('Some workbook entries did not pass validation')
            if fingerprint(destination)!=review.previous:
                raise ValueError('Saved workbook changed during review')
            guard()
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path, help='Downloaded English monster workbook (.xlsx)')
    parser.add_argument('database', type=Path, help='Path to Lupin’s reference-v1.sqlite')
    parser.add_argument('--dry-run', action='store_true', help='Validate and count without saving')
    args = parser.parse_args()
    try:
        review=review_workbook(args.workbook,args.database)
        if not args.dry_run:
            apply_workbook(review)
    except (OSError, ValueError, KeyError, sqlite3.Error, BadZipFile, ElementTree.ParseError) as error:
        parser.exit(1, f'Workbook import failed. {error}\n')
    print(f'{review.total:,} matched drops across {review.monsters:,} monsters. '
          f'{len(review.added)} added, {len(review.changed)} changed, {len(review.removed)} removed.')


if __name__=='__main__':
    main()
