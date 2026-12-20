# Automatic database updates

The [publisher](https://github.com/zhuffman68/lupin/actions/workflows/database.yml)
checks Classic World data every six hours, at 01:23, 07:23, 13:23 and
19:23 UTC. GitHub may delay scheduled jobs. A maintainer can run it on
demand from the Actions page. Changes to the reviewed pack and collector
also trigger a check on the default branch.

The [data branch](https://github.com/zhuffman68/lupin/tree/database-data)
is independent of desktop releases. Its [review report](https://github.com/zhuffman68/lupin/blob/database-data/REVIEW.md)
lists outages, last successful checks, unknown or renamed records, conflicts
and coverage gaps. The workflow also writes a job summary and warning when
there are review candidates. The last successful publication stays live if
the job fails. Pull requests run the separate read-only review.

## How data reaches Lupin

Each publication includes a versioned manifest, a game build and a SHA-256
and size for each file. The publisher reuses unchanged OSMS files from the
previous revision. It validates the combined result in a new temporary
SQLite database before pushing one ordinary fast-forward commit. File names
use content hashes. An earlier manifest can still address its original files.
A check advances the data revision only when content changes. The last
successful check and last content publication have separate timestamps.

Compatible clients check the manifest on startup, every six hours and
through **Settings → Updates → Check for database updates**. They reuse
the verified files on disk and request only missing or changed ones.
A failed transfer, malformed record, older publication, cancelled import or
mismatched game leaves the previous database intact. Retries back off from
15 minutes to six hours. A first install can bootstrap from the direct
sources if the feed is unavailable. Images and animations remain on demand.

## What can be accepted automatically

- [OSMS Data Explorer](https://osmsdataexplorer.com/data/api/v1/README.md)
  supplies items, cash items, monsters, skills, maps, NPCs, recipes and quests.
  Map portal and render indexes are checked separately. An unexpected catalog
  reduction above 10% keeps the previous generation for review.
- Catalog presence is insufficient to release a hidden record. The collector
  uses exact IDs, names and monster variants, a reviewed data pack,
  [NiaMeowDB](https://meowdb.com/msclassic/) release indexes and verified
  public sale evidence from the existing shared MesoWatch archive.
  The baseline records earlier public release matches as ID fingerprints
  and dated NPC offer facts. It includes no personal observations or settings.
  Failed secondary checks keep matching older records and their dates.
- New quests need release evidence. Scheduled events retain their UTC gates.
  A maintainer can add reviewed questlines, patch-note evidence or a scheduled
  event in the shared pack. A reviewed pack change needs a revision bump.
- [Classic Maple Wiki](https://classicmaple.wiki/contributing/#open-data)
  observations can update established pairs when both identities match
  unambiguously, the dated sample is newer and the counts are valid. Unmapped,
  restricted or conflicting reports require review. Missing probabilities
  stay unknown. Server-side completeness cannot be inferred.
- The GMS Hub workbook stays on the user's device. The optional daily check
  can apply verified additions when enabled. Removals and changes still
  require review. No private notes, screenshots, histories or workbook
  records are sent to the collector.

## Verification and recovery

Run these from the repository root, pointing the second command at a separate
scratch directory with a prior data branch checkout if desired.

```sh
python3 -B -m unittest discover -s scripts/tests -p test_database_feed.py -v
python3 -B scripts/collect_database.py --output /tmp/lupin-database-check
```

Read REVIEW.md in that directory. Resolve new or conflicting claims against
the published sources and update the reviewed pack as needed. A corrective
publication must advance the revision. Never rewrite an existing revision.
The data branch contains no installers or executable update instructions.

Data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0.
Game content belongs to Nexon. Curated observations adapted from Classic
Maple Wiki and MapleClassic Wiki contributors are shared under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
See [Database sources](DATABASE_SOURCES.md) for the attribution details.
