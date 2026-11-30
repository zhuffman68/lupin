#!/usr/bin/env python3
"""Compare saved Classic World coverage with a proposed drop pack, using a copy."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from price_lens.reference_data import ReferenceStore
from price_lens.reference_drop_notes import load_local_drop_notes
from price_lens.reference_drop_pack import MAX_PACK_BYTES, PACK_FILE, decode_drop_pack
from price_lens.reference_relations import item_crafting_sources, item_quest_sources


def coverage(store):
    pairs = set()
    gaps = []
    thin = []
    invulnerable = []
    mobs, total = store.search('monsters', limit=20_000)
    for entry in mobs:
        drops = {row['item_id'] for row in store.drops_for('monsters', entry.id) if row['item_id'] is not None}
        pairs.update((entry.id, item_id) for item_id in drops)
        if not drops:
            group = invulnerable if store.entry('monsters', entry.id)[1].get('invincible') is True else gaps
            group.append(entry)
        elif len(drops) <= 2:
            thin.append(entry)
    print(f'{len(pairs)} distinct reported item drops across {len({mob for mob, _ in pairs})}/{total} released monsters.')
    print(f'{len(thin)} monsters with one or two reported items.')
    for label, entries in (('Invulnerable entries without drops', invulnerable), ('Other monsters without reports', gaps)):
        print(f'{label} ({len(entries)})')
        for entry in entries:
            print(f'  #{entry.id}  {entry.name} (Lv. {entry.level})')
    return pairs


def item_coverage(store, pairs, *, show_missing=False):
    drop_items = {item for _, item in pairs}
    counts = Counter()
    totals = Counter()
    gaps = defaultdict(list)
    items, _ = store.search('items', limit=20_000)
    for entry, record in store.entries('items', (entry.id for entry in items), released=True).values():
        group = 'Cash' if record.get('cash') else 'non-Cash'
        totals[group] += 1
        sources = {row['method'] if row['kind'] == 'notice' else row['kind'] for row in store.sources_for(entry.id)}
        if entry.id in drop_items:
            sources.add('drops')
        if item_quest_sources(store, entry.id):
            sources.add('quests')
        if item_crafting_sources(store, entry, record):
            sources.add('crafting')
        counts.update(sources)
        if not sources:
            gaps[group].append(entry)
    for group in ('non-Cash', 'Cash'):
        print(f'{totals[group] - len(gaps[group])}/{totals[group]} released {group} items have at least one saved source.')
        if show_missing:
            for entry in sorted(gaps[group], key=lambda row: (row.category, row.name.casefold(), row.id)):
                print(f'  #{entry.id}  {entry.name} ({entry.category})')
    print('By source (may overlap)')
    for name, count in sorted(counts.items()):
        print(f'  {name}: {count}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path, help='Path to Lupin’s reference-v1.sqlite')
    parser.add_argument('--pack', type=Path, default=PACK_FILE, help='Path to the proposed drop pack')
    parser.add_argument('--items', action='store_true', help='Also audit acquisition sources by item')
    parser.add_argument('--missing', action='store_true', help='List each released item with no saved source')
    args = parser.parse_args()
    with args.pack.open('rb') as stream:
        pack = decode_drop_pack(stream.read(MAX_PACK_BYTES + 1))
    with TemporaryDirectory(prefix='lupin-drop-audit-') as folder:
        snapshot = Path(folder) / args.database.name
        with (closing(sqlite3.connect(args.database.resolve().as_uri() + '?mode=ro', uri=True)) as source,
                closing(sqlite3.connect(snapshot)) as target):
            source.backup(target)
        store = ReferenceStore(snapshot)
        # The sidecar, if present, is used for this report only and is never exported.
        store.local_drop_notes = load_local_drop_notes(args.database)
        print('Saved coverage')
        before = coverage(store)
        store.save_drop_pack(pack)
        print(f'Coverage with pack r{pack.revision} ({len(pack.rows)} monster drops, {len(pack.boxes)} box rewards, '
              f'{len(pack.notices)} other acquisition links)')
        after = coverage(store)
        print(f'{len(after - before)} new pairs, {len(before - after)} removed.')
        if args.items or args.missing:
            item_coverage(store, after, show_missing=args.missing)


if __name__ == '__main__':
    main()
