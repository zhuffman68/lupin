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
use content hashes. Old files normally stay available, except for retired data sources.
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
  verified item grants from released quests and public sale evidence from
  the existing shared MesoWatch archive. The baseline binds reviewed maps
  and monsters to the OSMS identities and encounter stats. Changed and
  unmatched records go to the review report.
- Open shop reports require a unique shopkeeper, an exact location on that
  NPC's map list, and an unambiguous non-cash item. The public export has no
  shop prices. Existing local prices stay available and are labelled as launch
  or saved prices. New rows say price unknown.
- New quests need release evidence. Scheduled events retain their UTC gates.
  A maintainer can add reviewed questlines, patch-note evidence or a scheduled
  event in the shared pack. A reviewed pack change needs a revision bump.
- [Classic Maple Wiki](https://classicmaple.wiki/contributing/#open-data)
  observations can update established pairs when both identities match
  unambiguously, the dated sample is newer and the counts are valid. Unmapped,
  restricted or conflicting reports require review. Missing probabilities
  stay unknown. Server-side completeness cannot be inferred.
- Only user-selected local workbooks are supported. Private notes, screen
  images, training and local workbook records stay on the device.

## Reviewing coverage

Settings shows the local check and publication time separately. Source dates
are successful checks in UTC. They do not date individual observations.
The clean staging database supplies a count of released, damageable
monsters with item links and measured item rates. The review report names
monsters with fewer than three linked items, including their ID and level
to help distinguish variants. Those rows need review. A low count alone
cannot establish that something drops or justify a new rate.

## Source controls

[The source policy](../price_lens/source_policy.py) permits specific HTTPS
files and the GitHub release asset redirect. Unknown hosts, paths and
cross-provider redirects fail before a request. The collector uses a single
request at a time with at least two seconds between requests to the same
provider. An HTTP 403 or 429 pauses that entire provider for this and future
runs. The data branch records pauses in `paused.json`; desktop checks use
`paused-data-sources.json` in the app cache. Investigate a block, verify
the provider's rules and obtain any required permission before reviewing
a reset. Never rotate networks, credentials or user agents to get around
a denial. Desktop builds predating these changes need an application update.

[NiaDB](https://meowdb.com/reuse#tool-rules) remains credited on historical
evidence. Automated access is disabled. [GMS Hub](https://gms-hub.com/en/terms/)
downloads are also disabled. No new site can be added to the collector
without reviewing its access terms, attribution and request limits and
updating the offline tests. The day-to-day checks do not probe denied sites.

## Verification and recovery

Run these from the repository root, pointing the second command at a separate
scratch directory with a prior data branch checkout if desired.

```sh
python3 -B -m unittest scripts.tests.test_database_feed scripts.tests.test_source_policy -v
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
