# Database sources and accuracy

Drop coverage audit updated December 18, 2026. Database is specific to **MapleStory Classic World**.
Original MapleStory, Mapleland and private-server balance tables are not fallbacks.

## Items, monsters, maps and skills

[OSMS Data Explorer's public API](https://osmsdataexplorer.com/data/api/v1/README.md)
provides a [manifest](https://osmsdataexplorer.com/data/api/v1/meta.json) with the
world, client build, update date, SHA-256 hashes and record counts. Lupin verifies
all seven used files before replacing the local generation. These include NPCs
and quests alongside items, cash items, monsters, skills and maps. The November 18
generation contains 5,275 named regular/cash items, 128 monster records, 99 skills,
364 maps, 391 quests and 311 NPCs. These counts include records that still require
release evidence. Search omits empty client placeholders.

Records retain their original fields and rank descriptions in SQLite. Map links
use exact map IDs; location counts are **spawn points**, not a live monster count
or respawn interval. Item cards show base stats, not a character's scrolled or
randomized equipment. Cash Shop NX costs remain distinct from meso resale prices.
No server drop rate or content availability is inferred from a record's presence.

The dataset is attributed to OSMS Data Explorer / @ohmi, CC BY 4.0; game text and
artwork belong to Nexon. Images come from the published URLs and are cached on
demand, outside the installer. Native animation timing is retained.

## Released-content browsing

Client records and client `on_sale` flags alone do not establish that an item
has ever been obtainable in the live game. The raw records remain cached for
identity validation; both manual item searches, Database groups and related entries require
positive release/circulation evidence.

- Earlier NiaDB release facts and reports stay in local storage with
  their original credit. Lupin no longer requests these indexes. New
  installations use reviewed map and monster identities, patch notes,
  exact sales and quest grants. See [source controls](DATABASE_UPDATES.md#source-controls).
- The [November 18 patch notes](https://www.nexon.com/maplestory/news/update/48255/november-update-forgotten-hollow-patch-notes)
  and [individual quest listings](https://mapleclassic.wiki/wiki/Update:18_November_2026_Forgotten_Hollow#Quests)
  confirm exact game IDs and names in the verified November 18 or later catalog.
  This covers 29 Hollow maps, ten field monsters and Rotten Mushmom, 34 Hollow
  quests and 16 other new quests. It also covers the weapons, furniture, rank-nine
  crafting outputs, item rewards and event entries verified for the update. Quest
  reward sources include items from verified choice and random pools. Lupin
  applies this evidence before contacting the public release index, so it works
  with a verified cached catalog during an index outage. Unplaced monster
  duplicates remain hidden without their own evidence.
- The existing validated [MesoWatch](https://meso.watch/) snapshot can additionally
  prove circulation, including formerly available cosmetics. It must match the
  exact game ID/name/world, have a positive observed-sale sample, and contain a
  dated sale since Founder's Access opened on October 6. Catalog rows, undated
  prices and closed-test sales alone do not qualify. No extra market HTTP calls
  are made. The cutoff is documented in the current
  [release timeline](https://meowdb.com/msclassic/guides/maplestory-classic-worlds-release-date).
- Positive evidence is retained when a sale/event ends, so this is not merely
  an "on sale now" filter. Evidence is bound to ID/name; renamed/reused records
  must be confirmed again. Failed source updates retain saved proofs and never
  make the full raw catalog visible.

An additional October 30 scroll audit found that the sourced release filter
omitted **Gloves Attack Scroll: Chaos (`2040803`)**, despite a user reporting its
linked description in a live Classic World super megaphone. Lupin records that
as **user-confirmed availability**, not a captured observation, drop or sale.

`recipes.json` is an optional eighth payload, verified against the current OSMS
manifest's exact byte count, SHA-256, record count and generation before use.
Reachable Arcforge recipes require the already-confirmed base scroll, every
ingredient and the exact [Scroll Crafting Catalyst](https://meowdb.com/msclassic/item-db/2723).
The catalyst description permits Intermediate, Greater and Chaos outcomes of
the same category. The November 18 update raised the crafting cap to nine.
Rank-ten recipes cannot establish availability. Exact family, slot, stat, tier
and success/destroy values must agree.

This supports 13 previously hidden Chaos outcomes (Hat Accuracy/HP/MP,
Topwear HP/MP, Bottomwear HP/MP, Shield DEF, Overall Armor DEF, Shoes Jump,
Cape Weapon DEF/Magic DEF and Earring DEX), plus Bottomwear MP Intermediate.
Their provenance is **recipe/catalyst mechanics**, not 14 observed live drops.
In the audited local generation, these plus the user-confirmed glove scroll
raise searchable scrolls from 156 to 171 of 208; the other 37 remain unproven.
These counts describe that snapshot, not a promise of complete live coverage.

Fresh native shop rows and accepted item descriptions can also establish
circulation. The source name, canonical ID and tier must match exactly; current
game/panel/row pixels and timestamps must remain verified. Manual search,
screenshots, covered/retained rows, ambiguous names and OCR aliases cannot add
this evidence. Repeat observations avoid writes; newly confirmed identities
refresh the shared released search catalog once per batch. Missing market
prices remain missing regardless of an item's availability.

The November 20 audit verified this against a copy of the November 18 catalog.
Applying patch, shop and recipe evidence brought the snapshot to 2,102 searchable items,
83 monsters, 361 maps and 387 quests. The public release index returned HTTP 403
during that check. The verified patch records and prior positive evidence remained
available. Counts can change with sales observations and source coverage.
Downloaded index records stay in the per-user cache.

Drop pack revision 4 applies the [December 9 Hearth and Hollow update](https://www.nexon.com/maplestory/news/update/49578/december-update-hearth-and-hollow-patch-notes)
and the [December 9 Cash Shop notice](https://www.nexon.com/maplestory/news/sale/49176/classic-world-cash-shop-update-dec-9)
to the current Classic World catalog. Confirmed release groups make the seven
announced equipment pieces searchable, along with verified locations, encounters
and quests. Matches require the exact catalog ID and name on a generation
dated on or after the release. Sources include the Darkwood Firefly Earrings
drop, Zelya’s box and house furnishings, the Happyville reward pools and
exchanges, and the announced Aurora Stamp coupons. Official drop and box
descriptions leave probabilities unknown. New Year’s Celebration and Winter Box have scheduled releases in revision 8.

Cash entries show release evidence and dated acquisition sources, including Cash
Shop rotations and relevant exchanges. Opening one does not request a drop feed.
Client NX retail prices and
rental flags are omitted from cards where they cannot establish the actual released
product's terms. Regular item Sources and monster Drops retain the evidence below.
Crafting disciplines are excluded from skill browsing and search.
Crafting **quests** and Citizenship quests remain available when supported by
the release index; the skill exclusion does not remove those quest categories.
Quest browsing groups towns, job advancement and systems/events. Category
thumbnails prefer a released entry with an image, rather than hiding a category
whose lowest-ID entry has no artwork.

## Quests, maps and images

Revision 8 includes 420 reviewed IDs alongside the ten quest records in
the existing release groups. Against the December 17 catalog, 428 quests
are searchable as of December 20 UTC. The other five raw records include
two upcoming quests and three internal event or reset records.

The reviewed index covers 332 earlier quest tracker matches, 54 November
entries, three later steps in the [Perion quest guide](https://ms-classic.com/guides/new-victoria-island-quests-november-update),
28 quests from the [December quest guide](https://ms-classic.com/guides/new-victoria-island-quests-december-update)
and the current title of [Light Fingers step three](https://meowdb.com/msclassic/quest-tracker/10629).
Both the earlier and current titles find that entry. Group names such as
The Circulation Desk are searchable even where the individual steps have
different names in the client catalog.

The [Hearth and Hollow schedule](https://gcmaple.com/en/news/49578)
opens New Year’s Celebration on December 31, 2026 and Winter Box on
January 6, 2027 at midnight UTC. These are scheduled dates. Released
quests remain searchable for reference after the event ends. The automatic
companion rows for Tasty Snowball and Winter Box and the Midnight Rest
reset record stay out of the public list.

Historical credits include the [NiaDB map index](https://meowdb.com/msclassic/maps/all)
and [quest index](https://meowdb.com/msclassic/quest-tracker/all). The
reviewed records are matched against current OSMS IDs and names. The cached API quest fields supply requirements, rewards, quest givers
and portraits. Items granted when accepting a released quest and items in its
completion reward pools link back to that quest from Sources. Accepting a quest
and receiving a completion reward have distinct labels on its Rewards page.
Random reward weights are divided within their own class/choice group; duplicate
flat export rows are omitted. These client references are not measured server
drop probabilities.

Quest follow-ups combine an explicit `next_quest_id` with reverse prerequisite
links from other released quests requiring this quest's completed state (`2`).
Duplicate links are removed; unavailable entries, unstarted/active requirements
and self-links are excluded. A shared chain name alone never establishes order.
The Overview card shows named, illustrated links and level requirements, with
Back returning to the previous quest. Reference updates refresh these links in
place even when the currently selected quest's own row has not changed. Rowen's
50 → 70 → 100 → 150 → 200 Cursed Dolls links were checked against the local
Classic World export; those steps rely on reverse completion requirements.

Maps use the published minimap and symbol URLs. The compact preview supports
wheel zoom, + / − / Fit controls, dragging to pan and double-click to fit.
Hover over a numbered pin to see its destination on the map. **Find portal**
lists each entrance by number and destination. Selecting one highlights it
and pans it into view as needed. Overlapping numbers appear as dots until
highlighted. For a portal within the same map, the label and highlights show
the arrival point when both ends are verified. Click a pin or press Enter after
selecting a portal to open its released destination. Back restores the previous
map's zoom, pan, layers, selection and subpage. Portals are shown by default.
The optional Spawns layer shows exported monster placements.

Portal coordinates come from the provider's current map viewer index. Each
portal must match the exported name, type, destination map and destination portal;
the current render manifest must also name the exact content-addressed WebP.
Hidden direct portals are included. Scripted/unknown destinations and ambiguous
records are not guessed. Unconfirmed destination entries are not clickable;
green markers indicate travel within the same map. Monster placements separately
require two consistent canonical alignment anchors.

Full-render positions cannot simply be scaled onto every minimap: their crops
can differ. The original minimap receives markers only after matching palette
and terrain projection. Otherwise, a small thumbnail of the verified full render
supplies the coordinate-correct map preview. Henesys, Henesys Hunting Ground I and
Monkey Swamp I were checked with this fallback. Unsupported images keep the
original minimap and Connections list without guessed marker positions.

Alignment and portal/render indexes are loaded only for the selected map and
cached separately. Positive geometry lasts a day; failures last 30 minutes.
No full render remains on disk. A plugin needing native decoding is capped at
eight million pixels for projection checks and sixteen million pixels (64 MiB
RGBA) for the thumbnail fallback, in one background worker. Thumbnails are at most
512 pixels on either edge and 1 MiB encoded; the cache retains at most 64 images
and 16 MiB, with only the selected preview held in memory. Matching last-good
geometry is retained on network errors; cancellation cannot publish a late result
to another selected map.

## Resolving skill discrepancies

Numeric rank tables were cross-checked against the current
[Bubbling Formula Wiki](https://bubbling.wiki/wiki), with mechanics checked against
[NiaMeowDB's Classic World skill pages](https://meowdb.com/msclassic/skills).
Published client values are references, not measurements of live server damage.

- **Rush, Fighter/Page/Spearman:** the numeric data and Bubbling's
  [Rush table](https://bubbling.wiki/skills/1301005) agree on 69% at rank 11 and
  74% at rank 14. Some English descriptions instead say 70% and 73%. Lupin uses
  the numeric values without interpolating a smoother progression. Rank 10's
  numeric distance is 130; the increase to 150 at rank 11 is independently
  documented in [Nia's notes](https://meowdb.com/msclassic/skills/spearman/rush).
- **Power Knockback:** both numeric tables give 170% at rank 8, while its English
  description says 140%. Lupin retains 170%, as in
  [Bubbling's table](https://bubbling.wiki/skills/3001003). It does not assume that
  the rank must lie between its neighbours or confuse damage with knockback
  distance. The current [Nia page](https://meowdb.com/msclassic/skills/bowman/power-knockback)
  still carries the other English value; this is a source disagreement, not a
  live combat test.
- **Arrow Bomb:** the exported attack fields describe its single-target delivery
  arrow (0%), omitting the linked explosion. The
  [explosion rank table](https://bubbling.wiki/skills/3101004) and
  [Nia's mechanics](https://meowdb.com/msclassic/skills/hunter/arrow-bomb) support
  70% at rank 1 through 130% at rank 30, with up to six targets including the
  initial enemy. The card displays explosion damage, stun chance and duration.

`reference_skills.py` applies only these identified presentation rules with exact
ID/name/rank/value guards. It does not change cached source records. Unexpected
future Arrow Bomb text or numeric fields do not receive an old override. Hover
the affected rank text or value to see the distinction. Recheck these rules after
skill balance patches; do not extend them through guessed progressions.

## Drops and reverse item lookups

[MapleClassic Wiki](https://mapleclassic.wiki/) supplies dated observations through
its public Cargo API (CC BY-NC-SA 4.0). Lupin joins monster/drop/item tables using
their own page relationships, then validates **both game IDs and names** against
the current local generation. Base monster variants only are included. A dated sample contained 158 matching relationships. Coverage is partial.

An observed percentage stays attached to its sample kills/drops, game version,
date and reported interval. It is not presented as an official server chance.
Unknown rates stay unknown. Currency and no-drop observations are not fake items.
The public report page is linked from the card.

Locally stored [NiaDB](https://meowdb.com/msclassic/) reports may appear
on item and monster cards. Opening these cards does not contact NiaDB.

Community votes are shown as votes in the source tooltip, **never as a percentage**.
Reports with more negative than positive votes are marked disputed. Where sources
overlap, the dated Wiki observation and its provenance are retained rather than
averaging unrelated evidence. Neither source claims a complete authoritative
server drop table.

Item and monster lookups can both support the same community drop. The cache
retains the evidence from each lookup separately while showing a single drop
row. A successful reply replaces the evidence for its own lookup. The reverse
item source shows the monster's level and the released map with the most known
spawn points from the local export, when available.

MapleClassic Wiki [announced its closure on December 31, 2026](https://mapleclassic.wiki/wiki/MapleWiki:Closing).
The November 29 check found 417 distinct saved monster/item pairs across 71 of
83 released monsters. Direct NiaMeowDB requests returned HTTP 403 and the Wiki
API timed out. Coverage depends on the available dated observations and
community reports.

### Lupin drop pack

Lupin bundles reviewed relationships and downloads the
[shared database](DATABASE_UPDATES.md) at launch and every six hours.
The database revision tracks the whole publication. Drop pack revisions
track reviewed author edits separately. **Settings → Updates → Check for database
updates** can check it immediately. Settings shows the active revision and its
publication date. A data-only change on that branch can reach an installed
version that supports the pack without an app update or API key. The bundled
copy works offline. A failed download, invalid or older revision, or a revision
that changed in place leaves the saved copy intact.
[Bundled drop pack](../price_lens/resources/classic-drop-pack-v1.json),
[Lupin GitHub main branch](https://github.com/zhuffman68/lupin/tree/main/price_lens/resources)

Each relationship identifies both the monster and the item by exact Classic
World ID and name. An official notice or firsthand Classic World observation
can also establish that the matched entries were available. A secondary report
needs independent release evidence. Monster Drops and Item Sources share the
same relationships and retain better existing measured observations. Rows
carry source links and a review date. Seasonal rows identify past events.
An observation without a measured rate has no percentage assigned. The first
Companion's Magic Box sample describes rewards observed before November 18.
The official November 24 notice separately confirms the return of the Mano and
Stumpy sacks. [1,000 Companion's Magic Box openings](https://www.reddit.com/r/MSClassicWorld/comments/1xqqr1m/1000_kpq_box_results_thread/),
[Nexon November 24 maintenance notes](https://www.nexon.com/maplestory/news/maintenance/49052)

Revision 2 also adds named NPC shop stock, party-quest objectives, event
exchanges and seven Cash Shop rotations. Cash Shop records keep their rotation
dates even when the same crate returns. Cash Shop and crate rows require an
exact Cash item match. Named NPC shop rows require an exact non-Cash match.
Cash sources are visible in the shared Sources card.
[Harry's archived inventory](https://mapleclassic.wiki/wiki/Harry),
[Nexon November update](https://www.nexon.com/maplestory/news/update/48255/november-update-forgotten-hollow-patch-notes),
[Nexon Black Friday Cash Shop notice](https://www.nexon.com/maplestory/news/sale/48409/classic-world-cash-shop-update-black-friday-and-nov-25)

Revision 3 includes Founder’s bundles, launch and event rewards, the Frieren
collection, Cash Shop essentials, named launch NPC shop stock, and the distinct
GM-event Magic Box from Chun Ji. The housing box from Nyroth includes eight
furniture items named in its published Classic World description.
[Nexon Founder’s Packages FAQ](https://support-maplestory.nexon.com/hc/en-us/articles/53268989017620-Founder-s-Packages-Frequently-Asked-Questions),
[Nexon Signature Style Collection](https://www.nexon.com/maplestory/news/sale/44291/signature-style-collection),
[Nexon Grand Launch notes](https://www.nexon.com/maplestory/news/general/46506/grand-launch-release-notes),
[Classic World v2.0 item descriptions](https://ms-classic.com/changelog/v2-0-0-nov-17)

Revision 5 adds four post-update community reports. Clang and Croco are reported
as sources for Mokbi Throwing Stars, Wild Kargo for Tobi Throwing Stars, and
Commander Skeleton for Steely Throwing Knives. Six established Classic World
relationships for those items are also bundled for offline use. Nexon confirmed
expanded pools and some drop-rate reductions in v3.0, without naming the new
sources or giving rates. All ten rows show reported sources with unknown rates.
Reports that disagree on the monster, including the Rotting Shaft and Officer
Skeleton mentions, did not establish an exact relationship.
[Nexon mob changes](https://www.nexon.com/maplestory/news/update/49578/december-update-hearth-and-hollow-patch-notes#MobChanges),
[Clang reports](https://www.reddit.com/r/MSClassicWorld/comments/1yh673z/new_star_drop_locations/),
[Mokbi sources](https://msclassic.world/en/items/2070002/),
[NiaMeowDB throwing stars](https://meowdb.com/msclassic/item-db/use/throwing-stars),
[Steely report](https://www.reddit.com/r/MSClassicWorld/comments/1yhrmru/this_mob_drops_steely_throwing_stars/)

Revision 6 adds a firsthand Manhole Cover report from a regular level-31
Ligator in The Swamp of Despair II. The relationship uses monster ID 29.
The distinct level-21 party quest Ligator has no such report. The drop chance
is unknown. [NiaMeowDB comments](https://meowdb.com/msclassic/zh-cn/item-db/5701),
[Independent player report](https://www.reddit.com/r/MSClassicWorld/comments/1yhsd9f/i_think_i_will_end_up_making_enough_to_buy_the/)

Revision 7 adds 24 archived MapleClassic Wiki relationships, four reported
[Darkwood catalysts](https://msclassic.world/en/mobs/800035/), and the reported
[Wolbi](https://msclassic.world/en/items/2070001/),
[Kumbi](https://msclassic.world/en/items/2070003/) and
[Ilbi](https://msclassic.world/en/items/2070006/) sources. The newer links
use exact Classic World monster identities. No KMS rates are imported.

The pack also carries 99 dated samples from the
[Classic Maple Wiki open export](https://classicmaple.wiki/data/monsters.json).
The `samples` array on a firsthand group identifies each item by `id` and
records `date`, `build`, `kills` and `observed`. The reader derives the rate
from those counts. These observations date to October 2026 and predate
subsequent balance updates. Each tooltip retains the source, build or date
where available. The display uses the most recent measured sample, preferring
the original wiki record on equal dates. Multiple reports remain attached
to one pair. A community vote or a workbook mirror cannot increase a rate.

The GitHub **Publish Classic World database** workflow checks the catalog,
release evidence and observations every six hours. Its [review report](https://github.com/zhuffman68/lupin/blob/database-data/REVIEW.md)
lists gaps and failed sources. The separate **Review Classic World drops**
workflow tests source controls and the local pack offline. The manual review utility checks the approved exports.
It compares the pack with public data and a baseline of catalog IDs and
identity fingerprints. The report flags missing, new, ambiguous or changed
observations, removed catalog entries, new items and changed monster stats.
It also compares the reviewed quest titles and IDs with the current catalog
to flag additions, removals and renames.
An inaccessible provider produces an incomplete check, never an inferred
removal. Its token is read-only. Check the report before releasing a new
version of the data file. To repeat locally, run:

```sh
python scripts/review_drop_sources.py
python scripts/review_drop_sources.py --database /path/to/reference-v1.sqlite --wiki-dir /path/to/downloaded-wiki
```

The local folder takes Classic Maple Wiki's public `items.json` and
`monsters.json`. The database option uses only the three verified public
catalog files. After verifying a new catalog, use
`--write-baseline scripts/drop-catalog-baseline.json` to advance the
baseline. Review names, monster variants, quest and event restrictions,
and source rights manually. Submit only curated reports to the shared pack.

For a data update, edit the JSON, increment `revision`, and set `published_on`
to the UTC calendar date. Each group contains `monster` and `items` with `id`
and `name`, `source_name`, an HTTPS `source_url`, `checked_on`, and `evidence`
(`official`, `firsthand`, or `reference`). `context`, `event_ends_on`, and the
`quest_only` drop flag are optional. `event_ends_on` identifies the last UTC calendar day of the drop,
sale or activity. `boxes` uses `box` in place of `monster`. `acquisitions` uses a
stable slug `id`, a display `name`, and a `method` of `activity`, `cash-crate`,
`cash-shop`, `event`, `exchange`, `package`, `quest`, or `shop`. Each acquisition uses the
same item and evidence fields as drops. Its optional `target` supplies the
`kind`, `id`, and `name` of a released item, monster, quest or map. Without a
matching target, selecting the row opens the original source page. Give each
separately dated rotation its own slug. Remove disproven rows in the next
revision. Keep at most 20,000 relationships and 4 MiB combined, with one row
per source/item pair.

`unavailable` corrects catalog entries that were previously admitted by the
NiaDB release index. Each group needs positive identification of the exact
items, a dated source link and a reason in `context`. A correction suppresses
that index's proof for the matching ID and name. Independent launch, package,
sale or in-game evidence can establish availability on its own. Remove or
revise an exclusion when the item becomes available in Classic World.

`releases` records an official or firsthand release date for exact item,
monster, map and quest identities. It confirms availability, while acquisition
links come from reports, boxes or notices with their own evidence. Each claim
binds to its pack digest, and catalog replacements recheck eligible identities.

`quest_index` supplies sourced exact ID and title pairs. An optional
`alias` adds a search term for every step in a group. The optional
`starts_on` field requires an official source and event titles. Existing
release groups and this section must have disjoint quest IDs.

Check a proposed revision against an existing database before publishing it.
The audit opens the source read-only and applies the pack to a temporary copy.
It reports exact pairs, monsters with sparse or missing reports, and optional
item acquisition coverage using all saved sources. `--missing` lists every
indexed released item without a saved source, grouped by Cash status.

```sh
python scripts/audit_drop_coverage.py /path/to/reference-v1.sqlite --items
```

The pack includes Nexon patch notes, specific player observations, quest
references, Founder's Access records and archived shop inventory. The adapted
pack data uses CC BY-NC-SA 4.0. Credit Classic Maple Wiki and MapleClassic Wiki
contributors for those records.
Lupin reformats the matched relationships, links their original wiki pages and
omits their prose, artwork and unmatched item names. The pack stores
sample counts and computes the percentage locally.
[Classic Maple Wiki's open export](https://classicmaple.wiki/contributing/#open-data),
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

The pack documents known relationships. A monster with one reported item can
still have other drops, and an item with one acquisition source can still have
other sources. Nexon keeps the drop tables server-side. The public Classic World
catalog and published observations do not establish the complete pools or rates.
The audit distinguishes invulnerable entries from other monsters with no
reported drops. [v2.1.0 client data audit](https://ms-classic.com/changelog/v2-1-0-nov-23),
[MaplelandHub's Classic World data notes](https://maplelandhub.com/classic/en/faq)

### Personal drop notes

An optional `drop-notes-v1.json` next to `reference-v1.sqlite` supplies reviewed
reports when Lupin starts. It loads from local disk, works offline and stays in
the user's app data directory. Each accepted pair appears on both Monster Drops
and Item Sources. Existing observations take precedence on duplicate pairs, and
the Source reports control prefers a reviewed source page when present.

The file uses `schema_version` 1, `market` set to `Classic World`, and a `reports`
list. Each entry needs `monster_id`, `monster_name`, `item_id`, `item_name`,
`source_name`, an HTTPS `source_url`, and the ISO calendar date `checked_on`.
That date records when the source was reviewed. Both names and IDs must match
released entries in the current catalog. Notes supply a **Reported** relationship
with an unknown rate. Files are bounded to 512 KiB and 2,000 reports.

The November 30 personal supplement used identified Classic World reports on
[MaplelandHub's Hollow pages](https://maplelandhub.com/classic/en/guides/classic-forgotten-hollow-drops)
and its [throwing-star guide](https://maplelandhub.com/classic/en/guides/classic-throwing-stars).
Hollow entries retain the NiaDB attribution carried by the published pages.
The notes omit reference rates and are separate from the app's distributed files.

### Downloaded monster workbook

Open **Settings → Updates → Drop reports → Import file** to review an
English worksheet you have permission to use. No automated downloads
run. See [GMS Hub terms](https://gms-hub.com/en/terms/). Apply replaces
only the local workbook and refreshes open cards.

The **Drop journal** under Training History groups saved receipts by map.
Possible indicates a single spawn identity in the public map data. Listed
identifies already reported sources on mixed maps. Pickup evidence by itself
does not establish a monster, kill count, probability or new relationship.


The English [GMS Hub monster workbook](https://gms-hub.com/en/monsters/)
includes a **Who drops what** worksheet of Classic World player reports. Source
game IDs come from the workbook's own links. The import matches exact item
IDs and names, and exact monster IDs, names, levels and HP against the public
catalog already in Lupin. The app also applies its release checks before
showing a row. The workbook's date identifies the exported version, and a
quest flag identifies known quest drops. Rows carry the GMS Hub and NiaDB
attribution. The field remains a player report with an unknown drop probability.

```sh
python -m price_lens.reference_workbook /path/to/monsters-en.xlsx /path/to/reference-v1.sqlite
```

From an installed copy, run the same command from the Lupin install directory
using its bundled `runtime/bin/python3` on Linux or `runtime\python.exe` on Windows.
The importer reads the database in read-only mode. It replaces the private
`drop-workbook-v1.json` atomically and validates the file completely before
writing. Add `--dry-run` to inspect the number of valid pairs. Repeat with an
updated download to refresh the imported reports on the next app start.
Personal notes and imported reports are loaded together, with existing measured
observations and curated drops taking precedence on duplicates. The workbook
and its imported copy stay in local storage. The GitHub pack updates separately.

The December 18 workbook matched the December 11 workbook’s 1,468 reports. In the December 18 audit it added 1,308 relationships to the r7 pack using the same catalog and release evidence. Its throwing-star rows are the same
as the November 30 export. The new star reports come from drop pack revision 5.

## Refresh and offline behavior

- Check the public manifest on launch, on demand and every six hours.
  Verify changed files before applying one database transaction.
- Retain prior measurements and public release matches on source failures.
  Keep the last working database after invalid, failed or cancelled updates.
- Publish newer validated samples for established pairs. Unknown relationships,
  variant conflicts and changed identities are listed for review.
- Opening a source or monster card reads local records. The publisher
  checks permitted public exports and retains good data on errors.
- Cache images for 30 days, misses for six hours; use at most four downloads,
  eight MiB/128 native decoded images and 64 MiB/1,024 files on disk. Visible rows precede nearby thumbnail prefetch; up to twelve landing icons can warm in the background. Obsolete requests are cancelled without being cached as misses. Only one selected monster animation plays; hidden/minimized or reduced-motion views pause it.
- Market cards read the existing full-market snapshot. Browsing Database never
  starts item-price requests. Its refresh policy remains separate from references.

Prices and Database use the same selected-item card, with compact market/sale
information above the sliding details tabs. Ordinary on-screen listings stay compact.
Equipment can sort by name, required level or class; other item lists have relevant
type/value/rate choices. Monsters sort by level or name; skills retain job order.
Monster drops use two columns; opening a drop and going Back restores the same
monster, subpage and list position.

The source has automated validation and public/generated fixtures. Saved private
research copies and live captures are excluded from source, installers and archives.

## NPC shops and reward boxes

The [Kerning City Party Quest reward reports](https://meowdb.com/msclassic/guides/kerning-city-party-quest-kpq-guide)
establish Black Sack: Mano and Black Sack: Stumpy as Companion's Magic Box
rewards. Both exact item IDs are searchable and link to the box in Sources.
The other four boss sacks still need release evidence independently of their
records in the client export.

The historical [NiaDB NPC shop list](https://meowdb.com/msclassic/npc-shops)
is credited on earlier priced entries. The publisher uses [Classic Maple
Wiki open data](https://classicmaple.wiki/contributing/#open-data) for
new stock reports, with exact location and item checks. No price is
inferred from a listing. Reward boxes come from reviewed or saved rows.

## Crafting sources

Sources shows applicable recipes from the cached, hash-verified OSMS payload.
The output, crafting discipline and ingredients must match the current catalog.
Outputs and ingredients need release evidence, and the required rank must be
within the current crafting cap. Each row lists the required rank, quantity made,
fee and materials. The tooltip gives the full recipe when the materials line is
too long for the card.

Compatible higher-tier scrolls can also link to their base Arcforge recipe.
These rows show a catalyst chance and reuse the exact family, tier and catalyst
checks used by the release ledger. The route displays the base recipe's fee and
ingredients alongside the catalyst.

Known incomplete scroll targets are normalized by exact scroll-family ID plus canonical name. This corrects Hat, Topwear, Bottomwear and Pet equipment targets without changing verified raw files, success rates or effects. An unfamiliar or mismatched name stays unclassified.
