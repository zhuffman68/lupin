# Lupin verification

## Release 1.0.13 and Database tile alignment — December 29, 2026

At a Database width of 492 pixels the last Equipment tile started at
x=319 instead of x=242. A replay using a private copy of the local catalog
confirmed the corrected origin and the right edge inside the viewport.
All 15 populated category menus across Items, Skills, Maps and Quests
passed at widths 428, 492 and 524, covering 258 tile placements. The
regression test additionally checks 30 grid changes across category and
drop lists, including the clickable area of the last tile after scrolling.

The expanded installed-app checks exposed platform-dependent font fallback
on the standalone Training panel and insufficient space for a long map name.
With bundled Inter and the wider map field, the 428-pixel Wine replay fit
both the long Tree Dungeon label and the two-digit-hour timer without
moving the controls.

Both native readers and market helpers rebuilt. All 107 optimized Linux
reader tests and the isolated X11 shortcut test passed. The three 1.0.12
upgrade packages matched the signed manifest. See the [final installer
checks](https://github.com/zhuffman68/lupin/releases/download/v1.0.13/VERIFICATION-1.0.13.md)
and [build information](https://github.com/zhuffman68/lupin/releases/download/v1.0.13/BUILDINFO-1.0.13.json)
for the release commit and platform limits.

## Where seen shop positions — December 29, 2026

The earlier helper reached the correct public shop from Animal Fur Bundle
but failed to match its new seller heading. The new card also supplied a
small WebP map. The updated Where seen panel opened the same listing in
an isolated Linux web view and displayed the marker for FM 2, channel 10
at 84.9% across and 71.9% down. The 2.79-second check used a temporary copy
of the cached listing and a fresh seller lookup. This verifies the reported
pin, not current stock or in-game availability.

Both native readers built. All 87 focused checks and 82 staged Linux
runtime checks passed. Independent local WebKit fixtures verified both
header formats, rejecting conflicting names, duplicate names, wrong-room
images and foreign origins. Native Windows WebView2 remains unverified.

## Single Training dashboard — December 27, 2026

The dashboard suite ran in three isolated groups, 549, 547 and 611 cases,
with three platform skips and no failures. Final targeted checks covered 132
tests and 74 ran with the bundled Linux runtime. The targeted runs include
the additional inline paging regression. The prior multi-page layout is
superseded by the dashboard.

With a copied history database and simulated readings, the collapsed
dashboard fit 460 × 840, 524 × 976 and 460 × 1048 with no scrollbars.
The main graph retained its height through rapid toggles, pickup paging,
saved-run selection and collapse. The 68-entry journal and pickup and
session tables had no inner scroll range. These are offscreen checks.
Native Windows and live training on the new layout remain untested.

The Linux preview opened on Training at (3302, 32) on DP-2, 524 × 976.
KWin verified the same bounds before and after reload. Qt confirmed 46
history records, the graph visible, both scroll ranges zero, Training
stopped and the same screen share connected and paused.

## Training statistics preview — December 27, 2026

The full suite rerun passed in three isolated groups (1,707 tests,
three platform skips). The earlier run loaded pre-fix code for the two
new session tests. After simplifying all three pages, the focused Training,
overlay, settings and layout checks passed 106 tests.
The staged preview passed 73 tests with the bundled Linux runtime. Animated
offscreen renders used a copied history database and a simulated training
run. Tracking, Statistics, item filters, history, map comparison and saved
details fit the 524 × 976 desktop window. Tracking and item statistics
also fit at 460 × 840 with no outer scrollbar. A fixture with 219 units
priced at 90 in the simulated market yielded 19,710. Using the local NPC
sell-back of 31 instead yielded 6,789. Neither changed cash pickups.

Synthetic one-, four- and eight-hour timeline blobs occupied 6,535, 27,193
and 28,425 bytes respectively, excluding SQLite overhead and the summaries.
The eight-hour test exercised compaction and retained all cumulative EXP,
mesos and item counts. Real storage depends on activity and drop diversity.

The handoff saved the prior run on close. All 45 previous segment records
matched a pre-launch backup byte for byte. The preview loaded 46 segments.
KWin confirmed 524 × 976 at (3302, 32) on DP-2. The paused screen-sharing
socket stayed connected. Fresh gameplay data and native Windows presentation
remain unverified.

## Where seen preview handoff — December 26, 2026

KWin verified the same 524 × 976 window at (3316, 32) on DP-2 after
reload. The capture helper and socket survived. Qt reported a visible
window connected to the paused stream. The preview loaded the 10-second
initial, 15-second progress and 60-second total listing limits. The staged
Python sources, market helper and native reader matched the checkout
and tested binaries.

## Where seen completion — December 26, 2026

Six recent failures had 269–309 verified offers before the ten-second
stall limit. A Cursed Doll check showed 309 offers and ten remaining.
The final page had 319 seller rows and one prompt under a badge of 320.
A separate load showed 319 under a badge of 319. The badge could also
change during loading. Relying on a fixed one-row adjustment was unsafe.

Offline WebKit tests used a 319-offer table. The final reader preserved
all sellers in order with badges of 319, 320 and 321. A missing offer and
an unfamiliar extra row both failed the lower-count fallback. Two
shared-script tests and 86 market, progress, position and animation tests
passed on an isolated Linux display. Both native helpers built. Native
Windows WebView2 execution was not tested.

Under high CPU contention a separate trial hit the 30-second ceiling
after 230 verified offers. With the extended progress budget a live
Cursed Doll panel showed 30 offers at 4.93 seconds and finished at
34.06 seconds. All 309 offers in that later result survived validation
and a temporary cache reload. The response included 30 days of history.
These were separate market checks. They do not establish a speedup or
guarantee that the provider will respond before every deadline.

## Inventory and shop preview launch — December 24, 2026

The staged Python files and native reader matched the checkout. Qt reported
a visible, idle window with no existing sharing session. KWin confirmed
524 × 976 at (3301, 32) on DP-2. This check covered launch and placement only.


## Inventory spacing and disabled bundle field — December 22, 2026

The earlier moved-shop sweep did not cover the captured case of two long
prices over the white fields and a disabled gray third field. In a replay
with the captured label widths, the form measured 232 × 139 at (572, 316).
The actual annotation painter held four prices at 100%, 35%, 35% and 35%
across four frames. Moving the dialog away restored all four to 100%.
The test used saved game pixels, reconstructed masks and a local catalog.

The captured inventory has steps of 36 pixels horizontally and 34 vertically.
The earlier square grid drifted by nine pixels at the bottom. Near-white
simulations on all six actual tab images reproduced a quantization rejection.
In a generated two-phase check using the saved header, potion icon and
native rim samples, all 30 cells had aligned bounds and 60/60 transitions
retained Red Potion. A separate offscreen replay of 144 archived Axe Pole
Arm placements showed 144 correct cards and no wrong identities. The
placement replay used controlled market responses. Some pairs of frames
during cursor motion still fail the cell or panel checks. The replay does
not establish uninterrupted pricing during live gameplay.

107 Rust tests passed. The full Linux Python run completed 1,697 tests
with three platform skips and no failures. After the final stack-digit
adjustment, 290 focused tests passed including the extra quantity test.
The preview passed the offline OCR and independent overlay self-test.
Fresh live inventory flashes and native Windows remain unverified.

## Moved shop and Add Item — December 22, 2026

The full Linux run completed 1,694 tests with three platform skips and
no failures. The final focused run passed 213 tests for the form, annotation canvas, capture
requests and UI context. This includes a 200-case generated placement test
at 75%, 100%, 125%, 150% and 200% scale, right-edge clamping, controls
with missing borders, immediate closure during a 200 ms partial hold and
an animated price crossing the form in both directions without another
drawing command.

In a separate local exercise, Lupin rendered six price labels over a
saved native To Sell crop. A correct placement needed a combined horizontal
and vertical origin error of at most five pixels. The test varied the shop
position and the scale of the game while keeping label size fixed.

| Scale | Positions | 1.0.12 correct | Preview correct |
| --- | ---: | ---: | ---: |
| 75% | 150 | 54 | 110 |
| 100% | 150 | 78 | 140 |
| 125% | 140 | 85 | 140 |
| 150% | 130 | 91 | 130 |
| 200% | 110 | 93 | 110 |
| Total | 680 | 401 | 630 |

The remaining 50 cases had labels spanning nearly the entire width of
the form. The preview returned no misplaced rectangles. None of 68
matching controls with the form removed triggered detection. Replaying
93 archived frames returned 79 detections, retaining all 61 prior
detections. The sample includes frames with no shop form or a form
clipped by the saved crop. It is not a live recognition rate.

The staged Linux preview passed its offline self-test including the
native reader and independent overlay. All GUI tests used private displays.
Live shop behavior and Windows capture still need confirmation.

## Release 1.0.12 — December 22, 2026

Rebuilt the Linux and Windows readers and market helpers. The optimized
Linux reader suite passed all 105 tests. The X11 shortcut registration and
conflict test passed on an isolated display. The three 1.0.11 upgrade
fixtures matched their signed manifest hashes.

The [release verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.12/VERIFICATION-1.0.12.md)
records the final source, installer and upgrade checks. [Build information](https://github.com/zhuffman68/lupin/releases/download/v1.0.12/BUILDINFO-1.0.12.json)
links the tested packages and helpers to the exact Git commit. Wine tests
do not establish live Windows capture or WebView2 behavior. Pickup tests
use controlled inputs and cannot guarantee that every live message is read.

## Unified prices preview launch — December 22, 2026

The preview matched the checkout. KWin confirmed the same 524 × 976
window at (3290, 32) on DP-2 before and after handoff. Qt confirmed
the shared watchlist, heading and scroll owner. The existing capture
socket was retained and reading stayed paused at launch.

## Shared price rows — December 22, 2026

315 focused tests passed in a private Linux desktop. They covered watch
and unwatch from history, cancelling a click across targets, row selection,
paused captions, section counts, compact offers, ordering, card motion,
scroll anchoring, thumbnail caching and the two-second retirement delay.
The 524 × 948 and 460 × 840 fixture renders used local item art and
example values. Both layouts measured 60 pixels per compact card.
The paused render kept the last ask beside its caption. Long names
elided before the price and ten-digit values remained visible.
This was an isolated UI check. The running preview was left untouched.

## Shop positions preview launch — December 22, 2026

The staged source and both Linux helpers matched the checkout. KWin
confirmed the preview open at 524 × 976 on DP-2 in its previous position.

## Shop positions preview launch — December 21, 2026

The prior preview and sharing helper had exited. The fresh preview matched
the checkout and both tested Linux helpers. Qt confirmed a visible Prices
page, the reusable lookup path and idle reading. KWin confirmed the
normal 524 × 976 window on DP-2. This was a launch check only.

## Shop route and page reuse — December 20, 2026

The six latest local position failures reached the shop stage then timed
out at 20 seconds. The old public seller URL opened an unrelated default
item instead of the seller dialog. On the exact item's buying table the
shop row opened a dialog with a new card structure and relative age.

Two isolated WebKitGTK checks on Bubbling's Huge Bubble displayed verified
markers in FM 10 CH 9 (3.73 seconds) and FM 2 CH 12 (6.95 seconds),
including a 340 ms visual settling wait. A separate fresh Firewood load
showed 30 listings at 2.30 seconds and 305 at 3.51 seconds. Two selections
reused that same page. FM 2 CH 8 and FM 7 CH 16 returned verified visible
pins after 2.057 and 0.779 seconds respectively, measured before the
settling wait. Both helpers were stopped after hiding the panel. These
individual observations have different timing boundaries and are not
a speed guarantee.

The Ubuntu-compatible Linux helper and Windows WebView2 helper compiled.
111 focused tests passed in a private Linux session, including a retained
helper round trip, wrong item and seller, incomplete and conflicting
locations, TTL and room-image reuse. Windows was cross-compiled only.

The preview was reloaded with the new Linux helper. The normal window
position and dimensions matched the prior preview. The original sharing
socket stayed connected and reading remained paused. Qt reported the
restored Where seen page. The user-facing build has not been published.

## Prices scrolling and preview — December 20, 2026

The isolated Linux UI run passed 306 tests. With six live listings and
95 history rows, one Prices scrollbar had a positive range. A wheel
event over history moved the outer viewport. The selected history row
stayed at 37 px after an insertion and removal of five live cards above
it. The 100-entry tests cover duplicate suppression, restored asking
prices, scroll anchoring, animation and bounded row caching. Isolated
selected-card checks included 460 × 720, 460 × 840 and 524 × 948.
Very short panes can still scroll around content with a minimum height.

The old stopped unit retained the screen-sharing helper. The new UI
runs under lupin-prices-preview.service and reused the same socket
without another chooser. KWin confirmed matching position, size and
display before and after. Qt confirmed a visible, paused Prices page
with history bound to its outer viewport. The staged source matched
the working package. Populated scroll tests used fixtures.

## Adaptive pickup preview launch — December 20, 2026

The previous preview and sharing helper were closed. The staged source
matched the working package and the staged executable matched the tested
Linux reader. Qt confirmed the visible Prices page, the adaptive stream
control and the 15/30/60 targets. KWin confirmed a normal window on DP-2.
Screen reading and Training started idle. This verifies launch only.

## Adaptive pickup tests — December 20, 2026

A local replay used a synthetic 60 Hz source with the same receipt
batches and scenery for the adaptive scheduler and a fixed 20 Hz
comparison. The simulation uses each OCR job's duration as feedback,
with no live IPC contention. Each of four seeds used six cached map
images, six flat colours and four noisy textures, with identical expected
counts for each amount and item quantity. The simulation ran before the
final high-refresh slot limit. That limit leaves 60 Hz scheduling intact.

| Rapid loot | Adaptive | Fixed 20 Hz |
| --- | ---: | ---: |
| Expected messages | 1,600 | 1,600 |
| Matched | 1,600 | 1,569 |
| Extra credits | 0 | 0 |
| Samples processed | 3,747 | 1,480 |

Increasing sampling during bursts costs more work. The result does not
establish sustained live FPS or prove every map. The separate 48 background
sequences and 192 blank frames matched expectations. The three saved clips
retained the November and December reference totals listed below. They test
the real Linux worker with fixture identity proofs at historical frame times.
Replaying the older observations after random frame loss still matched every
target in 263 of 360 trials. Missing frames remain missing. The 4,340
stationary controls and 1,000 clean generated sequences had no errors.
The 1,000 degraded sequences missed 17 receipts and added none.

A separate two-frame exercise found three successful earlier-strip
recoveries on generated textured scenery, covering Ligator Skin, Blue
Potion and Jr. Necki Skin. The rapid comparison itself had no prior-read
hits. The new Rust tests check mismatched keys, damaged ink, time bounds,
capture epochs, scaled glyphs and additional letter shapes. The scaled
recognizer's first broad precheck exceeded a time budget during testing.
The revised precheck verifies the actual enlarged cap before allocating.

For 60 trials on a synthetic 5760 × 1080 CPU frame, median extraction
including packing went from 5.993 to 0.647 ms in RGB32 and 5.641 to
0.464 ms in RGBA8888. These timings exclude OS capture and OCR.
Tests compared the bytes to Qt's full conversion for all four supported
packed formats and checked mirrored-frame fallback. Native Windows
capture, display-specific driver costs and actual gameplay remain unverified.

All 105 native tests passed. Application discovery ran 1,679 tests with
three skips and zero failures. After the final transport changes, the
focused application check ran 209 tests with zero failures. Higher-rate limits, known window masks,
repeated gains, re-reading, frame ordering and timer cancellation are covered.

## Pickup background and delivery tests — December 20, 2026

The native Linux reader and the Python ledger were tested on saved log
crops in an isolated Xvfb session with an offline reference copy. The
recorded-speed harness supplies identity proofs. This checks the worker,
queue, session admission and panel. It does not capture a live game.

| Recorded material | Mesos | Item units | Observation |
| --- | ---: | ---: | --- |
| November, 180 saved frames | 419 | 33 | All seven item totals matched, including five Squishy Liquids |
| December A, 486 frames | 962 | 45 | Final 11 mesos appear once |
| December B, 230 frames | 574 | 31 | Final Jr. Necki Skin appears once |

The November harness holds the last crop briefly during shutdown. All
credits were already present before the hold. The other two clips match
their two-read targets. The two single-frame endings remain uncounted.
Across the December clips, unknown OCR rows went from 271 to 78 and
partial frames from 192 to 72. Row counts can also change with segmentation.

**Background checks.** Rendered measured glyphs over six cached map images,
six flat colours including white, and four changing high-contrast textures.
Each of 48 sequences used 51 frames spaced 75 ms apart with normal,
faded or inset receipts. Exact receipt counts by amount and by name and
quantity matched in 20 sequences before and 48 after. A second set of 16
shuffled sequences at 50 ms identified four startup failures. Replaying
the native observations with the worker's same-region tag and the revised
admission logic passed all 16. Another 16 sequences with a different seed
also passed. The 192 scenery-only controls added nothing. These are
composited tests at native text size, not 80 separate maps. Synthetic
digit sweeps beginning before any confirmed baseline still excluded an
initial 63 when only one ambiguous background sample preceded it.

**Stress checks.** Using the same 360 frame-loss trials described below,
the number matching every target went from 240 to 263. Missing currency
messages decreased from 108 to 78. Missing item messages decreased from
83 to 81. No extra credit appeared. A separate challenge hiding dim lines
for two to four frames at a time missed seven of 4,224 receipts with zero
extra credits. The 4,340 stationary and 1,000 clean generated sequences
matched their targets. Perturbing 1,000 more sequences missed 17 of 6,632
receipts. No extra credits occurred in the 714 restart and 714 hold controls.

**Remaining misses.** In those 360 trials, count distinct retained frames
with the matching amount or visible name and quantity from the annotated
arrival through the next 12 frames. Of 159 missed receipts, two had no
matching read, 118 had one and 39 had two or more. The latter figure is
an upper bound on opportunities for better matching because nearby equal
drops can share a label. The input recordings had median frame spacings
of 152 and 151 ms and maximum gaps of 327 and 342 ms before artificial
loss. These recordings cannot measure the current live sampling cadence.

The local socket test verifies that an overtaken display frame can supply
small crops in timestamp order while only the newest full frame reaches
the display. Tests cover subscription changes, ambiguous starts, pauses,
fading repeats, damaged digits on white and a temporarily hidden item.
All 102 native reader tests passed. The isolated application run finished
1,672 tests with three skips and zero failures. No Windows desktop or
exhaustive live map test was performed.

## Training and Prices preview launch — December 20, 2026

The prior preview had exited. A new source snapshot matched the working
package. Qt verified the visible Prices page, compact display picker and
Compare maps control. KWin confirmed the previous position and size.
The market check completed. The preview launched with reading idle.

## Pickup and interface refinements — December 20, 2026

The annotated December 12 logs have 53 confirmable meso receipts and 35
confirmable item receipts across two clips. Each clip ends on one additional
single-frame receipt, excluded from the two-read target. Neither the before
nor the after counts credit those two messages.

At recorded cadence, the saved RGBA crops ran through the native Linux
pickup worker, six-crop queue, result admission and Training panel in
isolation. Identity proofs and session readiness were fixture supplied.
Clip A delivered 486/486 samples and counted 962 mesos and 45 item units.
Clip B delivered 230/230 and counted 574 mesos and 31 units. These equal
the annotated two-read targets. The single-frame endings were 11 mesos
and one Jr. Necki Skin. No live character or game input was used.

Offline stress test against the original ledger at `8234d85`, using the same
native observations in both runs. For each clip separately seed Python
Random with 63207, then run 180 trials. In each trial drop a random sample
of floor(frame_count / 10) intermediate frames, preserving both endpoints
and original timestamps. Match every credited receipt to a unique annotated
arrival of the same amount or item and quantity in the preceding 12 frames.

| Across 360 trials | Before | After |
| --- | ---: | ---: |
| Trials matching all expected receipts | 204 | 240 |
| Missed meso messages out of 9,540 | 177 | 108 |
| Missed item messages out of 6,300 | 117 | 83 |
| Credits without a matching receipt | 0 | 0 |
| Mesos credited out of 276,480 | 271,112 | 273,428 |
| Item units credited out of 13,680 | 12,407 | 12,441 |

This is a sensitivity test on two recordings. A stack of 25 arrows accounts
for 25 units but only one receipt. The 34 missed bow-arrow stacks and 20
missed crossbow-arrow stacks alone account for 1,210 missed units. Both
appear in only two consecutive readings before scrolling out or the clip
ending. Randomly removing one of those readings prevents confirmation.
Synthetic 50 ms native pairs separately test independently fading receipts
and reject repeated, brighter or near-simultaneous samples. No increase to
capture rate, queue length or retention window was required.

Isolated Linux UI checks used a disposable home, Xvfb, offscreen Qt and a
private session bus. At 520 × 944 and 460 × 840 a single-line shop row
measured 60 px and the connected controls 50 px. Checked display selection,
pause, pending resume and return to setup, long scroll names and ten-digit
amounts, history comparison and the previous/current/next quest layout.
A copied local catalog showed five Circulation Desk results in prerequisite
order, 623 launch prices, 10 other saved NPC prices and 36 unknown prices.
These counts are local evidence, not a promise for new installations.

The first whole-suite run found two standard potion caption regressions.
Inventory now retains “Standard variant reference” for both potions.
The second isolated application run completed 1,666 tests with three
skips and zero failures. The final compact-caption refresh check reran
56 pricing, offer, motion and identity tests successfully.
The 53 script checks passed, including source denial handling and the
new sparse-table review. The tests do not establish live game accuracy,
Windows capture behavior or the outcome of a future publisher run.

## Protected desktop preview — December 20, 2026

The old preview and its sharing helper had exited before launch.
The staged source matched the working tree. Qt confirmed a visible
Prices window and KWin confirmed its previous position and dimensions.
The preview accepted database revision 2 and drop pack 8. A market
check completed and displayed separate check and publication times.
Screen reading started idle and then delivered live 1920 × 1080 frames.


## Database source safeguards — December 20, 2026

The [revision 2 publisher run](https://github.com/zhuffman68/lupin/actions/runs/50593681996)
passed the 12 offline publisher checks. The collection step logged five
Classic Maple Wiki exports, three OSMS requests and one Lupin GitHub
archive request. The current data branch has neither of the superseded
revision 1 availability and stock files. The branch retains its Git history.
The collector now pauses the whole provider after 403 or 429 and records
that pause for subsequent scheduled runs. Refusal tests used mock
responses without contacting restricted sites.

287 Linux checks passed against an isolated checkout of the submitted
desktop code. A staged client running with the installed Python runtime
then loaded all 14 public data files in a clean database. It showed 2,214
items, 428 quests, 369 maps, 89 monsters and 93 skills. A disposable upgrade
kept local evidence and showed 2,421 items. Revision 2 includes 371 reported
NPC stock matches without prices. The unchanged check requested only
the manifest. Both databases stayed available during a simulated outage.

This change covers the public database workflow and updated source. It
does not patch older installations or an already running process.
The desktop release remained 1.0.11 during verification.


## NiaMeowDB access diagnosis — 2026-12-20

The public publisher report listed HTTP 403 on all five NiaMeowDB
indexes. A request with Lupin's User-Agent returned a plain-text denial
citing requests less than ten seconds apart and revoking any prior
permission. The response did not identify the original triggering run.
The GitHub and local collectors had both seen 403s. The six-hour job
interval does not pace the separate requests inside one run. The provider's
[tool rules](https://meowdb.com/reuse#tool-rules) require approval,
sequential spacing and stopping on a denial. This diagnostic made no
changes to the deployed workflow.


## Six-hour database publication and delivery — 2026-12-20

[Initial publication](https://github.com/zhuffman68/lupin/actions/runs/50578674865)
created database revision 1 on its own branch. The
[second run](https://github.com/zhuffman68/lupin/actions/runs/50578803079)
completed with zero changed files and retained the same revision.
The public stable desktop release remained 1.0.11. The first two runs
were triggered by the source push and a manual dispatch. Scheduled
execution is enabled and has not yet been observed.

A fresh Linux client validated the public manifest and 14 files with a
combined payload of 3,949,874 bytes. The installed runtime with the
updated client loaded this in 2.89 seconds in one test. A separate
upgrade simulation used a disposable database copy and the same recorded
responses. It requested the manifest and six files. Both cases produced
2,396 items, 428 quests, 89 monsters, 368 maps and 93 non-crafting
skills. A repeat requested the manifest only. A simulated outage
preserved search results across reopening and scheduled a retry.
The active desktop database was untouched.

362 focused checks passed on Linux, including cancellation rollback,
corrupt content and conflicting reports. The publisher passed six
standard-library tests on each GitHub run. Another 72 checks passed in
a staged Linux runtime. An isolated Settings window at 520 × 660 showed
the full database summary and report link. Windows execution and automatic
delivery to existing 1.0.11 installers were not tested. These installers
still use the earlier update format.

At publication five NiaMeowDB indexes returned HTTP 403. The report
retained the dates of the last successful public index checks. The shared
data includes exact ID fingerprints from historical public release indexes
and numeric shop stock records, without user settings, histories, personal
notes or workbook data. New and conflicting evidence remains reviewable
on the [data branch](https://github.com/zhuffman68/lupin/blob/database-data/REVIEW.md).


## Database update audit — December 20, 2026

All eight cached OSMS files matched the public December 17 manifest by
length and SHA-256. The Nia quest, monster and NPC shop indexes returned
HTTP 403 through Lupin's HTTP client. The legacy wiki request timed out.
Classic Maple Wiki’s six public JSON files for quests, maps, NPCs, shops,
items and monsters responded. Its 276 quest records lacked the sampled
December additions. The GMS Hub monster workbook was reachable. A
successful download alone does not verify an individual report.

GitHub showed public data revision 7 and an active, read-only weekly
review workflow with no runs listed. The local checkout contained revision
8 and the quest comparison. This audit did not trigger a publication,
change the running app, or write to the user's reference database.


## Quest pack 8 and market timestamps — 2026-12-20 UTC

330 focused Linux checks passed on an isolated display, covering database
replacement, quest index failures, schedule gates, chain search, market
refreshes and UI behavior. On both a clean database with the December 17
OSMS files and a disposable copy of an existing database, pack 8 yielded
428 searchable quests without a live release-index request. Simulated UTC
dates yielded 429 on December 31 and 430 on January 6. The catalog review
found zero unexpected quest additions, removals or name mismatches.

The offline Database panel showed five matches each for The Circulation
Desk, Jenny's Big Show and Defeat King Clang. The former title of 10629
opened its current record. Follow-ups from 10628 and 10629 were present,
Back restored the prior entry and Winter Box was hidden before opening.

The Prices panel fit the separate Checked and Published ages beside
Refresh market at widths of 460 and 520. A repeated successful publication
reset only the check age. A failed request retained both timestamps.
The source changes and pack were tested locally without modifying the
live preview or publishing a GitHub update.


## Quest availability audit — 2026-12-19

The local 433-record quest payload matched the December 17 OSMS manifest
by SHA-256. There were 397 IDs with evidence but 396 current ID/name
matches. Quest 10629 changed names. The last complete availability pass
was November 12. Both direct Nia monster and quest index checks returned
HTTP 403 during this audit.

In a disposable copy, adding evidence for 10012–10014, 10131–10135,
10219–10227, 10704–10713, 80031, 10429–10431 and the current name of
10629 raised searchable records from 396 to 428. Follow-ups from 10218,
10428 and 10628 reappeared. The collective Circulation Desk title still
had no search result. The live database and release pack were unchanged.

Sources include the [December quest guide](https://ms-classic.com/guides/new-victoria-island-quests-december-update),
[November quest guide](https://ms-classic.com/guides/new-victoria-island-quests-november-update),
[Light Fingers step 3](https://meowdb.com/msclassic/quest-tracker/10629)
and [December 17 patch record](https://gcmaple.com/en/news/50498).


## Live automatic market refresh — 2026-12-19

A passive check of the running Linux preview observed a full-market helper
launch and a successful cache update 1,799.93 seconds after the preceding
check. The publication advanced by 30 minutes, 66 reference amounts changed,
and 106 rows had newer observed sales. The database availability update
also ran. No manual check was requested during the observation. The stored
metadata records only the latest check and publication, so it cannot
establish the trigger or reconstruct every earlier run.

A separate test used the same preview modules with a shortened timer,
an isolated database and simulated responses. Four consecutive automatic
attempts covered a success, a failure, an unchanged publication and a
new publication. The timer remained armed and the watched quote updated.


## Shop lookup preview handoff — 2026-12-19

The staged source and helper matched the latest tested files. The Linux
UI reconnected to the existing capture helper and received a 1920 × 1080
frame. KWin reported the same display, position and window dimensions
before and after the replacement.


## Progressive shop results and room images — 2026-12-19

The first desktop preview opened on Prices and refreshed its market
reference. Screen sharing started afterward. The preview runs a separate
copy of the pre-change files, so subsequent helper builds did not affect it.

An isolated live Cursed Doll lookup under load showed 30 verified offers
after 7.35 seconds and then 70, 110, 150, 190, 230, 270 and 310 before
all 324 arrived at 14.03 seconds. The listing selection survived. In this
run the shop had a conflicting location report and no pin was shown.
The 11 ms reopen used the in-memory result. These measurements illustrate
one run and do not guarantee a fixed lookup duration.

323 focused source checks passed under isolated Linux Xvfb, including
a real child process with a shortened stall timer, simulated clock checks
of the 30-second cap, switching and reclaiming demand, retry after a
partial failure, and rejecting a mismatched cached room. The staged
source and new helper passed 34 checks under the installed Linux runtime.
The native fixture delivered two prefixes and a final table. A cached
room fixture used the verified map ID with new marker coordinates and
no JPEG transfer. Linux and Windows helpers compiled. Native Windows
WebView2 behavior remains untested.


## Where seen and position timing — 2026-12-19

Two successive read-only checks of the installed cache showed distinct
Cursed Doll timeouts 62 seconds apart. That build records only the
last attempt and cannot distinguish stalls within the page.

Isolated Linux WebKitGTK tests used temporary caches. The installed
helper took 13.2 s to display Processed Leather and 15.1 s to finish.
A paired comparison on Screw preserved all 309 offers in order and
the verified pin coordinates. Suppressing offscreen layout reduced
the first batch from 10.65 to 4.72 s and the shop check from 5.21 to
2.95 s. An intermediate version still timed out expanding Firewood.

After batching, the Qt panel returned 30 Cursed Doll offers in 2.62 s
and all 314 in 9.08 s. Clicking a first-batch listing started its map
immediately. A verified pin appeared 2.86 s after the click, stayed open
when the table finished and reopened from cache in 0.01 s. Screw and
Firewood first batches took 2.40–6.99 s, with complete tables in
6.18–9.59 s. These are individual observations under variable CPU load.
Some sellers lacked a usable position. One earlier Screw selection
collapsed on completion. A repeat kept it open. The original difference
was not captured, and exact offer matching remains required.

318 focused checks passed. After anchoring relative times to one clock,
both native helpers rebuilt and 102 focused checks passed, including
the Linux native preview fixture, unchanged and changed selections,
independent failure paths and refresh scheduling. The live timings
precede the relative-time adjustment. Windows WebView2 was not run.

## Market preview launch — 2026-12-18

The desktop source preview opened on Prices with the installed 1.0.11
runtime and helpers. Qt reported the window visible and exposed. The
automatic refresh accepted 1,870 prices published at 17:00:52 UTC and
scheduled the next check. No active sharing session preceded launch.
Screen reading started idle.

## Automatic market checks and grouped offers — 2026-12-18

447 focused Linux checks passed under isolated Xvfb and offscreen Qt.
The tests covered timer delivery with a shortened deadline, the configured
30-minute interval, manual cooldown, concurrent deadlines, cancellation,
failed requests, older publications and updating overlays without new OCR.
Six identical unit offers produced one panel card and six shop labels in a
fixture. Removing the first slot kept the card bound to a current offer.
Different asks, unverified rows, per-set prices and inventory descriptions
were checked separately.

A live startup check using an isolated copy of the price tables fetched
one MesoWatch publication and one daily archive. The current publication
advanced from 02:30:52 to 17:00:52 UTC with 1,870 priced items, survived
reopening the test store and stayed newer than the 02:30:52 archive.
The next automatic check was scheduled with about 1,797 seconds left.
No running user session or live game was used for UI testing.

## Sale age on price overlays — 2026-12-18

Compared a read-only copy of the saved quote rows in memory with one
isolated MesoWatch request using the installed 1.0.11 helper. The two
publications were generated at 02:30 and 17:00 UTC. At 17:19 UTC, 888
of the 1,625 matched quotes showing a sale age of at least 16 hours had
a newer sale in the second publication. Of 1,869 matched priced items
with identical IDs, names and units, 833 had changed reference amounts
before rounding. The check left the running app's cache unchanged.

## Weekly counter release coverage — 2026-12-18

The latest GitHub release was v1.0.9. Its tag matched the local commit
42a3c5bb8cfbeb865938ed13c9e51278cd46d5d6 and contained no weekly check-in
client. The 1.0.10 preview uses the live recognition guard. The aggregate
D1 query completed with zero rows written. Private counts and identifiers
are excluded from this record.

## Item cards and refresh preview launch — 2026-12-18

The staged Linux 1.0.10 preview matched the checkout and both tested helper
binaries. Qt reported the Prices window visible and exposed, with the new
RefreshButton and drop pack 7 loaded. No sharing session was running before
launch. Screen reading and Training started idle.

## 1.0.11 release scope — 2026-12-18

Version 1.0.10 was a local preview and package revision. The next public
release after 1.0.9 is 1.0.11. It upgrades both the public installation and
the higher local package revision. The pinned reader passed 100 release
tests on Linux musl. The Windows x64 reader and both market helpers built.
The [release verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.11/VERIFICATION-1.0.11.md)
records final package checks and limits. The signed update requires
reconnecting display sharing. Older entries below describe their dated builds.

### Package permissions and font fixtures

The release checks inspect the Linux payload for root ownership and
ordinary-user access. Staging normalizes modes after the public-tree
check so a restrictive build umask cannot lock users out.

In Wine, the standalone database widget changed width by three pixels
using its fallback font. The test now uses Lupin's bundled 12px interface
font. A generated Inter scroll title at 75% scale was unreadable with
Wine's full hinting and readable with vertical or no hinting. The fixture
pins vertical hinting for consistent spacing across platforms. This
checks tab flashes, slot outlines and title recognition at all five
scales. It does not establish recognition of every small rasterized
title in a live client. The OCR implementation is unchanged by this test adjustment.

## Item header and refresh feedback — 2026-12-18

Isolated Linux fixtures covered the 460- and 520-pixel windows, long
equipment and scroll names, offers, set pricing, low-volume warnings,
missing references and a ten-digit market value. A 320-row cached Bronze
Ore listing kept a 336-pixel viewport in the 520-pixel window during
idle, refresh and simulated failure. A failed check preserved the rows.
Tests exercised the 150 ms delay, 900 ms rotation, brief check and
warning, quiet fast completion, hidden and minimized windows, reduced
motion, chart retention and shop selection changes. Opaque summary
composition passed the existing pixel checks during tab slides.

Full Python discovery passed 1,625 tests with three skips. Its wrapper
reported an expired temporary GVFS mount after the test process exited
successfully. Cleanup was completed after that mount disappeared. The
staged Linux runtime passed the offline self-test and 226 focused checks
with one skip, including the final toolbar and app-check changes. These
were local UI and replay checks. No OS screen share, Windows session,
installation or publication was used.

## Drop reports preview launch — 2026-12-18

The Linux 1.0.10 preview matched the checkout and tested helper binaries.
Qt reported a visible Prices window, active drop pack revision 7 and the
Drop reports control. Screen reading and Training started idle. There
was no previous sharing session to transfer.

## Listings and training preview launch — 2026-12-18

The Linux 1.0.10 preview matched the checkout and both staged helpers
matched the tested binaries. Qt reported the Prices tab visible and
exposed at 524 × 979. No previous sharing session was running. Reading,
Training and pickup recording were idle on launch.

## Drop pack 7, workbook review and compact cards — 2026-12-18

The public comparison ran locally against OSMS's December 17 catalog
and Classic Maple Wiki's two JSON exports. The same comparison using
the saved, verified catalog files and downloaded exports produced no
unmatched pack identities or sample differences. Against r6, the reviewed
file added 32 direct relationships and removed none. All 99 measurements
matched the dated kill/drop counts. The read-only GitHub workflow was
parsed locally. It has not run on GitHub.

An audit on a temporary copy of the saved catalog and release evidence
produced the following distinct monster–item pairs. The private notes and
workbook were never copied into the app or shared data pack.

| Enabled sources | Pairs |
| --- | ---: |
| Previous local data | 1,528 |
| Same sources with r7 | 1,532 |
| r7 alone, retaining the same catalog and availability proofs | 201 |
| r7 and December 18 GMS Hub workbook with those proofs | 1,509 |

The additional local relationships were Darkwood's four crafting catalysts.
81 of 89 released monsters had a reported drop. Four missing entries were
invulnerable. A known drop does not establish a complete pool.

Lupin's HTTPS transport successfully retrieved the public English workbook.
A bare URL request had returned HTTP 403. The validated workbook contained
1,468 reports across 74 monsters and matched the saved December 11 import.
An isolated Linux runtime used temporary copies, a live Qt event loop and
the downloaded file. Applying it changed the open Green Mushroom view from
11 to 32 entries without reopening the card. The real history copy yielded
1,163 item units in 58 item/map groups. The journal did not modify reports.
The 460-pixel layout check covered a long scroll, a named ring, a set,
a missing quote and a cached Bronze Ore quote. A short title without an offer
put the detail tabs at y=77 in the card. The watch button remained in the
header. Tests checked stable summary pixels, resizing and selection.

Full Python discovery passed 1,620 tests with three skips. The staged
Linux runtime passed 213 focused tests and the offline self-test. The
final workbook dialog sizing and instructions were checked with the
real import and 44 follow-up tests. The running desktop instance was
left in place. Windows and a public deployment were outside this pass.

## Responsive listings and intermediate pickup samples — 2026-12-18

In an isolated 520 × 979 Prices fixture, the Where seen page used 308
logical pixels compared with its previous 180. The list itself had 247
pixels beneath fixed controls. A generated marker arriving after 2.25
seconds on an older offer passed the native WebKitGTK check at both
180- and 360-pixel map widths. With a cached Bronze Ore snapshot the
eligibility check changed from 15 to 267 of 333 offers. This only measures
which offers can request positions. Live pin coverage remains unmeasured.

A synthetic 1920 × 1080 capture produced a 675,328-byte intermediate
packet for a 640 × 255 log plus its verification tiles, compared with
8,294,400 bytes for the whole RGBA display. Packing, unpacking and
extracting the test identity and guards averaged 3.18 ms of CPU time
across 240 inputs. This excludes acquisition, actual IPC and neural OCR.
The local socket test checked a nonzero workspace offset, separate full
and pickup deliveries, and switching back without opening a new session.
A slow polling harness left partial display packets in the socket, so
the server correctly skipped extra samples. With Qt's regular event
loop, a 50 ms synthetic source and a 16 ms synthetic source each
delivered 50 full frames and 50 intermediate samples in order over
about five seconds at 1080p. These local transport tests exclude the
OS capture backend. Actual delivery may be lower under load.

Both original-cadence Linux worker replays delivered every sample, with
962 mesos and 45 units over 486 frames and 574 mesos and 31 units over
230 frames. Neither run had an interruption. A separate bright-scene replay
returned 419 mesos and 33 units. The two final one-frame receipts in the
first two clips still lack confirmation. The final ledger was also checked
against the captured worker replies after the last motion refinement.

| Altered older rows in recorded clips | Expected receipt events | Missed | Extra |
| --- | ---: | ---: | ---: |
| First 96 variations | 4,224 | 5 | 0 |
| Additional 300 variations | 13,200 | 12 | 0 |
| Further 180 variations | 7,920 | 13 | 0 |

These are deterministic variations of the same two recordings, used during
development. Each remaining miss lacked a second qualifying literal in the
scoring window. Removing entire frames remains harder. With 10% random
frame loss the ledger credited 36,466 of 36,864 mesos and 1,566 of 1,824
item units. With 20% loss it credited 35,458 and 1,476. Neither set had
extras. In independent generated sequences, all 4,340 stationary cases
and all 1,000 clean burst cases passed. There were 17 missed events of
6,632 and zero extras in 1,000 perturbed bursts. These results cannot
guarantee a live total or wallet agreement.

The full Python suite ran 1,613 tests with three skips and no failures
before the final motion guard and transport ordering changes. The
staged Linux runtime passed its offline self-test and 238 focused
tests with one skip, including the final guards and pending-packet test. All 100 Rust tests passed. Both Windows binaries
cross-compiled. No live Windows capture or new gameplay was used.

## Shop positions and pickups preview launch — 2026-12-17

The staged Linux 1.0.10 window reported visible and exposed on Prices.
The previous UI and sharing helper were already closed. Reading, Training
and the optional pickup replay remained off. This was a launch check only.

## Shop positions and pickup replay — 2026-12-17

Where seen now opens only a position or a short status below the listing.
The Linux WebKitGTK fixture exercised a position with no merchandise and a
generated JPEG. Pixel checks placed its marker at (70, 34) and (155, 28)
in 180- and 360-pixel panels. Qt tests covered both sorts, saved preference,
channel filters, unavailable and conflicting locations, old pins, late
responses, cancellation and animated expansion. A separate two-process
check confirmed that Cheapest persisted across launches. The compact rendering
check used a 195-pixel list with no horizontal overflow. These local checks
cannot establish live position coverage or current seller availability.

The same two saved swamp clips ran through both the preceding Linux preview
reader and the new one. Mean native processing time over the combined 716
crops was 7.22 ms before and 5.38 ms after. Individual inferences can still
exceed 100 ms. This is a single comparative replay on a shared computer.
It excludes screen transport and does not establish live end-to-end latency.

| Original-cadence Qt replay | Delivered | Mesos | Item units | Interruptions |
| --- | ---: | ---: | ---: | ---: |
| 84.904 seconds | 486/486 | 962 | 45 | 0 |
| 40.039 seconds | 230/230 | 574 | 31 | 0 |

The actual worker, queue and Training panel used recorded log pixels with
fixture readiness and same-frame character proofs. The manually marked
totals visible at least twice matched. The first clip ended on 11 mesos
and the second on one Jr. Necki Skin. Both appeared only once and were
correctly left unconfirmed. Masking a 223-pixel left margin and a 79-pixel
top margin together preserved both totals in direct replay. The first
masked clip reported two interruptions because an empty exposed area could
not prove the obscured top was blank.

Across 96 deterministic variants that hide or corrupt older lines, the two
versions missed 45 and 14 of 4,224 expected receipt events respectively.
The remaining 14 comprised four meso and ten item events. Neither version
credited extras in this test. These are repeated variants of two clips.
Deleting 10% of whole frames in 48 simulations still recovered only
36,466 of 36,864 mesos and 1,566 of 1,824 item units. With 20% loss the
new totals were 35,458 and 1,476. Stacks of arrows can leave the screen
before a second surviving frame. The tests establish neither complete
live pickup coverage nor agreement with a player's wallet.

Local checks covered replay opt-in, wrong-character rejection, epoch
changes, expiry, byte bounds and private ZIP export. The staged Linux
runtime passed its offline self-test and 183 focused checks with one
skip. Rust passed 98 tests. Full Python discovery passed 1,598 tests
and skipped three. The Windows reader and market helper both cross-compiled.
Windows execution, a fresh live training comparison and verification of
an actual seller pin remain untested in this revision. The running preview
and its session stayed open. No install or publication was performed.

## Free Market preview launch — 2026-12-17

The staged Linux preview opened on Prices on the centre display with the
seller lookup and filter controls loaded. The overlay helper was ready.
No existing sharing session was present. Reading and Training stayed idle.
The launch check did not request an item or seller.

## Free Market browsing — 2026-12-17

The isolated Linux helper emitted 30 early rows for Firewood at 9.62 s
and returned all 314 at 10.27 s. For Leather the timings were 7.17 s and
7.77 s for 340 rows. In the Qt view, Iron Ore showed 30 rows at 7.45 s
and 321 at 8.43 s. Diamond Ore showed 30 at 7.53 s and 148 at 7.86 s.
These are early and final results within each cold request. They do not
measure a reduction in total page load time. The short-lived helper
exits after each request.

Bronze Ore exposed a decimal price printed as 5.4 each for seven items
with no structured price. After supporting that format, the first 30 rows
appeared at 10.15 s and all 311 at 11.02 s. Selecting a seller loaded five
reported items in 3.98 s. The list and shop agreed on FM 2 and disagreed
on channels 18 and 26. The card warned about the conflict and hid the pin.
Prices, sellers and availability change between visits.

The seller page sometimes reported an older visit than the item list.
Live lookups verified merchandise, stale report handling and conflicts.
A local WebKitGTK fixture used an explicit marker and generated JPEG.
Pixel checks found the marker at the expected positions in 180- and
360-pixel viewports. No live pin was matched to a seller in-game. Narrow
and wide panel checks covered expansion, clipping, scrolling and conflicts.

The isolated full suite ran 1,588 tests with three skips and no failures
before the last refinements. All 93 focused checks passed after those
changes. The staged Linux runtime passed its offline self-test and the
14 shop tests with checkout test utilities. Both helpers built. Native
Windows capture and WebView2 execution were not tested in this pass.

## Shop sightings preview launch — 2026-12-16

The staged Linux preview opened on Prices on the centre display. The
market helper matched the tested bundle-price build. The updated error
messages were loaded and the overlay helper was ready. Reading and
Training were idle at launch. No fresh item lookup was requested.

## Silver Ore bundle prices — 2026-12-15

The rebuilt Linux helper loaded all 314 Silver Ore offers on a fresh
page and returned 30 days of sale history. Every price passed whole-number
validation. All rows matched in order after a temporary SQLite round trip.
The site's count changed between this check and the earlier 313-row
diagnosis. The tests left the user's cached results untouched.

Eight isolated WebKitGTK cases covered a valid rounded bundle, a conflicting
amount, malformed grouping, an empty amount cell, a fractional single item,
a fractional per-set price, a mismatched item and an incomplete table.
Only the valid bundle was accepted. The rejected tables returned the
expected reason without any partial seller list. The Windows helper
cross-compiled with the same script. Native Windows execution is unverified.

All 78 focused market and rendering tests passed. The full isolated
Python suite ran 1,578 tests with three skips and no failures. The
narrow-panel check kept the warning visible without horizontal scrolling.
The staged Linux runtime passed the offline OCR and overlay checks and
the bundled WebKitGTK fixture. The local preview was staged only.

## Silver Ore shop table — 2026-12-15

The saved Silver Ingot lookup had 88 listings. The subsequent Silver Ore
lookup saved 30 history days and a table error. The original HTTP status
was not recorded. An isolated WebKitGTK diagnostic reproduced one invalid
row out of 313 Silver Ore offers. The page, selected item and live-item
requests all returned HTTP 200. A bundle's structured per-item price was
fractional, so the whole-number check rejected it. No HTTP 429 occurred
in either diagnostic run.

An isolated prototype used the displayed whole amount only for a positive
fractional item price in a bundle when the two differed by at most half a
meso. All 313 rows in the second lookup passed the parser and a compact
document round trip. A local fixture reproduced the original failure and
verified recovery, disagreement rejection and single-item rejection. The
prototype did not change the app, the user's price cache or the preview.

## Where seen preview launch — 2026-12-14

The staged Linux preview opened on Prices on the centre display with
`where-to-buy-v1` loaded and the overlay helper ready. No active sharing
session remained to reuse. Reading and Training stayed idle. The launch
check did not perform a new shop lookup.

## Where seen and the public item page — 2026-12-14

The isolated Linux helper loaded the Firewood item page. An independent
comparison in that same view checked the displayed table against the
projected rows, by position. All 315 rows matched on seller, room, channel,
price, quantity, time, copies and manual marker. Of these, 29 had no channel,
83 showed multiple copies, one grouped nearby prices and 44 had the manual
marker. All rows retained their order after an isolated SQLite save and
reload. The scrolling widget painted four rows at each end of the test
viewport. The response also contained 30 days of sale history.

The initial comparison included copy and manual badges as part of the
price text. The final comparison isolated the displayed number and checked
the badges separately. This is a same-page comparison, with no verification
that a seller was still present in-game. The checked Firewood run took
19 seconds while the regression suite was active. A separate Work Gloves
lookup returned 194 offers. Timings and counts varied across page loads.

All 64 focused listing, card motion and rendering tests passed, including
a local WebKitGTK page with multiple batches. The Windows helper
cross-compiled. A physical Windows WebView2 run remains unverified.

The isolated full Python suite ran 1,575 tests with three skips and no
failures. A forced timeout on an existing 315-row fixture preserved every
row, order, original timestamps and the retry cooldown on disk. The staged
Linux preview matched the working Python tree, passed the offline OCR, media
and overlay checks and returned both rows of the bundled shop fixture.
The already open paused preview and live sharing helper were left intact.

## Firewood display comparison — 2026-12-14

At 11:58:55 NST the visible MesoWatch Firewood page showed more recent
sightings than the local response checked at 11:52:52. Two sellers
present on both lists matched on channel, FM room and asking price.
The site showed “now” and “3m” for them. The corresponding cached
observations were 752 and 662 seconds old at comparison time. All 18
recent, fully located Lupin rows came from the shop feed. The site's
room-first display differs from Lupin's channel-first order. These
were different observation times. No specific missing shop was verified.

## Shop sighting age check — 2026-12-14

A read-only replay of the cached Firewood response showed two feed
sightings 128 and 144 seconds old when the lookup completed. The item
snapshot was 52 minutes old and the separate feed about five seconds
old. The rows used the individual sighting times. None of the 235
saved shop-feed rows examined carried a removal flag. That sample
cannot establish whether the shops were still present or whether the
reported channels were correct. The 13 focused parser, cache failure
and age update tests passed. No lookup or display logic changed.

## Display preview launch — 2026-12-14

The Linux preview opened on Prices with the current display check loaded
and the annotation helper ready. The staged Python sources matched the
working tree and the native reader matched the tested release binary.
The panel was placed beside the game area on the selected centre display.
There was no active share to reuse. Reading and Training remained idle,
so this launch did not exercise live portal realignment.

## Equal-resolution display alignment — 2026-12-13

With three 1920 × 1080 outputs, Prices showed four current listings while
the label canvas was mapped at x = 3840. The shared image contained Lupin
on the centre monitor at x = 1920. The OS pointer at (3065, 351) matched
the visible cursor at local (1145, 351). The right monitor would reject it.

The live preview was transitioned to the centre display with the same
sharing helper. Once the Lupin panel was beside the game, the shared image
showed four aligned labels. The later tray state was Paused and was left
alone. Inventory hover was checked by coordinate replay, with no game input.

The automatic check was tested separately. A saved frame, replayed with two
distinct capture timestamps and simulated monitor metadata, matched all
three controls at the same position. It corrected the selection once without
ending the share. Isolated tests covered stale and partial readings, missing
metadata, full-workspace crops, throttling, manual selection, Training and
the pointer conversion. All 213 related tests passed. A focused 35-test run
also passed with the explicit pointer assertion. The live preview used the
earlier helper and a corrected saved setting. Automatic realignment still
needs a live run with the new helper. No package or release changed.

## Pickup continuity and confirmation — 2026-12-12

The same manually reviewed swamp strips were replayed through the local
native worker, capture admission and Training panel. Capture readiness and
character proof were fixtures. The second pass delivered the same images
at a controlled ten frames per second. This exercises the queue under load
without creating extra sightings. It does not measure desktop capture speed.

| Recorded sample | Confirmable arrivals | At original timing | At 100 ms per crop | Unconfirmed at end |
| --- | ---: | --- | --- | --- |
| Party EXP | 64 | 486/486 crops, 962 mesos, 45 units | 486/486 crops, 962 mesos, 45 units | 11 mesos |
| Swamp | 24 | 230/230 crops, 574 mesos, 31 units | 230/230 crops, 574 mesos, 31 units | 1 Jr. Necki Skin |

Both final pickups appeared just once. Closing the ledger produced one
unconfirmed reading per log. Replaying the original readings now produces
zero interruptions where the earlier release candidate recorded 34 warnings.
The original candidate already had the correct confirmed totals on these
two unmodified recordings. The November 180-crop control still yielded
419 mesos and 33 item units.

Direct native replay recovered the fading +36 at frame 239 and both +63
lines at frame 153 of the second sample. The earlier reader had read one
as +83 in that frame. A separate damaged-digit test rejected a truncated
+63 that could previously become +6. Fading visual matches never supplied
a literal observation. Two 630-frame compositing runs each matched 17 of
18 scenarios. Both held the first +63 on an ambiguous initial frame.
Starting from a verified empty log recovered the full 7,346 mesos in each
bright-background test.

| Controlled disruption | Outcome |
| --- | --- |
| 4,340 stationary stacks with missing, dim or misread rows | No new credits |
| 1,000 clean bursts with repeated receipts and EXP | All 6,691 arrivals counted |
| 1,000 bursts with 15% of older rows randomly disturbed | 51 of 6,632 arrivals missed, no extra credits |
| 96 replays masking dim rows for two to four frames at a time | 4,179 of 4,224 arrivals counted, no extra credits |
| 714 starts at different points in the recordings | 25 of 2,017 opportunities missed, no extra credits |
| 714 stationary holds including a delivery interruption | No extra credits |

An independent set of 1,000 clean bursts matched all 6,590 receipts.
Another 5,600 generated bursts varied line intensity and older-row loss.
None generated extra credits. These tests reuse controlled cases and
overlapping windows. Their ratios cannot predict live accuracy.

Dropping 10% of entire intermediate observations at random in 48 runs
retained 36,466 of 36,864 mesos and 1,566 of 1,824 item units. Dropping
20% retained 35,403 mesos and 1,474 units. Both sets had zero unmatched
credits. Losing one of two observations of a bundle can exclude every unit
in it. Screen reading cannot recover receipts hidden between captures.

All 97 native tests passed. The isolated Python suite ran 1,565 tests with
three skips and no failures. The staged Linux runtime passed the OCR, media
and overlay self-test. After the local preview handoff, Training was visible,
tracking was stopped and the same sharing helper was delivering live frames.
A fresh live training run and Windows screen capture have not been verified
in this pass. The installed package, earlier records and releases were unchanged.

## Inventory prices and crafted items — 2026-12-12

The original saved Gold Nordic Helm was a passing control. In replays with
a dark warm patch or a partially covered title dot, the old reader could
lose the name or follow the equipped panel's higher title row. A generated
comparison even returned the maker instead of Emerald Staff. Five controlled
cases failed before the patch. All passed with the new reader. The ordinary
and covered-title controls still reject a missing primary when necessary.

A second reproduction moved through the future title rectangle before
hovering a Red Potion or Emerald Staff. With the old code both native replies
could identify the item yet no card appeared during a 1.7-second hold. Both
appeared after one submission in the revised isolated test. A prior price
fading over the new title now releases its layout and allows a fresh read.
Zeco also displays with its independently verified 32-pixel glyph rectangle.

The real native reader, Python admission and offscreen annotation painter
matched all 26 archived inventory checks, two Overall Armor DEX Scroll checks
and 20 controlled variations of archived Gold Nordic Helm and Zeco panels.
The latter included previous pointer paths, equipped comparisons, weak
markers, warm backgrounds and hidden titles. No wrong-item card appeared.
These runs used controlled market and artwork responses and both automatic
and manual reading modes.

A separate 144-frame placement check exposed a masked-border failure in the
12 frames with inventory above the right side of a shop. Using reconstructed
shop-label rectangles, the earlier reader bound none of those 12. The
revised reader and offscreen painter showed the correct Axe Pole Arm in
all 12, including the three where scenery extended one rail below the panel.
The complete placement replay then painted the expected Axe Pole Arm on
144/144 frames from 12 placements, four pointer locations and three cursor
phases. Mask boxes were reconstructed for the overlapping right pane and
lower middle positions. The median first correct draw was 102 ms in this
replay, which reuses a single item and includes no live capture delays.
Additional generated cases reject missing and contradictory rails. These
tests use saved images, with no movement or input sent to the game.

The hand test checked 111 unobstructed 1× samples and rejected 33 other or
obstructed samples. Composing these hand phases over the saved helmet at
four offsets yielded 36 of 36 accepted same-item transitions, up from 18.
All 36 deliberately changed icons were rejected. The 90 Rust tests passed.
The isolated Python suite ran 1,542 tests with three skips and no failures.
The staged runtime passed its offline OCR, media and overlay self-test.
The Inventory preview opened on Prices with live frames from the original
sharing helper. Training stayed stopped. No package or release was changed.

These tests do not reproduce the user's exact current item, live compositor
or a physical Windows session. A standalone item with its entire title
marker missing can still remain unbound. Fully hidden names stay unpriced.

## Murky Swamp pickup replays — 2026-12-12

This earlier checkpoint predates the interruption counter above.
Two samples used only the 640 × 255 pickup strips already submitted to the
running preview's worker. A frame-by-frame manual tally excluded receipts
visible on the initial frame. The previous preview binary and ledger were
replayed from a cold start. The revised code was also replayed at the original
timestamps through PickupFrames, PickupWorker, capture admission and the
Training panel. Identity and capture readiness were supplied by fixtures.
The local item catalog came from an isolated copy.

| Sample | Crops delivered | Previous mesos | Confirmable mesos | Revised mesos | Previous item units | Confirmable units | Revised units |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Party EXP, 84.9 s | 486/486 | 499 | 962 | 962 | 2 | 45 | 45 |
| Swamp, 40.0 s | 230/230 | 153 | 574 | 574 | 3 | 31 | 31 |

The first sample ended on a single observation of 11 additional mesos and the
second on a single Jr. Necki Skin. Both stayed uncredited. The two consecutive
63-meso drops, 25 arrows for bows and 18 crossbow arrows were counted correctly.
That earlier ledger recorded 21 and 13 uncertain transitions respectively.
An uncertain transition does not establish that a pickup was missed. These
samples cannot establish what disappeared between captures or was fully hidden.
An earlier 180-crop replay retained 419 mesos and 33 item units.

Replaying the two timed traces through the same ledger as the Inventory
preview reproduced all 34 gap increments. All came from unmatched nonempty
views. Of these, 32 contained only unknown rows and two contained only EXP
or party EXP. The increments included runs of up to three consecutive frames.
Neither trace had a known obstruction or a gap longer than 1.5 seconds.
This breakdown applies only to these traces. Saved history stores a total.

Visual inspection of the 34 flagged crops found an example at 41.94 s in
the party replay. The +36 line was recognized on frames 235–238 and credited
on 236. In frame 239 the fading line was still legible by eye. Reconstructing
the native ink mask showed that four of the 401 foreground pixels had fallen
outside the color threshold, all in the last 17 columns. That frame returned
an unknown row and raised the gap count from eight to nine. The running
total stayed at 503. The second replay also recorded consecutive gaps on a
single +39 EXP message, then recognized that same message again.

A separate stress test removed a random tenth of the intermediate **readings**
from each timed trace in 50 trials per sample, preserving the original times
and first and last observations. This tested the ledger after recognition.
It credited 74,995 of 76,800 confirmable mesos and 3,399 of 3,800 item units
across those trials with no unmatched extra credits. Losing either sighting
of the short 25-arrow receipt accounted for 325 missed units. This is a
deliberate loss scenario using two logs. Live accuracy can vary.

All 90 native tests and 105 focused Python tests passed in isolation. The
full Python suite ran 1,527 tests with three skips and no failures. The
Manjaro preview switched to the Training tab and received live frames from
the original sharing helper. The previous session was saved. No new session
was started by the handoff. The installed package and public releases were
unchanged. Live pickup totals with the revised preview and native Windows
capture have not been independently verified.

## Local 1.0.10 build without translation

The preview ran from the staged Linux package and opened with Prices, Training
and Database. Its Prices and Training shortcuts and Database search footer
passed the UI tests. The staged runtime imported NumPy, and it contained no
Korean workers, models or translation-specific inference wheels.

| Package | 1.0.9 download | 1.0.10 download |
| --- | ---: | ---: |
| Arch / Manjaro | 429.57 MiB | 125.81 MiB |
| Debian / Ubuntu | 402.17 MiB | 105.74 MiB |
| Windows Setup | 390.79 MiB | 93.82 MiB |

The Arch package's installed size fell from 831.07 MiB to 375.99 MiB. Isolated
pacman and dpkg transactions upgraded from 1.0.9 with dependency checks bypassed
in the test roots. Both removed the old payload, passed file verification, and
removed the program while preserving a per-user marker. The staged Linux
self-test passed actual OCR, Qt media and annotation IPC. All 34 focused tests
passed with the packaged runtime. The source suite ran 1,504 tests with three
skips and no failures. All 39 packaging-tool tests passed.

In an isolated Wine prefix, Setup upgraded from 1.0.9, removed the legacy
translation modules, model folders and wheels, and preserved user data. The
packaged Windows self-test passed OCR and annotation IPC. The uninstall removed
the program directory and retained the user marker. Wine used the existing
WebView2 bypass for installer testing. The live Linux preview opened with
reading idle because there was no active share at handoff.

## Top Movers thresholds — 2026-12-11

Using the December 10 11:00 UTC and December 11 12:00 UTC cached market
publications, the new ranking compared 293 items and filled both ten-row lists.
Green Pilfer fell below the 15-report minimum and Pig’s Head fell below the
5,000-meso floor. Sai stayed eligible with 24 and 63 reports and a 125,000-meso
gain. Weekly had no seven-day baseline in the live archive. A fixture checks
the exact 15-report and ±5,000-meso boundaries in both Daily and Weekly.
The 68-test market and Prices integration run and the 25-test row and
navigation run passed. An isolated 460 × 840 window rendered both median
prices and report counts, with no horizontal scroll. The narrow delegate test
also checks full-length values and accessible labels. The full isolated source
suite ran 1,515 tests with three skips and no failures.

The local Prices preview reopened directly to Daily Gainers from a staged
copy matching the current source. It displayed ten eligible rows and saw drop
pack revision 6. Screen reading was idle at launch.

## Manhole Cover source — 2026-12-11

Before revision 6, Manhole Cover had no matching drop, box or acquisition rows.
The installed build opened an isolated Database view with the new report and
showed Ligator in Item Sources and Manhole Cover in the level-31 Ligator's
Drops. The row reads Player observed and links the report for The Swamp of
Despair II. The duplicate level-21 party quest Ligator had no matching row.
The stored rate was unknown. The local user database then adopted revision 6.
All 76 focused database tests passed.

## Hearth and Hollow throwing-star sources — 2026-12-11

The active catalog was the December 9 OSMS generation. The local drop pack was
revision 4 and the live community endpoint returned HTTP 403 when checked.
Revision 5 adds four patch-era star reports and six earlier Classic World
relationships. A copy of the local database gained four distinct pairs and lost
none. The prior pairs were already present in personal report supplements.

The installed runtime loaded all ten pack rows in a database copy without
private supplements and returned matching items and monsters with unknown rates.
It then applied revision 5 to the local per-user database. In an isolated app
window, the installed Database tab showed the four new entries on both Item
Sources and Monster Drops, with the report labels, dates and matching links.
The 76 focused reference tests passed. The full isolated source suite ran
1,513 tests with three skips and no failures.

The installed importer validated and saved the December 11 GMS Hub workbook
with 1,468 reports across 74 monsters. Reopening the store with that supplement
raised combined coverage from 1,399 to 1,527 distinct pairs. No previously
displayed pair vanished. The open preview retains the workbook it loaded at
startup. Its pack lookups read revision 5 from SQLite.

## Prices motion polish — 2026-12-11

In isolated Linux GUI tests, the 460- and 520-pixel Prices views kept the
expanded watchlist and lower panels aligned during a full-body slide and rapid
reversal. The 73 focused tests also covered search return, filter geometry,
ranking selection and the History source switch. Thumbnail checks covered
intermediate painted pixels and an immediate result for hidden or reduced-motion
views.

The full run had 1,509 passes, three skips and one Training thumbnail assertion
that expected fully visible artwork on arrival. The fixture now advances the
fade before checking the final pixels and opens Training History through its
normal row click. The 132-test focused rerun passed against the final fixture
and the same application code.

The 125.83 MiB Manjaro package upgraded an isolated pacman root from 1.0.9-1
to 1.0.10-2. Package verification reported 5,979 files with no changes. The
bundled OCR, Qt media, TLS and independent annotation checks passed. The same
package then installed via pacman on the desktop. The staged 1.0.10 Prices
preview opened on Prices with reading idle.

## Translation package footprint — Lupin 1.0.9

Regular files in the staged Arch package total 831.05 MiB. The Korean OCR and
translation bundles account for 306.20 MiB, and their dedicated Python wheels
account for 147.48 MiB. The installed Arch wheel records and model files gave
the same subtotal. The staged Windows payload has the same models and 107.41
MiB of dedicated wheels out of 652.11 MiB total. Shared dependencies such as
NumPy, Python and Qt remain in the base app size.

The standalone Arch translation subset compressed to 302.83 MiB with the
release zstd settings. The v1.0.9 Arch download is 429.57 MiB. Compressing the
subset separately estimates its contribution to the download.

## Hearth and Hollow catalog coverage — 2026-12-09 patch

The preview's local database matches the December 9 OSMS manifest and its item
payload hash. All seven announced equipment records have the correct required
level and base attack or defense. Applying reviewed pack revision 4 to a copy
of the live database made all 45 checked items searchable: seven equipment
pieces, 14 Road Home rewards, 17 Happyville items and seven Cash Shop items.
The check also verified Heavenpiercer in the Prices catalog, the Darkwood and
Firefly Earrings link in both directions, and the box, furniture and exchange
sources. The January Winter Box quest and unverified King Clang variant stayed
unlisted. Official drop and reward links leave rates unknown.

The 90 focused reference tests passed, including exact identity and catalog
date checks, same-revision migration, and reuse of the bundled revision when
the shared pack is older. The full isolated Linux suite ran 1,671 tests with
three skips and no failures. The local source preview opened the Firefly
Earrings Database card with revision 4. Screen sharing expired before the new
preview subscribed, leaving reading idle. Database and Prices search use the
catalog independently of capture.

## Shared market pricing — 2026-12-09

The default-branch collector created the data-only prerelease in
[GitHub Actions run 48417427470](https://github.com/zhuffman68/lupin/actions/runs/48417427470).
Its first archive is 81,274 bytes with one shared date from the 22:00:52 UTC
publication. The normal `SnapshotUpdater` downloaded and imported it into an
empty temporary cache. The import contained 2,219 exact market rows, including
1,783 priced items. An item's archived point matched its imported reference.
GitHub's stable latest-release endpoint still selected v1.0.9. A separate
collector fixture on the public branch code confirmed the same-date skip and
the projected field allowlist.

A synthetic archive with 30 dates and 1,800 daily prices was 670,647 bytes.
On this Linux test host its import took 188 ms and the selected item's 30-day
history read took 30 ms. Both paths run off the GUI thread.

The first real Daily and Weekly rankings need two shared dates one day apart
or seven days apart, respectively. Test fixtures cover both comparisons and
missing dates, retention, the manual-refresh cooldown, cached lookup, backup
asset recovery and replacing today's chart point without inserting a saved date.

The isolated Linux suite ran 1,667 tests with three skips and no failures.
After preserving the legacy quote serialization, all 33 targeted pricing
tests passed. The previous public client also read a cache saved by the new
client in a separate temporary checkout.

The desktop source preview opened on Prices and responded to app-local
activation. Its normal cache held the shared date and all 1,783 price
references after launch.

The first scheduled collection succeeded on December 10. The public archive
was 92,091 bytes with valid references from
December 9 at 22:00:52 UTC and December 10 at 11:00:52 UTC. The preview's
December 11 00:30 UTC check saved the same two dates. Running the actual
ranking against its cached released catalog compared 662 items and filled
both Daily lists. Weekly is waiting for an archived date seven days earlier.
[Workflow run](https://github.com/zhuffman68/lupin/actions/runs/48536364330)

## Item History ranges — 2026-12-09

The 75 focused Linux tests passed under isolated Xvfb with Qt offscreen.
They cover a centered point for an item with one older sale, date gaps,
keyboard inspection, the appearance of range controls as reports arrive, and
continued visibility as recent reports age out. Navigation and Top Movers
checks exercise opening the shared item card from a ranked row.
The full isolated Linux suite ran 1,677 tests with three skips and no failures.

## Top Movers — 2026-12-09

Saved-data tests exercise 24h and 7d rankings, both directions, sale
count and age requirements, unit and name mismatches, checkpoint gaps and
retention. The Prices tests cover same-publication startup, selecting a ranked
item, returning to search and clearing a search with reduced motion.

An isolated 460 × 840 fixture fits all ten rows without scrolling. The source
preview opened directly to Top Movers without capture and recorded its first
live checkpoint from the normal refresh. The checkpoint contained 872
qualifying quotes from the 11:30 UTC publication. The live view is collecting
the first daily and weekly baselines.

The final isolated Linux suite ran 1,676 tests with three skips and no
failures. The targeted price and navigation suite passed all 52 tests.

## Pickup text over moving scenery — 2026-12-07

Two 144-frame controlled replays composited known notices over panning
scenery. Both contain 274 mesos and five item units. With the wider notice
inset, the earlier reader recorded 216 mesos and three items. With faster
pans and a six-pixel inset, it recorded 200 mesos and two items. The rebuilt
reader recorded 274 mesos and five items in each and reported no arrival
gaps. Each timed replay delivered all 161 jobs through the normal queue
and Training panel, including the initial and final repeated frames. The
original recorded clips still matched 274 / 5, 258 / 10 and 419 / 33. The
419-meso reference also passed through that queue with 197 jobs delivered.
The controlled Qt fixture counted one item and 29 mesos through a pan and
reversal, with no gains before or after the notices.

The full isolated Linux suite ran 1,671 tests with three skips during
implementation. After the final scene-margin change, the 116 focused
Python tests and 87 Rust tests passed. The source preview reopened on
Training with the rebuilt reader available. Its previous desktop sharing
connection closed during the reload. No new live subway pickups were
available during this check.

## Pickup completeness check — 2026-12-07

The new synthetic scenery case returned empty with the earlier reader even
though the notifications were visible. The current reader found one Green
Mushroom and 29 mesos, with zero gains during the blank portions.

Two OBS segments replayed through native OCR and the arrival ledger matched
their manually counted post-start receipts exactly. The 168-frame segment
credited 274 mesos and five items. The 152-frame segment credited 258 mesos
and ten items. The initial receipts were seeded. The 180-frame annotated
reference clip credited 419 mesos and 33 item units through the ordinary
queue, pickup worker and Training panel. All 197 submitted jobs, including
seed and final repeated frames, were delivered. The same receipts composited
over busy scenery with overlapping foreground details remained an undercount
case. These results establish coverage for the recorded clips and the new
fixture. The live share supplied no new pickups during this check.

The isolated Linux suite ran 1,670 tests with three skips before the final
check for clear gaps around a recovered row. After that check was added, all
115 focused Python tests and 85 Rust tests passed, and the replays above
matched the same totals. The open source preview resolves the rebuilt reader
on its next pickup worker start.

## Pickup notices inset from the game edge — 2026-12-07

An existing share supplied a 21-second, 121-crop swamp sample. All 121 crops
returned empty with the previous reader despite visible notices. On the same
sample, the rebuilt reader and the normal Training pipeline credited 337 mesos
and four item units, including Pie Flour and Jr. Necki Skin. The replay admitted
all 121 crops and one seed with fixture character proof. Faded rows still caused
intermittent missed reads. The earlier 180-crop clip retained its independently
annotated totals of 419 mesos and 33 item units.

The previous reader failed the added 16-pixel gutter fixture. The rebuilt
reader recovered both item and meso arrivals in that fixture. All 42 focused
Python checks and 85 Rust checks passed. The full isolated Linux suite ran
1,669 tests with three skips and no failures. The running preview and sharing
socket were preserved while the pickup subprocess reloaded and read fresh
crops. The report referred to the subway, and live replay evidence for this
change came from the swamp.

## Training layout refresh — 2026-12-07

The current source was rendered on an isolated desktop in idle, warmup,
active Percent and Both, log-covered and paused states. At 520 × 840 and
460 × 840, the screenshots and viewport checks showed zero horizontal and
vertical scrollbar range. The EXP and MESO values shared column boundaries.
The long scroll name and quantity fit in the receipt row at 460 pixels.
Idle, warmup, active and covered states preserve the card bounds in the same
EXP display mode. A motion-enabled check at 460 pixels confirmed notice fades,
receipt transitions and digit rolls without moving the figures, overlay toggles
or Map label field.

The 82 focused checks covered the Training panel, pickup counts, history,
on-screen overlays and capture transitions. The full isolated Linux suite ran
1,669 tests with three skips and no failures. The desktop preview opened the
updated Training tab at the saved 506 × 898 size with its display selected
and zero scrollbar range. It opened idle because there was no active screen
share at relaunch.

### Card alignment follow-up

The three cards share their heading, caption and value positions at 520 × 840
and 460 × 840. The latest receipt spans the two rate columns. The scroll
name in the rendered sample wraps to two lines at 460 pixels, and the layout
test checks that the text fits alongside the quantity. Covered and paused
Both-mode checks report zero scrollbar range. The relaunched Wayland preview
opened Training at the saved size and reported the aligned totals. The full
isolated Linux suite ran 1,669 tests with three skips and no failures.

## Item pickup completeness and accuracy — 2026-12-07

The archived 180-frame training sample still credits all 33 annotated item
units across seven labels and 419 mesos. With eight simulated 200 ms sampling
offsets, the previous ledger credited 15 item units twice and 33 six times.
The revised ledger credited 33 at all eight offsets. Both versions retained
the two-observation rule, leaving one sparsely observed 14-meso receipt
uncredited at the two offsets. At 250–400 ms, shorter-lived receipts can
still lack enough observations to count.

The original-cadence replay through capture admission and the Training panel
delivered all 180 saved crops and one seed reading with zero coverage gaps.
The real catalog resolved all seven item labels, and both totals matched the
annotation. This replay supplied fixture game readiness and character proof.

Regression fixtures reproduce an item obscured between visible receipts,
duplicate scroll anchors in a full log, quantity changes on a stationary
notice, exact and uniquely clipped names, and adjacent notices joined in one
contrast band. Native masks and the arrival ledger both keep seeded old rows
separate from new confirmations. The full isolated Linux suite ran 1,669 tests
with three skips and no failures. All 85 Rust checks passed. Fresh live training
was outside verification.

The requested Wayland preview relaunch opened Training from the current
source, with the revised pickup ledger, rebuilt reader and saved display
selected. The previous sharing session had ended, so the preview opened idle.

## Inventory descriptions at the right edge — 2026-12-06

A replay of a saved Axe Pole Arm hover cropped one pixel from the right edge of
the visible border. The previous reader returned no inventory title. The rebuilt
reader identified Axe Pole Arm, and the Python reader accepted the inventory and
frame proof. It rejected crops that also removed the middle stroke. Another 63
sampled frames from earlier right-edge recordings preserved their previous title
and ownership results.

Generated cases cover a wide scroll and an inventory equipment description beside
its equipped comparison. The 85 Rust tests passed. The full Linux suite was
stopped when the user could no longer reproduce the live issue. The preview and
its sharing session stayed open.

## Training cards and overlays — 2026-12-06

The Training page was rendered in an isolated Linux desktop at the default
520 × 840 size. Idle, warmup, active Percent and Both, and paused views had
zero scrollbar range. The populated view showed the latest item, overlay
toggles, map label, notes and History. The EXP card at the minimum 200-pixel
overlay width fit raw EXP/hr and ETA on the same footer line beneath the gain.

The regression checks cover Both and Raw mode changes, the one-second cover
notice delay, the latest item's exact image and visibility scope, and the
default Training viewport with pickup data and saved-map text. The full
isolated Linux suite ran 1,660 tests with three skips and no failures.

The latest Wayland source preview relaunch restored the saved 506 × 898
window and selected display. Training opened with the Items card visible
and zero horizontal and vertical scrollbar range. The previous sharing
session had ended, so the preview opened in idle mode.

## Meso and item pickup recognition — 2026-12-06

An authorized 33-second screen sample showed visible white pickups against
subway scenery. On its 189 crops, the old native reader reported 170 empty
logs and 19 unreadable logs, and the ledger credited zero pickups. The patched
reader delivered all 189 crops through the normal pickup queue and Training
panel in an isolated original-speed replay. It credited 300 mesos and three
item units. The median delivered interval was 150 ms and median worker service
time was 68.8 ms. The replay still recorded ambiguous frames during fading
and scenery movement.

The earlier annotated 180-frame sample again credited all 419 mesos and 33
item units with zero gaps. An automated textured-background example verifies
that adjacent EXP notices stay distinct from meso and item receipts, each
pickup counts once, and scenery alone leaves the log empty. The seven focused
native OCR integration tests and all 85 Rust tests passed. The full isolated
Linux suite ran 1,658 tests with three skips and no failures.

The live screen was sampled through the existing share. The patched worker's
counter results were verified by replay in an isolated Linux desktop.
The preview and sharing helper stayed running during those checks. At the
subsequent requested relaunch, the preview restored the selected display.
Both native worker processes used the rebuilt reader, and the pickup worker
received fresh frames from the new sharing session.

## Training pace scheduling — 2026-12-06

An authorized passive sample recorded 18 EXP crops across 38 seconds. The
native reader accepted 15 in a separate replay. The live overlay showed an
explicit Pause at 1:13, which accounts for the idle pickup worker during the
observation. The existing preview and sharing session stayed open.

A before/after replay of the same shared frame used the native reader in a
private desktop with standard price reading enabled. In equal-duration runs,
valid EXP results rose from seven to ten, and the longest interval fell from
2.701 to 1.051 seconds. The virtual-clock regression covers the full warmup
with alternating readable and unreadable results. The 112 focused capture,
EXP and overlay checks passed, including the raw-mode units regression.

The original-cadence pickup replay delivered all 180 crops with zero coverage
gaps, a median interval of 150 ms and a maximum of 601 ms. It recovered 419 mesos
and 33 item units. One-second downsampling recovered 263–332 mesos and 7–10 item
units across ten start offsets. The full isolated Linux suite ran 1,657 tests
with three skips and no failures.

The relaunched source preview was visible with its saved display selected.
Startup confirmed that both the Training scheduler and Where seen filters loaded
from the working source.

## Recent shop reports — 2026-12-05

The rebuilt Linux WebKitGTK helper fetched Orange Whitebottom Boots through
the ordinary MesoWatch page on an isolated desktop. The price snapshot was
45.7 minutes old and the shop feed was 1.1 minutes old. Four complete-location
reports were newer than the price snapshot. The merged data offered three
recent, located leads and 81 earlier or incomplete leads. Actual vendor
presence in-game was outside this check.

The 46 focused parser, service and Qt checks passed. They cover exact matching,
source clock independence, last-good data, missing or moved locations, and
opening and closing More sightings without a new request or replacing the
retained recent rows. The Windows WebView2 helper cross-compiled successfully.
The full isolated Linux suite ran 1,655 tests with three skips and no failures,
including the native helper's local shop-feed fixture.

## Shop sighting age audit — 2026-12-05

The saved Orange Whitebottom Boots detail download succeeded 25 minutes after
the source publication. Its newest row, CH 1 · FM 18, was already 33 minutes
old at download. Of 50 rows, 47 were at least an hour old, and five were at
least a day old. Replaying the saved document through the production parser
preserved the channel, room and sighting time across two check times.

The public MesoWatch item page showed a newer sighting labeled as outside
the current price set. The page and saved snapshot establish a reporting lag.
The vendor's live presence could only be confirmed in the game. All eight
listing parser tests passed.

## Standard variant prices — 2026-12-05

An isolated desktop run passed 18 focused checks. Inventory fixtures route
both potion titles through the normal source-bound tooltip path and show their
standard prices. A shop fixture verifies a neutral price, a snapshot refresh
and removal of the hint when a second variant gains release evidence. The
fixtures also cover pointer departure, distinct Blue Moon icons, missing or
different cosmetic sprites, market-only evidence and time-limited variants.

A read-only replay of the local Classic World catalog and market data showed
14 standard prices, including Red Potion, Blue Potion, Elixir, lesser scrolls
and Elizabeth Gloves. Blue Moon, Lemon and Return Scroll - Nearest Town did not
qualify. The replay used cached public artwork and no live game capture.

The full isolated Linux suite ran 1,651 tests with three skips and no failures.
The reopened Wayland preview was exposed, received frames from the same
sharing process and loaded both potion references. The sharing process kept
its original PID and start time across the preview handoff.

## Same-name potion identity audit — 2026-12-05

Read-only queries loaded the saved Classic World catalogs and market snapshot.
The production resolver left Red Potion (`2000000` and `2000007`) and Blue
Potion (`2000003` and `2000008`) ambiguous with exact title text. Replaying
each cached sprite in a synthetic shop row also left its identity ambiguous.
The sprites match within each pair, and each standard ID has independent
release evidence and a saved market quote. The alternate IDs lack release
evidence in this cache. This audit did not establish their live availability.

The full catalog had 115 shared exact titles. In 44 groups one ID had release
evidence, including 30 with a saved price. In 18 groups multiple IDs had
evidence, and in 53 groups no ID had evidence. The counts describe this cache.
The existing item identity, release availability and market lookup suites
passed all 21 focused tests. No live capture or application changes were
needed for the audit.

## Source preview — 2026-12-05

The native reader was rebuilt from the current source. The offline self-test
passed using the installed Qt 6.12 runtime, including the shop fixture and
annotation helper. The source preview opened on Wayland in idle mode with the
item overlay checkbox available. Startup and visibility were verified through
the preview and its local control socket.

## Animated pickup strip — 2026-12-04

The isolated Linux run passed 158 focused tests. Coverage includes confirmed
receipts, delayed image delivery, Reduce motion, overlapping pickup transitions
and the count-only fallback. The native locator still identifies the game area
with all three tracking overlays painted at the tested sizes and scales. A
separate 460×840 check verified that the three Training toggles fit without
scrollbars.

The full isolated Linux suite ran 1,647 tests with three skips and no failures.

The 2.48-second source animation shows a repeat pickup followed by a different
item. It combines simulated receipts and cached item art with a saved game
frame. Frame comparisons found changes only within the pickup strip. The clip
is at `evidence/item-pickup-preview-2026-12-04/pickup-overlay-animation.webp`.

## Training pickup thumbnails — 2026-12-04

The isolated source preview shows four replay items with cached art in the
455×330 pickup dialog. It uses 24 item units from the replay without live
capture. The 27 focused checks passed and covered late-arriving art, exact
category matching, ambiguous-name handling, live and saved pickup views, and
unchanged CSV content. The source tab is named Training.

The full isolated Linux suite ran 1,644 tests with three skips and no failures.

The static pickup overlay mockup places a 26-pixel strip above the existing
cards in a saved Classic World frame. It uses cached Blue Potion art. A pixel
comparison confirmed that differences were confined to the strip and that the
existing cards and visible HUD were preserved. The mockup is at
`evidence/item-pickup-preview-2026-12-04/pickup-overlay-mockup.png`.

## Update quit confirmation and plain-language usage setting — 2026-12-04

The main window and tray show a single quit confirmation during download and
preparation. The default button and Escape keep the update running. The cancel
button stops an uncommitted helper and closes Lupin. Test fixtures also verify
dialog-only closure, ordinary session exit, automatic handoff with the prompt
open, and cancellation while the helper is being released. Native package
transactions are outside these checks.

The short Privacy description fits the compact Settings layout. The reporting
default, saved opt-out and two-field payload tests passed. The broader isolated
UI and updater run passed 223 tests, including the Windows script with fixture
actions. After the helper cleanup change, 72 focused checks passed, including
the local app control protocol. These changes are in the unreleased source.

## Usage reporting disclosure and updater close review — 2026-12-04

The Privacy card names both fields in the weekly usage report. Isolated tests
verified the checked default, a saved opt-out, the exact two-field payload and
the compact Settings layouts. The usage, Settings and updater comparison ran
67 tests successfully, including the Windows helper script with mock executable
actions.

A separate Qt replay started updates from Settings with a fixture download and
installer. Closing either dialog kept downloading. Quitting the main window
cancelled the download or stopped the uncommitted helper during preparation.
After commit, Lupin closed and left the helper running. Linux updater service,
UI and helper code matched the installed 1.0.9 copies. The replay ran no native
package transaction and did not test a forced OS shutdown.

## White flash when switching search results — 2026-12-03

The installed 1.0.9 package still takes the card transition colour from its
hidden Qt widget. An isolated KDE Wayland replay used packaged Qt 6.12.0,
clicked 16 search results at two window widths, and sampled 176 frames per
build. All 16 installed transitions used `#efefef` and the viewport showed
up to 28 pixels of that colour. All 16 working-source transitions used
`#171c25`, with zero `#efefef` pixels in the samples. The search replay did
not show the large rectangle from the inventory/shop replay below. The
animations stayed enabled. Evidence is in `evidence/prices-search-flicker-2026-12-03/`.

## Prices redraw and hover reentry fix — 2026-12-01

The packaged Qt 6.12.0 runtime rendered 80 transition frames for the installed
1.0.9 UI and 80 for the updated source in isolated KDE Wayland. The installed
UI reached 482 exact light-background pixels and seven rows with at least
200 near-white pixels. The updated source measured zero for both, with the
180 ms animation enabled in the inventory-only and player-shop cases.

A generated inventory replay through the real reader confirmed that moving
within the cell skips redundant OCR. Leaving the slot by one pixel and
returning to the same frame submits a fresh read, restores the overlay and
reuses the same Prices card. The retention fixture confirms that a restored
listing on the same page keeps the original two-second inventory deadline.
The rendered Prices replay also kept the card and its height steady with
no animation restart or history retirement. A genuinely different item
in that slot still replaces the stale card. All 90 focused motion, capture,
inventory and history tests passed.

The complete Linux suite ran 1,633 tests across three isolated batches.
Three platform checks skipped and there were zero failures. The first
single-process run received a termination signal before it reported results.
Private logs are under `evidence/prices-flicker-fix-2026-12-01/`.

## Prices page redraw diagnosis — 2026-12-01

The installed 1.0.9 UI and Qt 6.12.0 reproduced large light rectangles in a
private KDE Wayland replay. The outer transition surface obtained the Prices
background `#171c25`, while `CardMorph` obtained the new widget's initial Window
colour `#efefef`. Its snapshots fill former card bounds with that light colour.
In a controlled comparison of 90 card-viewport frames per run, the installed
behavior produced 482 exact light-background pixels at peak and seven rows
with at least 200 near-white pixels. Using the already styled parent's colour
in memory reduced both measurements to zero with the animation enabled.
The earlier X11 replay showed the structural changes while its sampled paint
remained dark.

Moving one pixel within the same inventory cell kept the card steady. Moving
one pixel outside and back cleared the displayed hover while the reader kept
its prior association. With unchanged pixels, the scheduler submitted zero
new reads. Invalidating that association in the fixture allowed one fresh
request. With the original scheduler behavior, reaching the two-second GUI
deadline retired the card into Recent items.

A separate same-page shop fixture briefly omitted one listing while the
inventory title was missing. When that shop row returned, `ActiveCards`
treated it as new even though its retained row had stayed visible. This ended
the hover grace early and started another transition when the same item was
recognized again.

## Wide inventory descriptions and new-item flashes — 2026-11-30

The installed 1.0.9 reader missed an 824-logical-pixel description and failed
to locate a selected tab at the 90% and 92% white phases of a generated
fixture. Its Python source proof also rejected an exposed native orange rim
between faint phases. The updated pipeline verifies the same tab, source cell,
frame and complete title through these changes. A cold reader rejects an
equipped comparison when the primary pane is wide and the source tab is
fully obscured.

Generated checks exercise 75%, 100%, 125%, 150% and 200% scaling, including
a wide scroll with a player shop open. The native-to-canvas test verifies that
the actual price annotation appears without covering the native source or
description. The saved new-item recordings pass all 24 cold reads and 576
cross-frame checks. The separate 26-case inventory replay uses native IPC,
manual and automatic capture routing and the real canvas with controlled
market data. It paints all expected results without a wrong-item label.
The saved Overall Armor DEX Scroll fixture shows the same exact item in both
capture modes. In a paired replay of the new-item recording, each reader
reused 46 of 48 title results. Median native tooltip work was 3.59 ms on
1.0.9 and 2.14 ms on the local reader. These shared-host measurements cover
only the native tooltip stage.

The full Linux suite ran 1,630 tests with three skips and zero failures in
the project virtual environment and isolated Xvfb. All 83 Rust tests passed.
The Windows reader cross-compiled with the pinned toolchain and passed the
wide flashing-scroll and obscured comparison-pair PNG fixtures under Wine.
Private receipts are under `evidence/inventory-reliability-2026-11-30/`.
Fresh game capture on Linux and native Windows remains unverified.

## Tracking reliability and item pickups — 2026-11-30

Regression fixtures cover a level-up from 0.00% without a known raw EXP total,
slow EXP recovery through repeated or unreadable samples, and late-readable
pickup rows. A changed OCR value on the same glyph mask cannot create a new
pickup. Identical item receipts count separately when their scrolling proves
separate arrivals. A quantity needs two agreeing literal observations.

The 31.799-second saved training replay delivered all 197 submitted jobs and
matched 13 annotated meso receipts totaling 419. It recorded one ambiguous fade.
Manual review on December 2 of all 180 source crops found 17 new item receipts
totaling 33 units across seven names. The archived replay credited 28 units
across five names, short one Green Mushroom Cap, three Horny Mushroom Caps and
one Blue Potion. The existing Squishy Liquid receipt in the first crop was
excluded. The OCR output did not parse a Blue Potion receipt and produced
inconsistent leading characters on Horny Mushroom Cap receipts.

The December 2 repeat used the local November 30 reader build, the current
source tracking panel and the original capture cadence. It returned all 191
submitted jobs and the same totals of 419 mesos and 28 units. It reported zero
coverage gaps, so the gap count did not expose these misses. The three Horny
Mushroom receipts first appear in crops 047, 064 and 113. Blue Potion first
appears in crop 063. Green Mushroom first appears in crops 005, 021, 063, 115
and 171.

A read-only copy of the local catalog expanded Green Mushroom Cap and Arrows for
Crossbows. An isolated 460-pixel UI check verified the display, saved item list
and CSV export. The replay supplies fixture context and character proofs and
does not include live EXP samples. Fresh gameplay and native Windows
capture remain unverified.

The complete Python suite ran 1,626 tests in isolated Xvfb with three
platform-specific skips. All 83 Rust tests passed. The workbook fixture now
uses the same local calendar date as the workbook importer, including across
the UTC date boundary. The local developer reader was rebuilt for these checks.

The December 2 capability review passed 105 focused tests covering the reader,
pickup ledger, training panel, history and CSV. The installed 1.0.9 package
contains the EXP and meso tracker. The item breakdown is implemented in the
working source.

## Item receipt recovery and weekly usage count — 2026-12-02

The native OCR read the multiplier on Horny Mushroom Caps as `?` and the Blue
Potion quantity digit as `l`. The parser now distinguishes the marker from
the numeric field. A bounded alternate raster read recovered the Blue Potion
digit. Row geometry now keys pending receipts to the right-aligned text so
moving scenery cannot lose their identity as the log scrolls.

Two replays of the annotated 31.799-second clip at the original cadence both
returned all 197 submitted jobs. Both counted **33 of 33 item units across seven
names** and **419 of 419 mesos**. Five Green Mushroom Caps, three Horny Mushroom
Caps and the Blue Potion were accounted for. The first frame's old receipt
remained excluded. The replays used the real native worker and source tracking
panel with fixture game and character proofs. Fresh gameplay and native Windows
capture remain unverified. The local totals are recorded in
`evidence/tracking-pickups-2026-11-30/item-receipt-recovery-2026-12-02.json`.

Wrangler local Worker and D1 verified the two-field payload, retry
deduplication, rejection of unexpected fields and public queries, and scheduled
cleanup retaining aggregate totals. The production Worker and daily cleanup
schedule were deployed separately. The production HTTPS route rejected malformed
input and the private totals query returned no rows. Valid test check-ins went to
the preview database.

All 85 Rust tests passed. The first full Linux Python run executed 1,637 tests
with three platform skips and found one compact Settings sizing failure. After
the layout adjustment, all 290 focused Settings, UI, tracking and pickup tests
passed. The new checkbox fits at both compact widths. These desktop changes are
unreleased and the installed package is 1.0.9.

The isolated 485-pixel desktop preview shows 33 item units in the tracking tab
and seven breakdown rows that sum to 33. The screenshots under
`evidence/item-pickup-preview-2026-12-02/` use the saved replay's pickup results
and demonstration EXP readings.

## Drop and acquisition coverage, revision 3 — 2026-11-30

The English GMS Hub workbook matched 1,306 monster/item pairs by game ID,
name, monster level and HP. With the private workbook import and revision 3,
the same catalog now has 1,395 distinct reported pairs across 79 of 85 released
monster entries. Two monsters have only one or two reports. Of the six entries
with no defeat-drop report, four are invulnerable, Moon Bunny has a scripted
quest objective, and the separate level-30 Zombie Mushroom still has no
verified defeat-drop entry.

At least one source is available for 1,560 of 1,692 indexed non-Cash items and
473 of 476 Cash items. The pack itself contains 156 monster/item links, 107
box rewards and 707 other acquisition links. The 132 non-Cash and three Cash
source gaps are reproducible with `scripts/audit_drop_coverage.py --missing`.
Counts measure reports and known acquisition sources. Unreported server-side
drop relationships and probabilities remain unknown.

All 328 focused tests passed in isolated Xvfb. A separate 460-pixel offline UI
check matched Battle Shield and Curse Eye on both cards, showed the quest start
sources for Sera's Mirror and Glowspore Lamp, and showed Sam for Brown Archer
Top and the Founder's crate for White Jeans. It also verified that the item
browser excluded the unreleased Teddy's Yellow Ribbon. These measurements use
the private workbook import. Installers contain the revision 3 pack and the
importer. The separate workbook and imported observations remain per-user data.

## Drop and acquisition pack, revision 2 — 2026-11-30

The pack contains 142 monster/item links, 45 box rewards and 386 other
acquisition links. Applied to a read-only snapshot of the local catalog and
saved observations, it adds 43 drop pairs for a combined 509 across 79 of 85
released monster entries. Twenty-nine monsters have only one or two reported
items. Four of the six entries with no defeat-drop reports are invulnerable.
Moon Bunny has a verified party-quest objective item. The separate level-30
Zombie Mushroom has no verified defeat-drop link in the snapshot.

At least one acquisition source is present for 1,128 of 1,694 indexed non-Cash
items and 326 of 464 indexed Cash items. This leaves 566 non-Cash and 138 Cash
items without a documented source. `scripts/audit_drop_coverage.py --missing`
lists the exact gaps. These are coverage measurements of the local snapshot,
including saved observations and local notes.

All 325 focused tests passed in isolated Xvfb. The 33 Database UI tests passed
again after the final Sources control change. An offline 460-pixel Database
panel showed Harry for Brown Lolico Armor, the Tania crate for Tania Cloak,
Tory's exchange for Moon Bunny Hat, and the official Companion's Magic Box
notice for Black Sack: Mano. Revision 2 is local. The GitHub feed and installer
have yet to be published.

## Git-backed drop pack — 2026-11-30

Revision 1 contains 135 monster/item relationships and 43 dated reward-box
relationships. Applied to a read-only copy of the local catalog and personal
notes, it raised distinct item-drop pairs from 466 to 502 and added two
historically available monsters with exact release evidence. There are reports
for 78 of 85 released monster entries. Four of the remaining entries are
invulnerable, and three lack verified defeat-drop reports. Thirty monsters have
only one or two reported items. Including shops, quests, crafting and reward
boxes, 1,072 of 1,694 released non-Cash items have at least one saved source.

An isolated 460-pixel GUI run checked King Slime's drops, the reverse source on
Squishy Shoes, and Lakelis Statue's dated box provenance. It loaded the bundled
copy after a failed check, then accepted a simulated newer revision and kept
the same open Sources card. The real GitHub path returned HTTP 404 pending
publication. All 322 focused reference, item-card and market/UI checks passed
in isolated Xvfb. No packaging or installed Windows tests were run.

## Offline drop coverage — 2026-11-30

The MapleCharts and Classic Maple public exports each yielded 99 identity-matched
positive item drops. Every matched pair was already saved locally. Reviewed
Classic World reports from MaplelandHub's Forgotten Hollow and throwing-star
pages added 49 exact monster/item pairs across 18 released monsters, increasing
the tested snapshot from 417 to 466 pairs. Myewood went from zero to five item
drops and Rafflesia from one to six.

Each added pair was resolved from both directions using `ReferenceStore` on a
copy of the user's database. An isolated 460-pixel GUI check showed five Myewood
drop rows and the reverse Cromi source. The 15,079-byte supplement was placed
in per-user app data and is read on source startup. All 257 focused reference,
item-card and UI checks passed in isolated Xvfb.

## Item sources and saved monster drops — 2026-11-29

A read-only snapshot of the local database contained 417 distinct monster/item pairs
across 71 of 83 released monsters. Of the released monsters, 12 had zero saved
item drops and 41 had one or two. Direct NiaMeowDB requests returned HTTP 403.
The Wiki API timed out on both a site-info request and a small drop query.

The same snapshot produced 327 direct crafting rows and 60 eligible Arcforge
catalyst routes. At 460 px, Work Gloves and Sabretooth displayed their ranks,
fees and ingredients. Cursed Doll showed Zombie Lupin and Monkey Swamp III.
The isolated 254-check regression run included recipe eligibility, shared
item-card behavior and replacement of item-side and monster-side reports. The
56 focused checks passed again after the final label changes.

## Item price history — 2026-11-28

The rebuilt Linux helper read exact live Classic World detail for Work Gloves
and Subi Throwing Stars. Work Gloves had reports on all 30 retained UTC days.
Subi had reports on 22 days, with nine sparse days reproducing the daily median
from individual prices. Sampled multi-quantity Subi reports matched the
source's per-set medians using the reported price directly. IPC contained daily
prices and counts within the 30-day bound.

An isolated 460 × 840 Lupin render exercised both Prices and Database with a
controlled response. The chart fit both 180-pixel panels without an inner
scrollbar. Switching pages and changing the date range used one shared lookup.
All 220 focused Python checks passed, including the native WebKitGTK fixture,
history migration, partial refresh retention, unit checks and tab visibility.
The Windows helper cross-compiled with the pinned toolchain. Live source and GUI
verification used Linux.

## Inventory flashes and wide scroll titles — local verification

Against the installed 1.0.8 reader, a 600-pixel scroll description with a wide
gap returned the name prefix through “Scroll” and cached it without its visible
tier. The updated reader returns the complete Intermediate title on its first
reply and reuses the complete read on the next frame. A separate scheduling
test verifies that a newly hovered, source-verified title gets its own retry
inside the previous title's half-second cooldown. Repeated reads of the same
title leave its retry queued once.

Generated frames cover simultaneous bright tab flashes and a blinking rim at
75%, 100%, 125%, 150% and 200%, with an exposed frame and readable title at
each scale. Compact captures still need both native side rails. Both directions
between partially lit rim frames pass with the exposed icon pixels intact.
Changed item pixels, unrelated border colours and lost frame evidence reject.

All 24 archived new-item frames bind cold and pass all 576 cross-frame
comparisons. Twenty-six saved inventory cases pass through the actual reader
and offscreen annotation canvas with zero wrong-item labels. A saved Overall
Armor DEX Scroll: Greater case shows the correct price reference in manual and
automatic capture modes with controlled market data. All 337 focused Python
tests and 82 native tests passed. Private receipts are under
`evidence/inventory-overlay-followup-2026-11-22/`. Fresh in-game testing remains
pending.

## Inventory animation and shop entry — unreleased

The cold native reader bound the correct item in all 24 archived new-item
captures. Across all 576 submitted/current frame comparisons, each active
source proof stayed valid. Generated cases cover a bright selected tab, a
flashing inactive tab and a blinking gold rim, including concurrent animation
with a shop open. Synthetic capture tests cover 100%, 125%, 150% and 200% at
the reader and source-proof stages. The 75% pixel checks and form checks are
separate. A 75% downscaled native fixture with an edge-aligned source also
fails to establish the inventory source on the installed reader.

The recorded 93-frame shop sequence retained all 61 previous form detections.
Five real form crops were then partially covered with simulated price labels.
The previous detector missed all five cold openings. The updated detector
recovered all five at the measured position. Generated negative checks reject
absent caption, field, rail or magenta evidence. All 359 focused application
tests and 81 native-reader tests passed. The tests use saved and generated
pixels on a private desktop. Fresh in-game verification is pending.
Private receipts are under `evidence/inventory-animation-2026-11-20/`.

## Interactive minimap portals — unreleased

All **134 Database and reference tests passed** on a private desktop. The
portal checks cover hovering, overlapping entrances, offscreen panning,
hidden and same-map destinations, loss of verification, and Back restoration.
The existing cached proofs for The Forest North of Ellinia and The Tree That
Grew I were also checked at 460 logical pixels and at 1× and 2× scaling. The
Forest's 21-entry Find portal menu selected the exact entrance, returned focus
to the map, opened the released destination with Enter, and restored the
selection and pan on Back. Evidence is under
`evidence/interactive-minimaps-2026-11-19/`. These checks exercised Lupin's
Database view on Linux with local map data.

## Missed pickup bursts — unreleased

A read-only sample from the existing authorized share contains 180 pickup-log
crops over 31.799 seconds. Thirteen manually checked new pickups total **419**;
the two messages already visible in the first frame are excluded. The private
`amount-oracle.png` contact sheet preserves the individual visible amounts.
No game inputs, game-process inspection or additional sharing request was used.

The original native implementation spends repeated OCR on scenery-contaminated
item receipts and clears successful masks together with failed masks at cache
capacity. In a serial profile of all 180 images, seven jobs exceeded the unchanged
1.5-second worker deadline; the maximum was **2,225 ms**. The old live-style path
also skips intermediate captures while the worker is busy. One original-cadence
worker/admission/panel replay counted **302/419**, omitting a four-pickup burst.
That first diagnostic driver reported a deleted-QProcess error after recording
the completed result; its shutdown check was corrected before the final replays.

The repaired implementation bounds new OCR to four calls and a soft 50 ms budget
between calls, searches exact cached masks across all rows, favors successful
cache entries and prioritizes candidate currency prefixes. Prefixes only affect
work ordering; complete strict literal OCR still supplies amounts. Six immutable
pickup crops retain short-lived observations while the single worker is busy.
Their same-frame name proofs, generation and epoch stay bound to their pixels.
Queued crops already one second old are dropped; the 1.5-second worker, result
freshness and ledger continuity limits remain unchanged. Pause/hold, cover,
source reset and Stop clear queued work.

A separate ledger error consumed unknown arrivals as non-currency anchors before
their amounts became readable. Unknowns now remain pending; the first readable
amount cannot credit them until another fresh matching literal observation at
least 80 ms later. Seeded messages cannot become income retroactively. Two new
deferred-arrival tests fail on the old model and pass on the repaired model.
The old test helper's `unknown:` key was corrected to the real `visual:` wire
format, so unknown-row tests now exercise admission rather than malformed input.

All **180 focused Python checks pass in 15.328 s**, including native OCR,
capture scheduling/admission, the cropped queue, identity and pause holds,
arrival matching, rates/overlays and process/file lifetime. All **81 Rust checks
pass in 5.25 s**. The anonymized `pickup-fast-burst.json` fixture permanently
checks all four fast pickups through the bounded queue and production panel
admission; it contains no screenshots, player text or original visual hashes.
Cold OCR tests permit deferred rows to finish on subsequent frames while still
requiring exact amounts, independent row positions and stable cached results.

Two final original-cadence saved-frame runs through the real worker, capture
admission and tracking panel both count **419/419**. These harnesses supply game
readiness and character proofs as fixtures: they prove the recorded pickup path,
not physical Windows capture or a fresh live training acceptance. The serial
native profile on the same 180 images changes median/p95/maximum from
**13.2/1,459/2,225 ms** to **8.0/342/422 ms**, with no service-deadline overruns.
Total measured native service time falls from 48.53 s to 15.39 s. These are dated
host-load-dependent observations, not CPU percentages or universal timing bounds.
The soft budget cannot preempt an individual inference.

Evidence is private under `evidence/meso-missing-2026-11-17/`. Only the local
reader has been rebuilt; no installers, installed package or release upload
were changed. Fresh live training confirmation remains pending. Existing saved
totals are not increased using estimated wallet differences.

## Tracking reacquisition and stable item summaries — unreleased

An established session could remain automatically held after its game bounds
returned: context reconfirmation required parseable EXP digits even when current
name pixels independently matched the captured character. Two fresh matching
visual name proofs from EXP/context observations now release that identity hold.
EXP still requires independently accepted numbers and a new readable baseline;
hidden gains/time are not inferred. Session identity, gains and the five-minute
pace remain intact. Different, missing, stale and duplicate-timestamp proofs
cannot release the hold. A different current visual key also prevents manual
Resume when its EXP digits are unreadable. Status text distinguishes unverified
game visibility from explicitly paused screen reading.

The reported incident used Resume on the tracking page, which means the manual
pause flag was set. Its original button/shortcut activation was not captured.
A completed warmup replay remains running; there is no warmup action that pauses,
stops or saves the session. The automatic-recovery fix is not proof of that past
manual-pause trigger. The private preview records at most 96 state transitions
and its own button/shortcut-control activations, without keys, names, messages,
EXP values or pickup amounts, to identify a recurrence without another recording.
This preview-only, event-driven trace is outside shipped application code.

Detail-tab resize repeatedly repainted unchanged summary widgets, and spare
vertical space could recenter their contents before layout settled. Detailed
summaries now stay top-aligned. `card_summary_motion.py` retains two small live
presentation images during the existing 220 ms slide/height motion, using the
existing surface observers. Quote/digit, thumbnail and watch changes remain live;
the layer never handles input. Completion, interruption, hide and Reduce motion
release its images and observers, with no additional animation or idle timer.
A four-switch sample drops summary/name/price paints from **81 to 8**, while the
outer card and tab body retain their native resizing and motion. This is an
isolated paint count, not a hardware frame-rate claim.

All **330 affected tests pass in 77.185 s**, including the tracking model, panel,
capture admission, pickup delivery, context/identity recovery, overlays and item
card/view/motion lifecycles. The five new summary tests also pass at **2× in
3.104 s**: intermediate pixels stay stable within one-channel icon compositing
rounding; quotes update through the active layer; mouse transparency, reduced
paint counts and observer cleanup are checked. The fixtures use an explicit
520×840 window so the high-DPI offscreen screen default cannot clip the reference
crop. An older view test selected the first MotionLabel, which became a hidden
field after the preceding summary-line removal; it also fails against `9caaffc`.
It now targets visible incoming text, retaining all its pixel/clock assertions.

QA uses private Xvfb/D-Bus/HOME/XDG state and generated GUI/service fixtures.
The original user pause was not reproduced live. No game input, hooks, game-process
inspection, installer build or publication is part of this change.

Private evidence: `evidence/tracking-tabs-2026-11-16/`.

## Refreshed shop-location rows and simpler Prices — unreleased

New Where seen sightings use the existing 220 ms fade/eight-pixel settling
motion on refresh as well as first load. Unchanged offers remain opaque and
move smoothly to their new positions, while changed retained data keeps its
130 ms fade. Matching is bounded to the validated reply's presentation records;
it never supplies source authority or market-reference prices. Interrupted
refreshes preserve the current row positions/opacities. Identical replies and
age ticks do not restart the reveal. No row widgets, snapshots, independent row
timers or extra network requests are added. The final content height stays fixed
during each transition; hidden/reduced-motion views finish and clear motion.

The Prices item/reference-ready count line and its reserved height are removed,
including its redundant per-render quote-count loop. Reading controls, source
errors, per-item prices and the Database's result counts remain available.

All **170 affected UI, listing, service and motion tests pass in 56.822 s** in
private offscreen/Xvfb/D-Bus/HOME/XDG state. The **11 painted-list checks also
pass at 2× DPI in 0.164 s** with xcb/software rendering. New coverage compares
unchanged row pixels at intermediate frames, verifies animated insertion and
interruption, tests a real expiry/refresh through the controlled listing service,
and retains 100-row visible-only painting, age animation, hidden/minimized demand,
Reduce motion, price validity and history-collapse checks. These are isolated
generated GUI/service fixtures, without game input, OS sharing or live requests.

Private evidence: `evidence/listing-refresh-2026-11-16/`.

## Inventory comparison and wide-title recovery — unreleased

Generated native-frame replays reproduce two acquisition failures: complete
comparison descriptions with unequal widths or fitted bottom alignment were
rejected, and a wide title whose first OCR fragment ended at a large word gap
kept returning that same fragment on retry. Ten positive layout subcases and
the complete-title retry/cache case fail against the previous reader.

Two independently capped frames can now differ in width and align at either
their tops or bottoms. Partial-frame recovery keeps its stricter layout limits.
The source/header/cell, both current native frames and the primary's title still
authorize the inventory item. Small independently clamped panel movements reuse
those same proofs, without selecting the equipped comparison. A requested retry
uses two agreeing reads of the complete measured primary header and replaces
the fragment in its bounded recognition cache. Generic/shop ownership rules and
exact catalog admission are unchanged.

All **79 Rust tests** pass, and **23 generated native-reader tests** pass in
**101.029 s**, including different-width/bottom-fit pairs with and without a
shop, rejected arbitrary offsets/partial frames, complete long-title recovery,
and wide use-tab scrolls at 1×, 1.25× and 2× scale. The generated-frame tests use
the actual rebuilt musl reader. The final affected Python UI/overlay suite passes
**239 tests in 123.814 s**, including bounded per-pane checks, unchanged-source
cache invalidation and four native-to-GUI-to-canvas placement cases. An initial
combined runner hit its 180-second QA limit; the completed rerun uses a larger
test-runner allowance, without changing any application scan/startup deadline.

All **26 saved manual/automatic inventory cases** still produce the expected
result through real request scheduling, native IPC, current-frame admission and
GUI annotations: 20 positive cases, six expected rejections and no wrong item IDs.
The saved-capture run uses fake market/media/annotation sinks; the separate four
generated placement cases use the real offscreen annotation canvas. Concurrent
QA load affected wall-clock first-result times, so these are recognition and
admission results rather than a live response-time guarantee.

A controlled 30-frame CPU sample compares source `1a14d55` with this change:

| Current proof | Previous median CPU | Current median CPU | Accepted before → after |
| --- | --- | --- | --- |
| Stationary panels | 4.363 ms | 4.320 ms | 30 → 30 |
| Shared panel movement | 6.790 ms | 6.934 ms | 30 → 30 |
| Independently clamped comparison | 10.840 ms | 8.622 ms | 0 → 30 |

The installed baseline reader's SHA-256 matches the 1.0.6 build record. Alternating
20-request native samples retain 18 cache hits in both versions; their warm title
medians are 10.264–11.297 ms before and 11.314–12.469 ms afterward, with variable
wall-clock outliers. Full-header recognition is limited to explicit retries or
unreadable bound titles; there is no new idle timer, model or price request.

QA uses private Xvfb/D-Bus/HOME/XDG environments with software rendering and
generated/saved pixels only. No game input, hooks, game-process inspection or new
sharing session is used. Native Windows capture and the user's currently hovered
items are not independently confirmed by these fixtures. No installer or public
release is produced for this change.

Private evidence: `evidence/paired-inventory-2026-11-15/`.

## Incremental shop-card transitions — unreleased

Adding a listing replayed the entire active-card canvas's 180 ms fade/vertical
offset, including rows which had not changed. A rendered append reproduction
changed over 11,000 pixels of the existing card and visibly doubled its text.
Incremental row snapshots now keep matched content at one position, interpolate
only changed positions and fade new/removed rows independently. Interrupted
insertion and quote delivery preserve the current frame and animation clock.
The original canvas timing, detail morphs and Reduce motion remain intact.

The **198 affected UI checks pass in 83.451 s**, covering the six new insertion,
removal, interruption, quote-update and reduced-motion cases alongside shop,
inventory, history, detail-navigation, resize and widget-retirement checks.
The six new checks also pass with real xcb/software rendering at **2× DPI** in
**5.670 s**. Pixel comparisons permit only one-channel alpha rounding, rejecting
the original displaced/doubled text. The initial xcb run of older context
fixtures used a 1920×1080 display against their fixed 800×800 captures; rerunning
those contracts with their normal offscreen screen geometry passes, without
changing recognition or overlay admission.

A private 12-transition event-loop sample records **118 painted frames**, mean
**0.523 ms** and maximum **1.069 ms** paint CPU. Each transition shares exactly
two underlying snapshot buffers across all its rows; no per-row bitmap or timer
is added. After motion, no listing-frame paint occurs during a 600 ms idle sample
and no transition frame remains retained. Preparation is separate, reaching
**53.319 ms** in this fixture; this is not a promise of physical frame rate,
OCR latency or native Windows performance. The changes are GUI-only.

Private evidence: `evidence/shop-insertion-flash-2026-11-15/`.

## Lupin 1.0.6 release

Multi-attempt recovery fixtures now observe the complete bounded retry sequence
instead of sharing a single three/four-second launch window across three Windows
processes. Controlled exit/version fixtures have a separate cold-Python startup
allowance so an unrelated OS delay cannot become another injected failure.
Assertions on retry counts, version rejection, replayed state and pause
cancellation remain unchanged. Production and real-canvas startup limits are
unchanged; fixture observation windows are not performance claims.

Windows package qualification also found temporary frame cleanup racing native
process exit. Directories now remain owned until all reader/screenshot/pickup
writers stop, including previously retired pickup workers. The existing shared
reaper handles this without blocking Qt or adding an idle polling loop; transient
filesystem locks receive a final-drain/exit retry. Three new checks verify all
writers, GUI responsiveness, retained pickup writers and lock retry behavior.

The affected **121 focused checks pass on Linux in 11.417 s** and **Windows/Wine
in 19.873 s**, with one explicit Windows skip for unavailable production
WebView2. Failure-injection tests isolate their one injected reply from valid
automatic OCR retries; helper fixtures drain their own processes before removing
their working directories. Model and writer integration tests use separate,
bounded startup/processing/recovery budgets. Production startup and scan limits
are unchanged. Final rebuilt-package results are in the linked release report.

Both release readers compile with Rust **1.98.1**, using the musl Linux target
and pinned LLVM-MinGW Windows toolchain. All **78 native tests pass**. Both
platform market helpers rebuild, including the exact-item shop-sighting path.
All **28 pinned runtime inputs**, both model bundles and the three **1.0.5**
upgrade bases verify against their recorded hashes.

The release-tool suite passes **39 tests in 1.317 s**. A full source run exposed
two tests assuming a frame within 45 ms on the loaded, low-priority QA desktop.
The scrolling test now samples a known intermediate animation time and waits
for real completion; the update-reminder test waits for actual frame signals.
All **six scrolling tests (1.785 s)** and **seven reminder tests (1.999 s)** pass.
Their **125 ms** scroll and **1,600 ms** repeating reminder durations are asserted;
no application effect or timing changed for these corrections.

The final full-suite, packaged-runtime, install/upgrade/removal and signed-update
results are recorded in the release's [verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.6/VERIFICATION-1.0.6.md)
and build information. These distinguish isolated Linux/Wine tests from native
Windows capture/WebView2 and physical-display acceptance. App preferences and
private captures are excluded from packages; no host installation is part of
this release preparation.

## Shop-location result reveal — 2026-11-14

First-loaded Where seen results use a 220 ms fade and eight-pixel upward
settling motion in the existing virtual painted viewport. Final content height
is retained throughout. Hidden first loads wait for visibility, cached return
does not replay the effect, and hiding/Reduce motion stops it. Unchanged data
and age updates retain the current reveal clock; nonempty data refreshes retain
their existing 130 ms fade. Pointer hit testing follows the painted offset.

All **53 focused tests pass in 22.533 s** in private Xvfb/D-Bus/HOME/XDG state
at reduced priority. Coverage includes actual initial/mid/final painted pixels,
fixed height, 100-row visible-only painting/no row widgets, deferred first show,
cached reopen, Reduce motion, pointer geometry, one request per lookup, no
restart on unchanged refresh, item reuse and Prices navigation. No new capture,
network policy or installed-package change is introduced.
The five focused painted-list checks also pass at **2× in 0.130 s**. Preview
revision `41f41eb` is open; fresh shared frames, Classic World identification and
annotation-helper readiness are confirmed after sharing reconnects.

## Repeated card rendering and crowded hover checks — 2026-11-14

The next unprofiled live sample still caught intermittent 24–63 ms card-render
CPU and 63–105 ms frame-validation CPU after the earlier fixes below. The
additional repair reuses bounded card shells/fact cells and batches identical
cyan-marker rim checks, without weakening pixel, mask, source or identity rules.
Retired cards release demand/asking data and cannot supply active observations.
An old button press cannot apply to a newly bound item.

The paired offline UI replay measures **59.461 → 26.616 ms median CPU**, with
identical final pixels for six sampled equipment, potion and scroll cards.
First construction remains expensive (62.640 → 83.316 ms in that run); these are
load-dependent measurements of repeated rendering, not a locked frame-rate
claim. The crowded hover replay measures **106.287 → 24.398 ms median CPU**,
with exact original/revised bounds or misses in all cases. Ordinary and masked
variants, sampling bounds and evidence are in [PERFORMANCE_PASS](docs/PERFORMANCE_PASS.md).

The initial focused group passes **85 tests in 15.343 s**, covering geometry predicate
parity, item changes, late listing signals, released leases, bounded widget
counts, no extra top-level windows, compact shop reuse, Prices navigation and
the preserved **180 ms** automatic-card morph. All tests/replays use private
Xvfb/D-Bus/HOME/XDG state, offline UI services and reduced scheduling priority.
Added cash/non-cash schema coverage brings it to **86 tests**, passing at
**1× in 27.239 s** and **2× in 28.535 s**.

The complete run executes **1,523 tests (529.298 s), three skipped**, with one
failure in Settings' fixed 300 ms animation wait. The unchanged Settings group
passes **10 tests in 5.407 s** in isolation. Its corrected harness asserts the
unchanged **260 ms** duration and waits for the actual finished signal with a
1.5 s bound; all **10 tests pass in 5.534 s**. No product timing changes. Only
tests change after the complete run; that full suite is not repeated.

The updated live preview runs product revision `afced46`, retaining sharing
helper PID 2912442/start 64698024. Fresh shared frames, game identification and
annotation-helper readiness are verified. The later scene has no active item
or shop, so this does not prove busy-shop physical smoothness. Numeric tracing
is stopped after observation and the preview remains open. No installer,
installed-package change or release is made.

## Remaining live-reading lag — 2026-11-14

The user's latest observation confirms definite stutter with reading enabled;
the earlier qualified acceptance below is historical. A fresh live profile
finds repeated scalar title-mask calculation on the GUI thread. Its vectorized
replacement preserves the original bytes/digest and all identity/visibility
rules. **Eight focused tests pass (0.059 s)**, including channel thresholds,
alpha, formats/stride, offset/maximal crops and existing exact-ID corrections.

Unprofiled alternating old/new measurements show median mask CPU falling
**0.456 → 0.069 ms** for 150 × 14 and **4.587 → 0.298 ms** for 720 × 32.
A small generated native-title callback falls only **7.486 → 7.088 ms**.
The live profile's high scalar timings include instrumentation overhead;
do not present them as normal UI stall duration. This is a demonstrated local
cost reduction; live frame delivery and the remaining work are still under
investigation. No animation is shortened or removed and no build is made.

The next measured hotspot is native frame/body validation and large legacy
description discovery. Batched channel/rail/colour calculations preserve the
scalar predicate, masks, unknown pixels and boundary stopping rules. Ordinary
legacy bounds now prepare on the same bounded background stage as NPC controls;
reuse requires the same request, exact source pixels, title rectangle and full
annotation masks. Prepared data never establishes identity or current authority.
Source-verified discovery, latest-frame/source/NPC/offer checks, cancellation,
partial/final ordering and original deadlines remain intact.

The final paired unprofiled replay shows median GUI callback CPU
**7.479 → 2.685 ms** for the normal case and **64.025 → 3.373 ms** for a 2×
legacy fallback after preparation. The latter still uses **26.461 ms** of
background preparation CPU. Each uses 32 samples and actual native results
from generated public-font pixels, with offline UI services. It is not a
physical frame-rate or Windows acceptance result.

The title-mask checkpoint's complete suite passes **1,501 tests (256.507 s),
three skipped**. The final focused capture, source-check and geometry suite
passes **126 tests (18.796 s)**, including source-pixel/request/mask rejection,
prepared misses, partial ordering, pause/close behavior, native scaled rails,
independent inventory pricing and existing NPC/viewport checks. Unverified
native panel metadata cannot skip background fallback preparation. Subsequent
combined-run results and the additional card/hover changes are recorded above.

## Source-check scheduling and Prices navigation — 2026-11-14

The previous preview still stuttered in the user's live test. Full-image NPC
acquisition now uses one bounded background job while preserving the exact
request/frame, phase ordering and deadline; original latest-pixel ownership and
inventory checks still precede publication. An exception rejects its reply.
Close is idempotent and does not wait for discovery or accept late callbacks.

Whole-list/detail navigation now slides for **130 ms**, avoiding blended text
from unrelated views. Destination price/number/image updates coalesce without
restarting motion. Rendered pixel and lifecycle tests cover the split view,
live incoming text and released observers/timers; same-view card morphing is
retained. The focused capture suite passes **80 tests (21.785 s)** and the
Prices view suite passes **16 tests (15.387 s)**.

The final full regression run passes **1,498 tests in 290.883 s, three skipped**.
A close-test harness assertion from an earlier run was corrected to wait on
its Future rather than a GUI callback deliberately suppressed by close. The
**six source-check tests also pass separately in 0.166 s**. Controls/slide
alignment passes **17 Prices view tests at 1× in 12.371 s and 2× in 15.873 s**.

A native/IPC stress replay with fragmented synthetic scenery reduces combined
GUI result-handler CPU from **50.4–52.5 to 10.7–11.2 ms per reply**, splitting
that work into two callbacks with a **12.7 ms CPU** maximum in this sample. Reading
and paused runs still exhibit frame gaps. These low-priority private Linux
measurements do not establish physical smoothness or Windows acceptance.

The updated live preview retained the existing sharing helper. The user reports
that it is "miles better" and no longer redraws when navigating item details;
a possible slight difference with reading enabled remains uncertain. This is
positive Linux acceptance, not a measured locked frame rate or Windows test.

See [PERFORMANCE_PASS](docs/PERFORMANCE_PASS.md) for evidence/limitations and
[SHOP_RECOGNITION](docs/SHOP_RECOGNITION.md) for the admission contract.

## Live-reading UI stalls — 2026-11-14

The actual running preview's numeric trace found shop-result processing blocking
the GUI for roughly 80–120 ms at a time. A native-reader/IPC replay reproduces
repeated palette classification of unchanged shop names. Classification now
reuses bounded template/mask results only after exact exposed-byte comparisons;
changed pixels still require the complete original checks.

In a private reading/paused/reading tab-slide replay, mean callback CPU drops
**45.4/47.2 → 8.7/8.2 ms** and maximum callback wall time drops
**109.1/101.4 → 20.0/20.3 ms**. This replay uses public shop pixels, fresh owned
QImages, the actual native reader and deliberately repeated replies at a bounded
450 ms retry interval, with offline service sinks. Some frame gaps persist in
reading and paused phases; it does not establish uniformly smooth physical
display delivery. Existing animations and their durations remain unchanged.

The redundant Return to item details / Return to search button is removed.
The full-height list opens details through item clicks/search activation;
same-item details retain their object, subtab and scroll position. Its 13
navigation tests pass; new exact-pixel/mask cache guards are included in the
current source checks. The combined shop/inventory/offer-source, add-item form,
NPC, card/navigation and animation suite passes **479 tests in 228.887 s** in
private Xvfb/D-Bus/HOME/XDG. Full test results below describe the earlier commit.

Evidence: `evidence/live-reading-2026-11-14/`. No build or publication performed.

## Full-height Prices navigation and stable departure — 2026-11-14

The complete regression run passes **1,483 tests, three skipped, 251.676 s**.
The **57 final motion/navigation guards also pass at 2× scale**. GUI/helper QA
uses private Xvfb, D-Bus and HOME/XDG, with software rendering and offline data.

- On-screen items and selected details now occupy the same full-height area.
  Navigation preserves the selected card object, subtab and independent
  scroll positions. Checks cover both 460/520-pixel widths, updates while the
  card is hidden, shop closure, page changes, a new selection starting at the
  top, query editing and rapid reversals. Hidden details release visible source,
  listing and reference-image demand.
- A rendered departure check exposed a real blank-image bug: the page was
  captured after disabling its stack's painting. Capturing before that operation
  preserves the actual open card. New tests compare the cached departure image
  with the visible page's exact pixels, then change/hide children and verify
  that the outgoing image stays fixed. The incoming page remains live; reversing
  direction adopts its latest state. Buffers/observers still release at the end.
- A private real-event-loop 60 fps recording with copied local reference/price
  data covers full-list/detail swaps, leaving an open card, returning, and
  leaving during its reveal. Rendered strips were inspected after the capture
  fix. In that sequence these transitions have moving-frame gaps below 18 ms
  and average paint CPU below 2 ms; no animation surfaces remain at idle.
  Effects retain their 130/260 ms timing. This is an isolated Linux render
  result with capture disabled, not evidence of live reading performance or a
  physical Windows/compositor guarantee. The user subsequently reported severe
  intermittent lag, especially with reading enabled; that regression remains
  under investigation.
- One thumbnail-cancellation test had a scheduling race: a previously initiated
  GET could reach its loopback server after abort. It now checks that no new
  client requests start after cancellation, retaining the concurrency/queue
  guards without relying on server-arrival timing.

Implementation and demand contracts are in [ITEM_CARDS](docs/ITEM_CARDS.md).
Private evidence is under `evidence/smooth-motion-2026-11-14/` (navigation
recordings, guards and pixel checks). No installers or releases were built.

## Rendered card resizing and frame pacing — 2026-11-14

The complete regression run passes **1,468 tests, three skipped, 202.542 s**.
Separate **41-test guards at 2×** and **42 final guards at 1.25× scale** cover
real intermediate card sizes,
rapid retargeting, live cached-page updates, keyboard tab navigation, exact
rendered card endpoints, released buffers and visible-only sighting-row work.
GUI/helper checks use private Xvfb, D-Bus and HOME/XDG with software rendering.

- Detail tabs ease card height over **220 ms** without per-frame text reflow or
  a late clipping jump. Automatic cards follow the same height clock. Switching
  items interpolates the styled frame with native-size foreground pixels and
  the full **130 ms** fade/lift; interrupted transitions retain the visible state.
  Cached thumbnails are hydrated before showing the card, avoiding a blank
  image during that reveal. Late image arrivals keep their own fade.
- Main slides remain **260 ms**, watched expansion **220 ms**, rolls **160 ms**
  and ordinary wheel easing **125 ms**. Temporary opaque composition eliminates
  redundant underlying painting while region invalidation keeps live values,
  controls, images and nested motion current. Real widget input/focus is retained.
- A 24-action real-event-loop xcb run uses copied local database/price data and
  offline capture/images/100-row sightings. Its 60 fps lossless recording and
  rendered frame strips were inspected. At **520 × 840 / 1×**, average main-slide
  paint CPU drops **3.87 → 0.65 ms**, and item replacement **3.80 → 0.82 ms**,
  compared with `d2e8dfa`. Sampled moving-frame gaps stay below **18.4 ms**.
- A **460 × 840 / 2×** sequence includes watched expansion, item growth/shrink,
  100-entry history insertion/scrolling and rolling figures. Its sampled moving
  frame gaps stay below **20 ms**, with paint callbacks below **10 ms**.
  Sighting rows use one virtual viewport and shared age-motion clocks, preserving
  text fades/number rolls without hundreds of row widgets.
- Idle samples leave **no slide/card surfaces**, using **4.56/5.34 ms** of
  UI-thread CPU over 1.5 seconds. Whole fixture peak RSS is approximately
  **207/222 MiB**. These are offline view measurements, not live OCR/translation
  memory or physical compositor/native Windows FPS guarantees. Cold card setup
  remains roughly **50–80 ms** in the sampled real-database actions, separately
  from the animation's frame delivery.

Evidence is private under `evidence/smooth-motion-2026-11-14/`; architecture and
measurement details are in [ITEM_CARDS](docs/ITEM_CARDS.md) and
[PERFORMANCE_PASS](docs/PERFORMANCE_PASS.md). No installers or releases were built.

## Preserved animations and lower frame work — 2026-11-14

The complete regression run passes **1,452 tests, three skipped, 226.484 s**.
The 26 final guards also pass after the final cache identity refinement for
text format/currency rendering. GUI/helper checks use private Xvfb, D-Bus and
HOME/XDG directories; the host preview is distinct from these isolated fixtures.

The Prices selection transition is restored to its full **130 ms** composited
fade/lift. Live page slides remain **260 ms**, watched-list expansion **220 ms**,
and number rolls **160 ms**. Effects are bypassed only for the existing hidden
surface/Reduce motion rules. The earlier short-fade-only opening below is
superseded by this implementation.

- Private interaction checks cover main/subtab slides, interrupted transitions,
  watched expansion/clipping, price refresh during a slide, cached sightings,
  rolling digits, text/font/width cache invalidation and unchanged-status style
  work. A targeted 256-test run passed before the final height-cache/transition
  refinements; **26 dedicated final guards** also pass after those refinements.
- A 27-action Xvfb/xcb comparison uses a read-only backup of the real local
  database, a copied price cache and offline capture/thumbnail services. Both
  versions retain the full selection transition. Across this one controlled
  sequence, summed **UI-thread action CPU** falls from **760.1 ms to 390.0 ms**;
  CPU across the actions plus their animation intervals falls from **2,549.5 ms
  to 2,237.0 ms**. Main-tab actions account for **247.6 ms to 52.2 ms** of that
  reduction. These are aggregate CPU times, not per-click latency or a display
  FPS guarantee. Wall-time gaps varied substantially with concurrent load.
- The principal changes are glyph-advance and wrapped-height reuse, affected
  section layout propagation with an explicit page boundary, limiting live
  slides to their travel range, count/date reuse until database updates, and
  building/rendering saved Where seen rows only while explicitly visible.
  Unchanged capture/translation status does not repolish styles repeatedly.
- Private evidence is under `evidence/animation-performance-2026-11-14/`.
  It includes both full-animation source baselines, timing/profile output and
  isolated guards. No installer/release artifact is part of this UI follow-up.

## Smooth scrolling and selected-card response — source preview

- The complete regression run passes **1,445 tests, three skipped, 294.700 s**
  in a private Xvfb/D-Bus/home environment.
- The focused run passes **182 tests** across UI context, reference navigation,
  search returns, card motion and wheel behavior. Six wheel tests exercise real
  own-widget events: intermediate movement and native final distance, repeated
  notches, natural direction/bounds, trackpad gestures, Reduce motion, external
  scrollbar control and stopping while hidden.
- The card-opening guard checks that selecting a shop card presents a visible
  live detail card without either whole-page snapshot. Its short reveal starts
  after the owner has made it visible; the asking amount remains intact. Search
  clearing/return animations and the exact-ID star action retain their guards.
- The earlier opening path took two viewport snapshots and ran a 130 ms
  whole-page transition. That transition is removed for opening a selection;
  the price summary is initialized with the selected quote/offer once. Timing
  probes varied with concurrent work, so they do not establish a fixed latency
  guarantee. Private evidence is under `evidence/scroll-click-2026-11-14/`.
- The source preview at `3ed670b` is visible with the same Linux capture helper
  and sharing connection retained in their previous paused state. Its own-window
  screenshot shows the compact item layout intact and its log is clean. No
  installer or release artifact was built for this UI follow-up; native physical
  Windows/trackpad feel still needs ordinary platform testing.

## Shared detailed item cards — source preview

[ITEM_CARDS.md](docs/ITEM_CARDS.md) records the common factory, offer context,
layout and demand lifecycle. Search/selections and automatically recognized
inventory/equipment/linked-item descriptions use the same detailed component.
Compact shop rows open it on click; the star remains an independent action.

- The complete regression run passes **1,437 tests, three skipped, 249.991 s**.
  Six final context/layout guards also pass after the conservative retained-offer
  admission and fallback-caption refinements. They cover search/automatic card
  parity, shop clicks, last-seen prices during GUI grace, retained tab motion,
  long-equipment overflow and stable geometry on quote updates.
- Isolated 460/520-pixel renders using copied local reference data show common
  equipment cards at **310 pixels**, the scroll card at **264 pixels**, and a
  consumable at **280 pixels**. These are card heights in the controlled render,
  not fixed limits for every entry. Overview is a plain, full-width widget;
  Sources/listings keep bounded list viewports. Long equipment scrolls the outer
  page without increasing its window height. Both Prices and Database reserve a
  constant scrollbar gutter.
- Explicit source-tab demand is tested: an automatically read Overview does
  not start external item-source requests. The existing listing-cache tests
  cover selected-tab demand, expiry, failures and hidden/minimized views. GUI
  layout changes do not alter native OCR/source/offer validation or the price
  snapshot contract. The Rust reader and vendor pin are unchanged in this pass.
- Initial checks found old assumptions about compact-card object reuse and
  eager source-list population, plus a genuine two-pixel quote-update shift.
  Tests now check the common detailed component and on-demand population;
  stable header/summary rows remove the shift. A slide test waits for the first
  card reveal to finish before simulating a user tab change.

Evidence is local/ignored under `evidence/item-cards-2026-11-14/`, including
`full-python-final.log`, `final-context-guards.log`, `layout-final.log`,
`overview-*.png`, `offer-*.png` and the preview bootstrap. Fixtures and Linux UI
renders do not establish live Windows behavior or a fresh game-reading result.
No package is built, installed or published for this source preview.

The normal Linux preview is open on the scroll's Overview. Its owned-window
capture shows the full-width facts and metadata in a 264-pixel card, with no
inner Overview scrollbar. The new source process reports an empty error log,
and the capture-helper PID/start identity is unchanged. Reading remains paused;
this is live app-layout evidence, separate from game/OCR acceptance.

## Selected-item Where seen tab — source preview

Prices and Database item cards now share a compact shop-sighting subtab beside
Overview and Sources (Sources and Where seen for cash items). Exact catalog
selections also support it before their database entry has downloaded.
[The listing contract](docs/MARKET_LISTINGS.md) records validation, cache and
visibility rules separately from the full-market price snapshot.

- Both WebKitGTK and WebView2 native helper sources compile successfully. The
  local native asynchronous-fetch fixture passes without network, strips sale
  history and preserves the expected exact identity/channel/FM room.
- A real isolated WebKitGTK request for Work Gloves succeeds: **26 validated
  sightings**, including channels and FM rooms, in **4,754 IPC bytes**, with no
  sale-history array. This is dated source evidence, not proof that each shop is
  still open or has that stock. Equipment stats remain unverified.
- Cache regressions cover repeated views, 15-minute expiry, persisted empty
  results, failures retaining old sightings, alias/name/unit/world rejection,
  latest pending selection, hidden/minimized demand, cancellation and stable
  row widgets. A later focused check also rejects in-memory name/unit reuse.
- The complete suite passes **1,426 tests, three skipped, 261.895 s**. The current
  focused suite passes **194 tests** and includes the name/unit-cache regression.
  A final **22-test** pass also covers a small callback-scope correction: first
  valid-price confirmation belongs to drawing, while paint acknowledgments only
  record their numeric timing fields. Narrow
  UI renders at **460, 520 and 640 pixels** have no horizontal listing scrollbar;
  the three subtab labels fit, and row geometry remains stable.
- Live startup also found a late slide callback holding an invalidated Python
  proxy while the native page container remained present. Slide completion
  safely drops retired targets. Listing visibility now uses explicit subtab
  and owner-page selection, avoiding private Qt-container parent walks. The
  animation/listing/card checks cover live selection checks during a slide,
  native-target retirement, resize and search-return motion. The final combined
  listing/branding/Prices/Database/main-window check passes **193 tests**. The
  ordinary preview displays 26 rows in the selected Where seen panel, with
  Overview/Sources hidden, the layout enabled and no logged exception. Its
  capture-helper PID/start identity is unchanged through the handoff.

Evidence is local and ignored under `evidence/where-seen-2026-11-13/`:
`live-helper.log`, `live-document.json`, `layout.log`, `card-*.png`,
`full-python-final.log`, `final-focused-current.log`, `last-guards.log` and
`animation-guards.log`, `animation-selection-final.log`,
`selection-integrated-final.log` and `preview/`. The first complete run
found one older two-tab UI expectation, which was updated before the passing
complete run. A standalone attempt with the previous parent-walk policy did not
reproduce the live failure; the live window and final selected-page screenshot
are separate evidence. Native Windows live networking/capture and a fresh live inventory
demonstration remain untested; compilation/isolated fixtures do not establish
those results. No installer or public release is produced by this source preview.

## Inventory price latency and first-reply movement — source preview

The [stability record](docs/BLUE_DESCRIPTION_STABILITY.md) describes the first-
reply motion defect and complete-title recognition cache. This applies to every
source-bound inventory category, including Use items. Name resolution retains
the submitted pixels/context; independently proved current geometry supplies
placement. A first result no longer needs another OCR attempt merely because
the same pane moved within the same verified cell.

- A pre-fix regression fails on the first reply after a two/three-pixel pane
  translation. Both capture and GUI regressions now admit that current pane and
  still reject a changed source. Existing comparison, NPC, shop-hover and
  availability checks remain enabled.
- The complete final Python suite runs **1,407 tests, three skipped, 210.468 s**,
  successfully. All **78 Rust tests** pass, including cache size limits, complete
  endings, moved result coordinates, changed/added glyph rejection and hidden
  title rejection. The final focused cache/capture/continuity checks pass 58
  tests before the additional cached-rejection diagnostic regression; the latter
  is included in the complete final suite.
- A controlled 30-request comparison returns **30 correct names and bindings**
  before and after. Median native title time is **74.559 ms before, 4.810 ms
  afterward**; maxima are 111.543 and 75.144 ms. The new run has **25 title-cache
  hits**, while new titles keep the ordinary recognizer. These unpaired local
  measurements exclude real capture/compositor time; host workloads were left
  alone, and a timing ratio is not an end-to-end latency guarantee.
- All **26 saved cases** match through actual native IPC, source validation,
  GUI and offscreen annotation painting, with **zero wrong-item labels**. The
  generated non-equipment painter checks also remain in the complete suite.
  Market data/capture are controlled during QA; physical Windows and a new live
  hover demonstration are untested. Passive live observation did not start
  after the user paused reading; the last Lupin-owned submitted frame was
  inspected instead. No game input or forced resume occurred.
- Diagnostics add fixed numeric counters for first-result reanchoring, title
  cache hits and source-rejection stages. Retrieving the rejection stage uses
  the existing bounded decision cache, without another scan or recognized text.

The local GNU reader is rebuilt. Private evidence is under
`evidence/performance-2026-11-13/non-equipment-latency/`, including `before.json`,
`final.json`, `moving-first-before.log`, `native-final.log`, `full-python.log`
and `painted-replay.json`. Earlier replay results remain separate. The updated
preview preserves the approved sharing session and paused state. No installer
is built, installed or published as part of this source follow-up.

## Non-equipment inventory tabs — source preview

The [description stability record](docs/BLUE_DESCRIPTION_STABILITY.md) explains
the confirmed source-detector gap: only tab positions 0 and 4 were tried. Other
tabs could not obtain the source binding required inside a shop's rectangle or
use the stronger description-retention path. All six measured tab positions now
use the same existing header/control/grid/title/native-frame checks. No fuzzy
identity, weaker pixel proof or shop-description overlay is added.

- The pre-fix regression fails **eight cases** across the four omitted positions,
  with/without a shop. The corrected native test covers single-item acquisition
  on all six positions and their early inventory replies. Changed current
  controls still revoke a previously bound source on the newly supported tabs.
- The real offscreen painter verifies **ten cases**: potions, a scroll, a chair
  and a material, each with/without a shop. Their exact controlled item remains
  painted after a missing/rejected OCR reply and clears on a changed source cell.
  OCR is real; titles/frames are generated, market/catalog data and capture are
  controlled. This is not a live-game or physical Windows capture test.
- The complete final Python suite runs **1,403 tests, three skipped, 233.791 s**,
  successfully. The dedicated three-test acceptance run also passes. **76 Rust
  tests** pass, including source-token changes across tab switches and existing
  comparison-rejection cases. Selected-tab pulse checks now cover all six
  positions at five scales.
- The local GNU release reader rebuilds successfully with two low-priority
  jobs. SHA256:
  `f63f5c74d32573525de504824e4497b2a7b956c63381cd2bcfa22a722be7fcb6`.
  Minerva remains at `7e1aa7d418fb255bd66eb4dce848fc9eb305cd81`.

Private evidence is in `evidence/performance-2026-11-13/non-equipment/`, including
`before.log`, `native-tests.log`, `reader-build.log`, `acceptance.log` and
`full-python.log`. QA uses private Xvfb/D-Bus/HOME/XDG state. The source preview
handoff preserves the existing sharing helper and starts paused; no installer
build, installation or publication is part of this follow-up.

## Blue-description stability — source preview

The [stability record](docs/BLUE_DESCRIPTION_STABILITY.md) describes current-pixel
retention, strict within-cell pane reanchoring, exact-ID conflict handling and
placement outside both captured/predicted native panes. Shop-origin descriptions
remain excluded. No native source/vendor changes or installer builds are needed
for this follow-up.

- Full Python suite: **1,400 tests run, three skipped, 177.775 s**, successful.
  Focused continuity/annotation/UI/capture checks: **223 tests**, successful.
  All **39 release-tool tests** pass; documentation staging includes the record.
- All **26 saved cases** match through actual native IPC, submitted/current
  source validation, GUI and the real offscreen annotation painter: 20 positive
  item cases and six required rejections, **zero wrong-item labels**. Positive
  first-correct painting is 178.35 ms median and 606.6 ms maximum in this local
  sample; two exceed 500 ms. Market/media are controlled, and these measurements
  exclude real capture/compositor latency. No universal subsecond guarantee is
  established. The final replay exits successfully in its private desktop.
- Regressions cover missing/rejected OCR metadata with current modern source
  proof, conflicting fresh OCR names, long stationary holds, pane motion,
  changed source/title/closed windows, linked-window cursor departure and scaled
  pointer cells. Legacy rejection and wrong-comparison checks remain enabled.
- Independent Xvfb/D-Bus/HOME/XDG state and software rendering keep QA off the
  user's desktop. The full suite initially exposed one old movement assertion;
  its replacement checks both safe pending-capture placement and resumed motion
  after the new pane geometry is measured. The complete final suite passes.

Private evidence is under `evidence/performance-2026-11-13/blue-description/`,
including `full-python-final.log`, `final-focused.log`, `release-tools.log`,
`render-replay-clean.log` and `render-replay.json`. Physical Windows capture and
live-game stress acceptance remain untested. Preview handoff uses the existing
sharing helper and preserves the user's paused state; no installation or release
publication is part of this change.

## Inventory/Korean follow-up — source preview

The [follow-up record](docs/INVENTORY_AND_KOREAN_FOLLOWUP.md) distinguishes the
inventory/shop routing defect, annotation-watchdog regression and Korean
recognition/output changes. The final full suite runs **1,386 tests, three
skipped, 198.024 s**. The focused helper/canvas, inventory and Korean checks pass
**149 tests**; all **75 Rust tests** and **39 release-tool
tests** pass. Both original and forced-overlap 26-case inventory replays have no
wrong-item annotations. The updated source preview is open with fresh game frames,
a ready annotation helper and the same approved sharing helper. Physical Windows
and live-hover/Korean-message stress acceptance were not exercised. This is not
an installed or published release.

## Unreleased performance/resource pass — 2026-11-13

This is source and isolated staging qualification, separate from published 1.0.5.
The installed application and approved screen-sharing session were not replaced
or restarted. See [the implementation ledger](docs/PERFORMANCE_PASS.md) and
[storage record](docs/STORAGE_MAINTENANCE.md) for scope, checkpoints and limits.

- The complete Python suite runs **1,370 tests: 1,367 pass, three skip**,
  205.088 s. **75 Rust tests** and **39 packaging/release-tool tests** pass.
  Tests use private Xvfb/D-Bus/HOME/XDG state and software rendering. Native builds
  use two low-priority jobs; both GNU and pinned 1.98.1 musl readers build.
- All **26 saved inventory cases** match their visual oracle through actual
  native IPC, current-frame admission and GUI: 20 correct item cases and six
  rejection cases, with **no wrong-item annotation commands**. Median first
  correct command is **187.85 ms**, maximum **659.6 ms**; three exceed 500 ms.
  Market/media/annotation sinks are fake. This unpaired sample does not prove a
  latency improvement over the previous release or include capture/compositor
  time; concurrent workloads were left running.
- Market availability validation projects names in one query/connection rather
  than 2,014. Two post-change local samples were 25.735 and 49.984 ms versus the
  audit's 685 ms, returning the same 1,487 proofs for 2,014 rows. The largest drop
  replay returns 32 rows in 5.146 ms using one connection/five statements versus
  63 connections/65 statements before the pass. Reads were SQLite read-only,
  query-only, without constructing a writable cache/store. Counts are stronger
  evidence than single-run timings on the shared host.
- New regressions cover cached catalog publication during a blocked network
  refresh, independent snapshot preparation, cancellation/disabled adoption,
  invalid-catalog preservation, replaceable pending jobs, primary-reader restart
  bounds, lazy/idle translation, late source-pixel validation and accepted hits.
  Existing shop scroll/hover, NPC/add-item, identity, pickup, rate/pause and UI
  animation checks remain enabled.
- A real annotation helper confirms latest-only output under simulated pipe
  backpressure, duplicate suppression and numeric paint acknowledgment. The
  acknowledgment is from completed painting, not a compositor presentation fence.
  Diagnostics remain opt-in, bounded and free of recognized text/images; private
  QA removes inherited diagnostic-export paths.
- The separate **830.2 MiB Linux QA stage** retains both local model bundles,
  capture/platform plugins and required libraries. Debug-only stripping removes
  **69,148,113 bytes (65.95 MiB)** from CTranslate2/PyYAML. The original-file
  hashes, archived symbols and transformation records are retained. The staged
  self-test checks actual OCR, native Qt capture/platform plugin loading, TLS,
  synthetic media and real annotation IPC without capturing a display. Both
  actual translation workers also load/run from the stripped runtime.
- **19.83 GiB / 326 archived paths** were hash-verified before removing their
  NVMe originals, after committed checkpoint `604a7fd`. Old paths are preserved
  with symlinks. Another 885.2 MiB of version-verified old installer caches and
  24.3 MiB of retired app-only browser cache were purged. Current installers,
  models, user databases/settings, original recordings and active processes were
  retained. No package was installed, uploaded or published during this pass.

Private evidence is under `evidence/performance-2026-11-13/`, including
`full-python-final.log`, `native-final.log`, `release-tools-final.log`,
`database-final.json`, `replay.json` and `staged-linux-final.log`. The private
storage manifest lives on sda1 and is not included in packages. Physical Windows
capture, live busy-game resource use, display-sleep handling and sustained
capture-to-display latency remain unverified. Full shared-memory transport and
one shared OCR engine are not claimed; the pinned vendor API does not expose a
supported shared-recognizer boundary.

## 1.0.5 release qualification

The [release verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.5/VERIFICATION-1.0.5.md)
records the package builds, installed suites, upgrades, signatures and published
artifact hashes. The source checkpoints below describe their own recorded test
conditions; fixture timings do not include desktop capture or compositor delay.
Native Windows gameplay and production WebView2 acceptance require a Windows
test and are not established by Wine.

## Shop and inventory reading — 2026-11-04 source checkpoint

- The complete Python suite runs **1,354 tests: 1,351 pass, three skip,
  197.611 s**. The skips cover two Windows-native operations and an opt-in X11
  shortcut test. **73 native Rust tests pass**. QA uses private Xvfb/D-Bus,
  HOME/XDG state, software rendering and bounded low-priority workers.
- The real native reader's five public shop listings now pass observation
  validation on their first complete reply. A saved hover frame separately
  improves from four native prices / two initially accepted to **four / four,
  with no retry**, using a controlled identity catalog for that source-proof
  comparison. No reference-price accuracy claim is inferred from the fixture.
- All **26 saved inventory cases** run through the actual `PixelReader`, native
  subprocess/IPC, source admission and GUI. None is filtered on successful
  recognition. A visual oracle covers 20 item cases and six rejection cases;
  all match, with no wrong-item annotation commands. Case 11 deliberately uses
  the older fixture's pointer inside its description rather than at the item
  above it, so it is an explicit rejection test. Market/media/annotation sinks
  are fake; no desktop capture, game input or actual compositor timing is used.
- First-correct annotation commands in those 20 positive cases have a median
  **185.6 ms**, maximum **608.4 ms**. Three exceed 500 ms, including a title
  needing alternate OCR. This is not a universal half-second latency promise.
- Paired old/new validation on the same saved frame drops the median fresh
  proof check from **21.762 to 11.056 ms**, and repeated same-frame checks from
  **20.938 to 0.014 ms**. One native cold request publishes its inventory phase
  at **147.20 ms**, before the final shop result at **394.33 ms**. These samples
  exclude OS capture/compositor latency and sustained resource measurement.
- Current-frame, pointer, masks, hidden/changed rims, exact identity, numeric
  endings, stale viewport replies, NPC exclusion, add-item forms and scaled
  source/title proofs remain covered. Faint cyan cores provide geometry only;
  near-black name quantization cannot relax asking-price validation. The early
  inventory phase cannot clear shop routing or extend its request deadline.
- Source evidence is ignored under `evidence/price-pipeline-20261104/`, including
  `full-suite-final.log`, `native-verified.log`, `replay.json`, `performance.json`
  and `shop-proof.json`. At this checkpoint only the local reader was rebuilt;
  release qualification is recorded separately above. Physical Windows gameplay
  and a fresh live hover/scroll stress test were unverified.
- The **Lupin — shop and inventory preview** was opened. Its existing sharing helper
  retained the same PID/start identity; IPC acknowledged the new preview and live
  frames arrive. The preview initially inherited a position over the native
  status bar. Moving only Lupin beside the game restores identification; no
  game window/input or persistent desktop setting was changed. No shop/item
  description was open, so this was a capture/locator smoke check only.

## Live chat integration — 2026-11-03 source checkpoint

- **228 checks pass (45.835 s)** on a private Xvfb/D-Bus desktop with temporary
  HOME/XDG paths. This includes chat, translation/composer behavior, the complete
  main-window context suite and nine own-paint cases: unknown/real zero origins,
  moved or absent windows, duplicate/missing anchors, 1.5× capture scaling,
  selected-display offsets and clipping. A main-window integration test checks
  that chat and pickup reading receive the same verified client rectangle.
- The user's live report exposed a gap in the earlier screenshot-only test. The
  correct source preview/worker were running, but Wayland reported Lupin's own
  top-level origin as `(0, 0)`. That produced a false exclusion over the chat
  history: ten requests proposed zero history rows with exclusions, versus 150
  proposals without them. A two-control paint proof now locates Lupin in the
  shared image; the live trace confirms its actual right-side rectangle leaves
  the history rows available. Native composer exclusions use the same policy.
- A further RAM-only sample from the existing sharing helper showed changed
  source/background pixels but unchanged foreground glyph bitmaps. History
  cache/progress keys now follow that bitmap; primary OCR retains the original
  antialiasing. A binary-only primary read was rejected during testing because
  it lost one timestamp-free fixture. Both existing native-glyph fixtures again
  recover all four named messages, with timestamps enabled/disabled, in
  approximately **1.14 / 1.13 s**.
- The real controller/worker replay now obtains game bounds and HUD coordinates
  from the native locator, rather than supplying hand-chosen hints. With
  simulated changing backgrounds around the screenshot's unchanged native
  letters, it returns one properly separated translated history entry in the
  normal four-second scan; latest first accepted result was **1.19 s** after
  scanning began. Source hashes are in
  `evidence/screenissue1-20261103/moving-replay.json`.
- The latest live sample contained only English history rows. The user chose to
  test the Korean line later, so live acceptance of that line remains pending.
  No game input was sent, no new sharing session was opened and no live image
  or transcript was saved. Bounded metadata is in
  `evidence/chat-live-20261103/{live-metadata-before-fix.json,live-metadata.json,shared-row-results.json}`.
  This source has not been packaged or published.
- The updated **Lupin — chat and status preview** is open with the same sharing
  helper. The UI acknowledges activation and its startup log is empty. No scan
  was started after the user chose to test later. Current metadata is in
  `evidence/chat-live-20261103/preview-{launch,verification}.json`; the preceding
  cache-failure trace is retained as `live-metadata-before-cache-fix.json`.

## Chat history and quest follow-ups — earlier source checkpoint

- **201 checks pass (14.754 s):** 126 Database/reference checks, 60 chat checks,
  14 translation-layout checks and the main-window HUD/context transport check.
  The private Xvfb/D-Bus run uses temporary HOME/XDG paths. Coverage includes
  timestamp parsing, mixed white/colored rows, native scrollbar evidence,
  synthetic 0.75× / 1.5× UI layouts, header-only badge preparation, separate
  high-confidence body reads, deferred retry caching and bubble/history dedup.
  New regressions cover translucent scenery/coloured links, progress past an
  unfinished row, intact versus malformed headers, separate sender/body anchors,
  continuation text and cancellation between model operations.
- A single frame from the existing approved share showed the old generic
  detector selecting badge fragments instead of complete history rows. The
  dedicated detector recovered all four visible rows; badge preparation raised
  complete-row OCR confidence to approximately 0.94–0.96. Those live rows were
  English, so this proves layout/header recovery rather than live Korean
  translation acceptance. No game input was sent or additional sharing requested.
- A separate **simulated scene** combines native Korean glyphs and chat controls
  with generated names/background text. The unmodified baseline found zero
  target messages. The revised code recovered all four named messages with
  timestamps enabled and disabled, translating the body as bonus/rush text.
  The current native-glyph fixtures recovered all four named messages in
  **1.18 / 1.07 s**. These exclude capture/presentation and vary with load.
  One generated timestamp-free name, Player0, was read as Playero; character
  aliases are not added.
- The user's real `screenissue1.png` reproduces a missed Korean row in the old
  four-second scan. Its text crop incorrectly extended to **426 pixels** through
  translucent scenery; the revised foreground bound is **235 pixels**. The real
  controller and worker now return one correctly separated sender/message and
  one translated history entry within the unchanged four-second window. Latest
  first accepted result was **1.09 s** after scanning began, following **0.76 s**
  of model loading. No timestamp/name enters the translation. The older eight-
  second replay only found the line after about 5.56 s and translated malformed
  header metadata. Screenshot replay is not fresh live moving-chat acceptance;
  physical Windows interaction is also unverified.
- Rowen's released steps **50 → 70 → 100 → 150 → 200 Cursed Dolls** resolve via
  completed-prerequisite links. Tests cover branching/deduplication, exclusion
  of unavailable and active/unstarted requirements, thumbnail links, Back and
  in-place follow-up updates without rebuilding the selected quest card.
- Evidence is `evidence/chat-history-20261103/{tests.log,replay.log,replay-results.json}`.
  Current regressions and screenshot replay are in
  `evidence/screenissue1-20261103/{tests.log,findings.json,fixed-replay.json,previous-fixtures-results.json}`.
  Replay metadata records source hashes without message text. These changes have
  not been packaged or published; OCR/translation models and native binaries are
  unchanged.
- **Lupin — chat and status preview** was launched from current source. The
  installed UI handed off through its SIGUSR1 handler; the existing sharing
  helper remained running. The new UI acknowledged activation and has no logged
  traceback. Launch/IPC metadata is in
  `evidence/screenissue1-20261103/preview-{launch,verification}.json`. No live
  Korean message was generated or game input sent during this handoff.

## Market-status motion and investigations — unreleased source

- **47 focused checks pass (1.244 s):** per-line market age rolls, stable caption
  pixels/geometry during motion, unit changes, long diagnostic wrapping,
  warning colours, hidden/reduced-motion behavior, refresh scheduling, search and
  shared number motion. Evidence: `evidence/market-status-motion-20261103/tests.log`.
  The retained status rows replace the old multiline whole-label fade; price
  validity and network scheduling are unchanged.
- A read-only native-helper check at approximately **19:02 local** downloaded
  **2,264,959 bytes** in **3.985 s**, validating **1,934 items / 1,422 priced**.
  The live cache had independently refreshed successfully at **19:01:18**. Both served the same
  source publication from **17:15:56**, already older than the one-hour validity
  limit. This is an old upstream publication, not a failed download. The saved
  October 30 error is historical. Evidence:
  `evidence/market-refresh-20261103/probe-result.json`; no cache, refresh policy
  or configuration was changed by that investigation.
- Read-only native replays of `screenissue2.png` and `screenissue3.png` identify
  adjoining linked-item/comparison descriptions rejected before title OCR.
  Steel Avarice reads exactly when that rejection is bypassed inside the saved-
  image harness. Blue Icarus Cape additionally reads as "Blue loarus Cape";
  orange text is already normalized. No routing safeguard, catalog alias or
  native reader code was changed. Screenshot 3 also needs retained locator
  evidence when its descriptions obscure the HUD. Evidence:
  `evidence/smega-screenissue2-20261103/`. These are remaining recognition limits,
  not fixes included in the current preview.

## Map portals and zoom — unreleased source

- The expanded Database/reference suite passes **126 tests**, including destination
  identity, current render-manifest agreement, ambiguous/scripted exits, hidden
  direct portals, single-portal maps, stale/corrupt image rejection, bounded
  thumbnail retention, zoom/pan, independent layers and clickable navigation
  with Back restoring the map view. Tests run on a private Xvfb/D-Bus desktop
  with temporary HOME/XDG paths; no package or native reader was rebuilt.
- Public-data checks verified **Henesys**, **Henesys Hunting Ground I** and
  **Monkey Swamp I** against the current OSMS portal and render indexes. Their
  original minimap projections were rejected; coordinate-correct thumbnails
  of the matching content-addressed renders display 12, 3 and 2 portals
  respectively at Fit. The HHG I exits resolve to A Hill West of Henesys,
  Henesys and the hidden connection to HHG II. Zoomed views were also rendered.
- Evidence: `evidence/map-portals-20261103/tests.log`,
  `real-map-verification.json`, `real-maps.log`, and `*-fit.png` / `*-zoom.png`.
  The real-data run used a private copy of Lupin's reference database and public
  map images, without capturing or controlling the game. The installed app and
  published 1.0.4 packages do not include these unreleased source changes.
- Unsupported/cropped images without a verified fallback retain the published
  minimap and released Connections list. Unconfirmed destination entries never
  open, scripted targets are not inferred, and local teleports do not open a
  duplicate copy of the same map. Physical Windows interaction has not been
  rechecked for this feature; it uses standard Qt widget events on both platforms.

## Lupin 1.0.4 release

The [1.0.4 package verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.4/VERIFICATION-1.0.4.md)
records final artifact hashes, install/upgrade/removal results and platform
limits. The same release includes signed update metadata and build information
binding its three native packages to the tagged source. The dated development
checkpoints below record the source evidence collected before packaging; their
preview PIDs and unreleased status describe those earlier checks.

Release formats are Windows x64 Setup, Arch/Manjaro and Debian/Ubuntu packages.
Portable Windows archives are retired. No package test sends game input or
restarts the user's game/capture session. Physical Windows gameplay, production
WebView2 and the remaining live add-item reproduction are distinct from fixture
and isolated installer acceptance.

The current design is documented in [ARCHITECTURE.md](ARCHITECTURE.md) and
[Shop recognition and price ownership](docs/SHOP_RECOGNITION.md). Dated checks
below record the behavior and limits of their particular source/release; older
NPC-hover results are historical and do not override the current exclusion policy.

## Tracking and reader performance — unreleased 1.0.4 source

- **Current preview:** **Lupin — tracking and shop preview**, PID **1925988**,
  uses the updated source and locally rebuilt native reader. The approved
  sharing helper is still PID **846570**, start tick **5282269**. Its session
  was preserved during SIGUSR1 handoff; no new sharing request was needed.
  Settings were backed up first. The preview log is empty and tracking starts
  stopped. The installed package/public release remain unchanged at 1.0.3.
- **Tests:** the complete Python suite passes **1,285 tests, three skips,
  161.818 s**; all **69 native unit tests** pass. The final 35 capture-admission,
  scheduler, diagnostic and real-native cache/progressive-protocol checks pass
  after the final source changes. The 165-test form/UI/annotation run includes
  30 pointer positions over controls across five scales and existing overlap-only
  fades, closure, interruption and stale-reply checks.
- **Pickup admission:** all 145 saved lossless frames now pass current result
  admission and the tracking panel with matching same-frame character proofs
  while EXP confirmation remains pending. There are no gaps and the total
  matches direct ledger replay. This harness supplies verified game readiness
  and lacks the preceding 27-minute session; its 281 is not an independently
  annotated ground-truth income claim. A separate committed anonymized arrival
  fixture proves exact counting, including duplicate deliveries, through the
  production admission/panel path. Late, foreign-session and foreign-capture
  results are rejected; different name pixels retain the context hold.
- **Shop timings:** saved native-only requests measured 21–39 ms for a known
  unchanged full page, 582 ms for a new page and 3 ms for an identical cropped
  page. A partly covered page returned three priced rows at 384 ms, then four
  at 615 ms. The cold first opening still took 1,203 ms. Capture, source-proof
  validation and compositor time are additional; these are individual loaded-
  host measurements, not end-to-end or percentile guarantees. Native cache tests
  verify name/price/rim changes, capture/viewport changes, crop origins and clipped
  title exclusions. Both partial/final replies keep their original request/deadline.
- **Live smoke:** the preserved share shows six correctly populated shop labels.
  Numeric diagnostics confirm cache hits and approximately 93–160 ms recent
  capture-to-reader delivery, with no OCR text in the diagnostic file. This is
  delivery timing, not a measured compositor presentation time. No game input
  was sent. Live training and the user's remaining add-item reproduction are
  pending; physical Windows gameplay/capture was not retested in this pass.
- Detailed design, implementation checkpoints and evidence limits are in
  [TRACKING_AND_READER_PERFORMANCE.md](docs/TRACKING_AND_READER_PERFORMANCE.md).
  Private scripts, backups, metrics and captures remain ignored under
  `evidence/tracking-reader-improvements-20261102/`. Only the local native reader
  was rebuilt for testing; no installer or release was built/published.

## NPC/window preview — earlier checks for the unreleased patch

- **NPC-only preview checkpoint:** **Lupin — NPC shop preview**, process 1827942, was running
  from the updated source. The SIGUSR1 handoff preserves capture helper 846570
  with the same start tick; its approved sharing session was not restarted.
  The preview log is empty. User settings were backed up before reload.
  The installed package and public release remain 1.0.3; the source changes are
  recorded under unreleased 1.0.4 and have not been packaged or published.
- **NPC tab/window repair:** the 19.541-second recording
  `Lupin-2026-11-02_16-58-40.mkv` exposes the earlier detector's All-tab and
  one-column assumptions. NPC ownership now comes from the whole connected
  control/frame grid, acquired with bounded two-dimensional components from
  either column. Reusable samples omit selected tabs and wallet digits.
  Present/unknown/absent states retain exclusion through temporary uncertainty;
  exposed contradictions release it. Initial acquisition still requires exposed
  native controls and does not classify a blue table from item names alone.
- All **10 sampled recording states** now acquire and retain NPC classification;
  **20 left/right-column hint searches** pass. Two real native name-only replies
  from the recording are excluded before becoming player observations. The
  replay's median known-header check is **0.948 ms** on the loaded host; this is
  a local diagnostic, not a portable performance guarantee. OBS compression
  means this replay is distinct from raw-pixel/live acceptance.
- **Source checks:** the full suite passes **1,267 tests, three skips,
  214.482 s**, followed by **296 final capture/UI/native-fixture checks in
  53.201 s** after the final inventory-only scan optimization. Coverage includes
  all left/right tab combinations, empty/populated lists, unrelated orange
  scenery, scale, cursor-covered controls, uncertainty/recovery/closure, delayed
  replies, independent inventory overlapping NPC bounds, and immediate GUI/cache
  retirement without another OCR reply. A raw inventory metadata flag cannot
  bypass exclusion. Ordinary inventory-only results avoid a new full NPC search
  but still validate their complete source/header/cell/title proof.
- The full-suite pass also replaces one obsolete OCR-ascent assertion from the
  earlier row-grid repair: the public fixture's native band starts one pixel
  above the ordinary reader's inferred ascent. The test now verifies bounded
  geometry and the complete current title proof while still rejecting the
  blocked asking line. No item, amount or source-proof requirement was relaxed.
  The shared component helper retains the add-item form's existing semantics
  and adds a fragmentation work limit. No native binary or OCR model changed
  for the NPC-controller repair. Private logs/replay scripts are in
  `evidence/npc-window-fix-20261102/`; physical Windows gameplay and live user
  acceptance remain separate. Installers and publication are still pending.
- **Hover/scroll rows and NPC exclusion:** the 23.039-second recording
  `Lupin-2026-11-02_09-59-29.mkv` exposed two distinct failures: omitted
  lower rows beneath descriptions, and old-page labels while a new page was
  already readable. Independent row dividers now correct the accumulated
  vertical rounding. Fresh isolated reader processes recover Mokbi's complete
  `700 for 199,999` asking line at both 8 and 16 seconds with the original
  197-pixel table hint; all six correct current listings are read at 20 seconds.
  This replay verifies recorded pixels, not live compositor timing.
- A failed submitted row no longer rejects its independently current neighbours.
  A partial ROI reply publishes its complete rows while requesting a full-frame
  retry. Exact name/numeric components survive changes confined to a decorative
  currency tail, while changed digits and incomplete endings still fail.
  NPC buy/sell lists and their ordinary hover descriptions are excluded from
  player pricing using native control/frame evidence. The captured Perion NPC
  shop is excluded; generated empty-list/scaled controls and every public player
  shop capture check classification and false positives. Separate inventory
  descriptions retain source validation. Same-position recovery-cache tests
  verify that NPC exclusion immediately clears previous player-shop labels and
  does not repeatedly reset viewport epochs.
- **Checks for these changes:** 380 isolated Python tests passed in 90.641 s,
  followed by 146 capture/UI integration checks in 41.514 s after the final NPC
  cache/paint adjustment. All 64 native reader tests pass. QA uses fresh private
  Xvfb/D-Bus/HOME/XDG state; recording probes start fresh reader processes and
  do not reuse the live app's cache. Only the local reader was compiled.
  The earlier source preview was launched as **Lupin — Shop fixes preview**, preserving
  sharing helper 846570 and its original start tick through SIGUSR1 handoff.
  Package builds, physical Windows gameplay and live user acceptance remain
  unverified for this change. Private scripts, frames and logs remain under
  `evidence/shop-scroll-fix-20261102/` and are never packaged.
- **Settings redesign:** General, Prices, Tracking, Translation and Updates
  use compact cards, centered sliding tabs and a modeless dialog. Both
  520 × 660 and 460 × 660 layouts fit without page scrolling; shorter windows
  scroll within the selected page and retain the Done button. Rendered all
  five pages at both widths and checked the 460 × 500 fallback.
  **177 isolated Qt tests passed in 44.883 seconds**, covering bidirectional
  translation controls, independent update/market timers, actual shortcut
  change signals, offer/cancel layout, capture tools, reduced motion and
  neighboring UI/update behavior. Opening Settings starts no reader, scan or
  update check. Screenshots and test logs remain private under
  `evidence/settings-redesign-20261102/`. Native Windows rendering has not been
  tested for this redesign; no package or release was produced. The updated
  Linux settings preview was inspected on General on the actual desktop.
  Its approved capture helper remained running through the SIGUSR1 handoff;
  the preview log has no errors. User acceptance remains pending.
- Orange-border flicker was reproduced on **Mithril Pole Arm** with a player
  shop open. A direct desktop screenshot sequence captured the visible price
  card flashing/fading; the earlier sparse shared-frame observations were not
  sufficient to describe it as continuously missing. No pointer or game input
  was sent during this reproduction.
- The local reader correctly identifies the item in **24/24 saved frames**.
  Across eight reference captures, the composite Python source proofs accepted
  only **54/192** comparisons before the repair. All rejections were in the
  cell proof, not its name/header/frame. The native highlight includes a gold
  scanline just inside the blended edge, including dark blends over the weapon
  tip. Requiring aligned exposed native gold anchors now accepts **192/192**
  comparisons, while keeping the exposed icon interior exact and requiring its
  minimum pixel coverage. Generated negative checks reject changed icon ink,
  foreign edge colours, missing/covered gold anchors and alpha changes, across
  75%, 100%, 125%, 150% and 200% raster scales.
- The 23.274-second OBS recording `Lupin-2026-11-02_00-21-32.mkv` shows the
  add-item form moving across shop labels. Its old search rectangle misses some
  positions, and labels can obscure the magenta column. The search now includes
  a complete form beyond the price-label footprint. An already verified form
  can relocate from exposed input fields, footer controls and both physical
  right/bottom rails; contradictory visible controls still veto detection.
  Two-dimensional colour components keep unrelated orange scenery separate.
- Annotation rectangles can remain reported on capture paths which omit our
  paint. Recovery there requires the **complete current native control grid**
  and both physical rails; actual foreground paint cannot supply those cues.
  Geometry memoization, fresh-read restoration after closure and selective
  35% / 110 ms fades remain separate from shop-offer authority. Replay improves
  form detections from **12 to 61** sampled frames. Frames with clipped or
  insufficient exposed evidence remain unknown; no geometry is invented.
- **Settings update attention:** a button-local pulse and internal shimmer
  repeat while an update offer exists. Repeated status refreshes preserve its
  loop; hidden/minimized/Reduce motion states stop the animation and retain a
  static indication. Seven new Qt tests cover lifecycle, rendered frames,
  real Settings wiring, and the absence of sibling paints/layout changes;
  154 neighboring update/branding/UI checks also passed in isolation.
- **Combined regression checks:** **228 tests passed** in **75.001 seconds**
  across inventory pixels/association, native reader, capture integration,
  price-form detection, annotations, UI context and update attention. The final
  focused form suite additionally passes **15 tests** after the recovery-path
  optimization. GUI QA used private Xvfb, D-Bus and user/XDG directories.
- The source preview was launched with the existing approved sharing helper
  retained. The installed package and public 1.0.3 release are unchanged;
  these changes are recorded for **1.0.4 (unreleased)**. Live user acceptance of
  the preview remains pending. Private records stay under
  `evidence/orange-inventory-fix-20261102/` and are not packaged or published.

## 1.0.3 — published and verified

[Lupin 1.0.3](https://github.com/zhuffman68/lupin/releases/tag/v1.0.3) is the
published latest stable GitHub release. Its annotated tag resolves to
`bb42bfb098ae2f9f1eb049a11131f024c27cc2e2`. Both staged application/test trees
match that clean source, with **255 files each**. The later QA-only commit
`331b206` increases the Windows suite deadline; it changes no bundled file.

- **Source:** 1,218 tests, three skips; 63 native reader tests; 39 release-tool
  tests. Both release readers were cross-compiled offline with pinned Rust
  1.98.1. Runtime and model manifests remain unchanged from 1.0.2, and both
  local translation model bundles are included.
- **Final installed suites:** 1,212 tests on each target: Windows/Wine
  (**31 skips, 266.952 s**), Arch/Manjaro (**six skips, 187.666 s**),
  Debian 12 (**six skips, 187.168 s**) and Ubuntu 22.04 (**six skips,
  183.335 s**). Each required **1.0.2 → 1.0.3** upgrade, file checks, removal
  and cache preservation passed. Separate clean-install/removal probes also
  passed on all four targets. Discontinued 0.8/0.9/0.10 baselines remain explicit
  skips; they are not substitutes for the exercised 1.0.2 upgrade.
- Installed checks caught three omitted public shop fixture pairs in the first
  packages. Those builds were rejected, the fixtures included and all packages
  rebuilt. The final suites pass all 27 shop-component tests. The expanded
  Wine suite uses a bounded 600-second deadline after the old 300-second
  deadline was reached; individual test bounds remain in place.
- **Public release:** all **nine assets** match the local release files.
  Anonymous HTTPS downloads of all three complete packages returned **200**
  and matched the signed byte counts and SHA-256 checksums. The pinned
  Ed25519 signature (key `2e52b218af495ba8`), latest-release redirect, exact
  tag and changelog body passed verification. The centered donation button,
  drinking monkey and spacer artwork are publicly available and match their
  committed originals.
- The exact **1.0.2 updater offers 1.0.3** for Windows, Arch and DEB. The
  1.0.3 client correctly offers no update. Both clients use anonymous public
  endpoints and validate the signed manifest. No delta met the 80% threshold;
  these updates use the full native packages. Capture compatibility is declared
  for 1.0.2, whose sharing protocol/runtime files are unchanged.
- Linux native market local-page/Unicode checks and both actual local
  translation workers pass. **Wine does not prove native Windows game capture,
  physical hotkeys, mixed DPI or production WebView2.** The Wine runtime check
  returns 10, so installer transaction QA explicitly skips WebView2 preparation.
- Package QA used private Xvfb/D-Bus/user/XDG environments and disposable package
  roots. The host installation and approved live preview/sharing session were
  retained. Private screenshots, caches, databases and release credentials are
  excluded from every package. No game hooks or game-process access were added.

[Download the verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.3/VERIFICATION-1.0.3.md)
and [build information](https://github.com/zhuffman68/lupin/releases/download/v1.0.3/BUILDINFO-1.0.3.json).
Private receipts remain under `evidence/lupin-1.0.3/`, including the complete
anonymous-download/update-client verification and platform package logs.

## Pre-release source preview — 2026-11-01

- The new-item case was reproduced live on **Dark Starlight (M)** beside its
  **Grey T-Shirt (M)** comparison. The visible icon interior, title and both
  description frames remained stable; the outer gold pixel and selected Equip
  tab's white pulse changed. Eight references against 70 steady saved frames
  passed only **50/560** composite comparisons before this repair. Replaying
  those same captures through the rebuilt reader and Python now passes
  **560/560**, with explicit native `sourceTab` evidence. Changed icon-interior
  and caption pixels still reject. Header-pulse tests cover 75%, 100%, 125%,
  150% and 200% raster scaling, selection/letter/control changes, whitening,
  foreign paint and rounded-corner antialiasing. Border-only visibility cannot
  supply the required exposed icon-interior evidence.
- Inventory placement now prefers above the verified primary description,
  independently of its comparison and inventory. Generated geometry checks
  cover the recorded right-edge layout, a top-edge side fallback, negative
  monitor origins, smooth pointer projection and safe source exclusion.
  Reused cards clear omitted anchors and recalculate offsets after a flip.
- The current **To Sell** capture reproduced a missed form whose inputs and
  buttons were all obscured by our own labels. The revised detector finds its
  **232 × 139** form using the exposed caption, left/bottom frame, paper and
  magenta labels. Isolated tests retain that detection across subsequent
  captures and reject absent caption/frame evidence or owned paint offered as
  native controls. Existing selective-opacity tests cover overlap, restoration
  and interrupted fades. The preview was reloaded with the original sharing
  helper retained, and the user accepted its appearance; desktop interaction
  tests stopped after that acceptance.
- Final source checks: **1,218 tests passed**, **three skips**, **264.526 seconds**;
  **63 native reader tests passed**. Only the local reader was rebuilt. Current
  reader SHA-256:
  `914dd878a612f175f3308007c6bdbb320aa5645e57db881e30c7c0e3d9c06df1`.
  Private records are in `evidence/inventory-animation-20261101/`; they are not
  shipped. These were pre-release checks; the completed package and publication
  checks are recorded above.
- The inventory follow-up reproduced two additional rejection causes: blended
  antialiased title edges over scenery, and a cursor envelope leaving a narrow
  exact strip below the old cell-coverage cutoff. The source-bound title now
  keeps opaque glyphs exact while permitting only their bounded blended fringe;
  generic/shop title policies stay strict. Cell evidence needs at least 16
  scaled, exactly matching pixels, checked before the identical-frame shortcut.
  Fully covered cells remain unknown consistently. Saved captures improve
  composite proof acceptance from **7/441** to **441/441** comparisons for the
  title case; added tests reject changed cells, letters, headers and foreign ink.
- Live QA used **12 shop/inventory layouts with four points per item cell**,
  including both edges, high/low placement and overlapping windows. The wider
  pass exposed cap-pixel and short-divider failures, plus Lupin labels covering
  native rims. Both reader and Python now require bounded corner lanes, complete
  rails and only known exposed native samples. Owned annotation geometry is
  immutable per submission and excluded from OCR. Tests ensure our own readable
  item name cannot supply the inventory title. The final targeted live retest
  covers **16 points** in center, right-edge, lower-left and over-shop layouts;
  all **79** sampled settled UI/frame states retain the price annotation, with **zero**
  recorded annotation removals during those settled spans. Actual saved images
  also show the card. These are sampled live checks on Axe Pole Arm, not a claim
  that every item or equipped comparison has been exercised live. Test drags
  used an external controller under the user's explicit permission. The shop,
  inventory, minimap and pointer were restored, and the sharing helper retained.
  A subsequent **26-second** four-position hover adds **73/73** settled sampled
  states with the annotation present and no recorded removal, including the
  originally failing cell edge. Native popup movement during pointer glides is
  excluded from the settled spans.
- The add-item form now dims only intersecting, measured shop-label rectangles
  to **35%** with an interruptible **110 ms** fade. Moving/closing it restores
  opacity; unaffected shop labels and inventory cards remain opaque. Its source
  observations stay held until a new verified post-closure read, and losing the
  independently exposed shop rims removes the labels immediately. Isolated tests
  cover overlap/miss, movement, rapid reversal, reduced motion, stale responses,
  first detection in a reader reply, actual shop closure and capture crop/DPI
  transforms. This revised opacity behavior has fixture coverage; the current
  live shop did not have its price-entry form opened during this follow-up.
- Final isolated source suite: **1,206 tests passed**, **three skips**,
  **213.649 seconds**. Native reader: **62 tests passed**. Only the authorized
  local reader was rebuilt; installers, installation, commits and publication
  remain on hold. Native reader SHA-256:
  `d69cc4e311654e1d71bb1bbda1c61adca86a52b6b3baf6eca647e699babeaf19`.
  Private follow-up captures, diagnostics and check logs are under
  `evidence/inventory-flicker-followup-20261101/`, excluded from distribution.
- Inventory-hover flicker was reproduced live over **Axe Pole Arm** with a shop
  open and the inventory near the game's right edge. Its animated hand outline
  changed four source-cell pixels one scanline above the old cursor envelope;
  the native panel, title and header proofs remained unchanged. Rust and Python
  now include that measured outline with matching outward rounding, retaining
  the previous lower/right bounds and exact remaining source checks.
  Replaying the same saved captures improves source-proof acceptance from
  **92/162** to **162/162** comparisons. In a repeated live stationary hover,
  the price card is visible in **24/24** steady captured frames, versus **11/23**
  before the correction. These are sampled captures, not a continuous-video
  latency measurement. The user's existing sharing helper was retained and the
  pointer was restored after the authorized hover-only test.
  **212** focused checks passed, followed by **90** final source/capture/DPI
  checks and **58 Rust tests** after matching fractional-scale bounds. Genuine
  cell/title changes still fail; no extra holding delay or fuzzy identity rule
  was added. Equipped comparisons pass fixtures; this follow-up did not test
  such a comparison live in the current shop. Only the local reader was rebuilt;
  installers and publishing remain on hold.
- Follow-up regression repairs: the full isolated suite passes **1,187 tests**
  with three skips (**166.273 seconds**), plus **92** affected card/search/
  Database/Translation checks after sharing their cleanup path. Another **59**
  focused observation/lifetime/acquisition checks pass. The first-shop component
  follow-up is requested immediately once its new frame proof is established,
  rather than waiting for the periodic locator. Name-only rows alone cannot
  request this bootstrap, and current source validation remains mandatory.
- A saved 41-frame down/up-scroll replay reproduced a shop that remained empty
  across several OCR replies despite readable native rows. Its supposedly fixed
  left guard included the alpha-blended inner bevel beside a sold-out row.
  Moving the guard to the solid strokes recovers visible rows in both directions
  without lending identities or asking prices from an earlier viewport.
  Repeated hover-frame handling in that failing span falls from roughly
  **60–70 ms** to **7–15 ms** in this local replay. These are frame-validation
  timings, not a general capture-to-overlay latency guarantee.
- The preceding live preview aborted in Qt/Shiboken layout destruction. Longer
  isolated tests also reproduced freed-wrapper failures in outgoing QWidget
  snapshots and in temporary child animation objects during parent deletion.
  `widget_lifetime.py` now keeps a retired widget's complete QObject tree alive
  until the event-loop turn after native teardown. Cards and transition snapshots
  share that path; temporary references drain instead of retaining old cards.
  The final debug-allocator stress run passes **9,000 animated updates** over
  more than seven minutes, beyond both earlier failure points. Its bounded
  retirement checks and explicit child-animation release tests pass. A source
  preview is open for user testing; its previous sharing helper had exited,
  so capture requires Start reading again. This run used saved frames and an
  isolated desktop, with no game input. Live acceptance remains separate.
- The earlier source preflight passed **1,182 tests**, with three explicit
  skips, in **173.476 seconds** inside private Xvfb/D-Bus QA. The rebuilt local
  GNU OCR reader passes **58 Rust tests**. Earlier orange-selection coverage
  includes **171 shop/source tests**, including **26 public native-component
  integration tests**, and is included in the full run.
  The EXP/shop IPC fixture now supplies ongoing fresh frames during its initial
  wait, matching live capture; the production 1.5-second freshness limit remains
  intact. An obsolete optional-metadata assertion was corrected to preserve a
  valid current strict-reader amount when extra component recovery abstains.
- Recording replays verify nine stable inventory sightings with both manual and
  automatic game cropping: **18 native/source/frame checks** pass, followed by
  nine offline UI replays resolving the expected exact IDs and placing one card
  outside the source and complete descriptions. These include Dark Starlight,
  Blue Legolier Pants and the personalized Gold Nordic Helm. Translucent inventory
  dividers no longer truncate a frame or create a combined two-panel rectangle;
  owner lines do not move its physical cap. An independently framed comparison
  can establish a partly visible seam without lending its name.
- Generated reader-to-Python cases pass at **125%, 150% and 200%** UI scaling.
  Rust and Python now use the same scaled stroke sampling, including odd-width
  antialiasing. Version-three proofs preserve exact source/header/cell/title
  checks while validating translucent frame structure independently of changing
  scenery colours. Tests reject changed titles, cells, controls and missing rims.
- The actual recorded price-entry dialog is detected despite our two opaque
  labels covering its header/inputs. The earlier real-frame UI sequence retained both shop
  observations through form visibility and closure/reacquisition, then accepted
  **three** newly verified listings. That check used the previous global-hide
  presentation; the selective fade now has the fixture coverage described above. Capture can obtain the modal
  exclusion before GUI image delivery; stale pre-closure responses cannot restore
  labels or mutate the held observations. Generated forms cover 75–200% scaling,
  missing controls, annotation masks and cursor-fragmented labels.
- These are static-recording and isolated fixture checks, not new live game
  interaction. Some transitional/compression-damaged recording frames still
  abstain. Live hover/scroll acceptance remains for the user; physical Windows
  capture and installers have not been rebuilt/retested for this follow-up.
- The real public selected-row sample reproduced a missing **Magic Potion**
  immediately under a generated description, without reading the page first.
  Its orange antialiasing, coloured separator and native bevel now survive both
  the OCR stage and independent Python proof. The observed 400 asking price is
  accepted after clearing every prior-page row/offer; altered letters and cut
  digits remain rejected. The native/Python ink cutoff is also aligned so a faint
  fringe cannot demand a blank column beyond the reader's exported rectangle.
  These are isolated fixture/IPC checks, not new live game input.
- The hover/scroll color follow-up reproduced fresh market references with null
  asking prices: the pointer or description touched only the currency word while
  all numerical glyphs were visible. The old currency-prefix dependency is
  removed: two reads of `Q for N` now need a complete native numeric termination
  boundary instead. Current-frame checks reject covered/changed digits, a hidden
  next comma/digit slot, malformed text/amount pairs and displaced rectangles.
  Joined zeroes retain separate measured digit cells. Saved actual frames recover
  Kumbi Throwing Stars at **700 for 399,999**, Axe Pole Arm at **9,999** and Wooden
  Baseball Bat at **4,288**, with agreeing native/Python component proofs.
- Public component regressions cover the fully hidden currency word, next-comma
  rejection, complete short-number advances, sold-out first slots and retention
  of complete current ordinary-reader prices when optional recovery abstains.
  A structural ledger regression rejects purchased-row
  windows even when the totals heading is outside the viewport. Live inspection
  confirms the real five-row shop replaces the incorrectly priced Sold Items
  pane. The original game frames remain unmodified.
- The stationary flashing incident is captured in 12 unmodified frames. The
  former left guard includes four changing scenery pixels outside the shop;
  its top guard stays unchanged. The corrected inner-bevel guard matches all 12
  frames, while generated real-border changes still retire the page. A later
  approved smooth-pointer/wheel check captures **81 frames** with loaded shop
  labels retained. Its single inventory card also reproduces delayed appearance
  and intermittent loss while moving within a cell, prompting the final protected
  native-panel placement and cached-delivery batching changes.
- `screenissue1.png` and `screenissue1a.png` both read **Dark Starlight (M)** as
  the primary, independently of **Grey T-Shirt (M)**. Cold native replays, title
  and source proofs, and an offline UI replay accept the correct item in both.
  This establishes recognition/routing on the supplied pixels, not complete live
  acceptance for every shop/inventory arrangement. Final tests cover six cached
  quote deliveries causing only one panel refresh, native-frame avoidance for
  single inventory cards and sub-one market values displaying `<1`.
- The latest clean local preview uses GNU reader
  `74737028c75e0a2b49282e4423a10b6a2e2abd086a533a58a3527dd6184d9a35`.
  The approved sharing helper (PID 5703) is preserved across the handoff to
  **Lupin — Inventory preview**. The running preview's reader executable matches
  this hash and its annotation canvas remains running. This follow-up uses
  saved frames without sending live game input. Earlier native timing samples
  and these replays do not establish an across-the-board sub-second guarantee.
- A 35-second external OS-input test uses 51 eased intermediate positions for
  each pointer trip, including restoration, and captures **103 frames** while
  hovering, scrolling and returning between pages. Both affected comparisons
  retain their colored percentage badges in **all 22 selected stable second-page
  frames**, including the two different hovered-description positions. This is
  a sampled local regression, not a universal zero-latency guarantee.
  The earlier Qt-pointer-only pass did not exercise the game's hover events and
  is explicitly excluded from this acceptance claim.
- November 1 follow-up: 71 new captured frames reproduced an unrelated Sold Items
  candidate replacing the real shop during hover. Final native and integrated
  UI replays recover the real table, keep six loaded labels under hover, discard
  the previous page before scrolling reads, and accept the exposed Blue Potion
  name/asking line. Pointer-blocked asking text stays null. With the real catalog,
  duplicate Blue Potion identities remain unresolved rather than guessing an ID;
  a separately labeled exact-ID control exercises its annotation path.
- Public native-component regressions cover unrelated ledgers, independent
  names/amounts, clipping, literal complete ellipses and partial-marker rejection.
  Current-frame Python proof checks include broad separator ascent offsets and
  the same three-dot morphology. Recovery remains available under a verified pane
  after the ordinary detector returns only a known subset of rows.
- Real own-app diagnostics verify a launch fetch and a timer-triggered 60-second
  retry, both returning the same expired 08:00:56 UTC publication. A later normal
  preview launch check at 09:35 UTC obtains the newer 09:15:56 publication and saves
  1,917 exact rows / 1,396 prices. The visible Prices warning now separates check
  time, publication age and next retry. It never refreshes publication/sale ages
  merely because a download succeeded. New-generation annotation propagation is
  covered independently without pointer movement or another OCR read.
- The final clean source preview uses the rebuilt GNU reader and the approved
  sharing helper; temporary own-app diagnostics are removed from the launcher.
  Installer builds, version bump, commits, pushes and publication remain on hold.
- Live tests reuse the approved capture helper. With the user's permission,
  external scripts move the ordinary OS pointer and wheel over the open shop;
  no input functionality was added to Lupin. Tests cover icons, names, asking
  prices, row edges and gaps on three pages, plus wheel scrolling from six
  positions over item rows. Final live frames and bounded diagnostics are private.
- The tests exposed cursor/frame timing, personalized-title geometry, nearby
  cyan scenery, partial description edges and a purple-tinted scrollbar thumb.
  Native geometry and row-source comparisons now have separate exclusions;
  unchanged listings remain independent of a rejected row or late OCR reply.
- Review of the user's 19:13 OBS recording reproduced a late-read path that
  discarded still-valid rows, shop descriptions escaping into inventory pricing,
  and old shop references fading over newly scrolled items. Row rejection now
  preserves independent table context, late reads preserve surviving rows, and
  rejected shop labels have no retirement fade.
- Repeated live testing caught duplicate browsing templates from one-pixel OCR
  rounding. The controller and browsing cache now canonicalize slots before
  template capture, including after old rows have been rejected. The earlier
  68-second three-page hover sweep and 48-second scroll-over-items sweep retained
  **509 lossless captured frames**. Bounded diagnostics recorded no container
  losses or duplicate description-price cards. The hover sweep had no false
  page invalidation or row rejection; its pixel check found no wrong first-row
  references. Scroll transitions still showed the old first-row label in four
  sampled frames (one or two samples per transition at roughly 5 FPS), so capture
  and annotation delivery are not claimed to be instantaneous.
- Follow-up review of the user's 19:59 recording showed labels disappearing
  during ordinary hovering while other rows stayed unchanged. A varied live
  replay reproduced false name-only scroll events. Same-slot native name anchors
  and an unchanged exposed thumb now veto that fallback; confirmed thumb
  movement still wins. Blocked loaded rows retain last-seen references without
  retaining a current offer, including when pane geometry is incomplete.
- The revised 46-second hover test captured **205 lossless frames**. All six
  loaded labels remained present in **all 196 post-load frames**, verified in
  captured pixels as well as bounded annotation-state diagnostics. There were
  no hover-induced viewport changes or row retirements. A separate 48-second
  scroll-over-items regression captured 201 frames and still invalidates old
  pages. Some scroll-transition samples retain the prior label briefly; this
  does not claim synchronous capture or perfect scrolling under occlusion.
- The frame-first name check requires two exposed native glyph changes and no
  unchanged page anchors for a viewport change. Selection recolours, native
  panes, prices, blank-background rejection, masked-template retention and cursor masks
  have regression coverage. A local 100-iteration unchanged-band benchmark
  measured 1.2 ms median for six names and 5.0 ms for the 24-row bound. These are
  generated-pixel timings, not end-to-end game latency guarantees.
- Scrolling clears old items/offers while preserving the independent full-table
  frame proof. Changed exposed item titles cannot inherit old cached items, preventing
  repeated recovery/reset cycles beneath descriptions. Previously unseen items
  fully covered by the game's description still require readable native pixels;
  this preview does not guess a hidden identity or amount.
- Captured replay with purchased items above the totals recovers the real shop
  rather than treating the sales ledger as its listings.
- A later scroll regression reproduced the hovered-row omission: the strict
  reader required both its visible name and its cursor-blocked asking line.
  Independent name recovery now reads Heckler and Blue Legolier Pants in those
  same captured frames while leaving their asking prices null. Public-sample
  integration tests cover a blocked Fish Spear asking line, its seven-pixel grid
  offset, preservation of unrelated prices and refusal of a cursor-cut name.
- The six-position live scroll test records 198 frames with the new path;
  diagnostics recover Heckler, Blue Legolier Pants and Gold Nordic Helm under
  the stationary pointer. A comparable first-row blank run lasted 4.4 seconds
  before the change and one sampled frame in the revised run. This is a local
  example, not a universal latency bound or proof of fully hidden identities.
- A masked-panel benchmark returns identical scalar/batched geometry with
  median time decreasing from 61 to 37 ms. Separate live profiles reduce UI
  reading-processing p95 from about 255 to 75 ms. OCR/capture time still varies
  with concurrent system load. The optimization preserves frame predicates;
  it does not weaken the body, source, game-area or market-identity checks.
- Name-only references use exact current title pixels and unique catalog IDs,
  never an inferred amount, tier or a covered-icon guess. They remain through
  later OCR misses and can acquire a subsequently verified asking line without
  a page reset. Stationary unchanged shop reads and reusable verified panel
  geometry have scheduling/source-validity regressions.
- The final varied-hover pass retains six labels in all **202 post-load frames**
  of 212 lossless captures, preserving the previous hover-retention repair.
- The incremental-history follow-up passes **30 history/motion tests and all
  99 UI-context tests** in private Xvfb/D-Bus QA. Regression checks count row
  content paints during new active cards and insertions, isolate quote/thumbnail
  updates, preserve interrupted opacity and bound the visual cache to viewport
  neighbors. The two-second grace and 100-entry session limit remain unchanged.
  These automated checks do not establish live visual acceptance of the update.
- A further hover/scroll follow-up reproduces full-row rejection when a native
  description touches only blank space after readable text. Recovery now covers
  every unread hinted slot and supplies independent name/asking rectangles.
  Twelve new controller checks cover complete versus cut/blocked text and
  source-mask deltas; nine public native integration tests cover neighboring
  rows, asking lines, grid alignment, native colors and conservative refusal.
  Three retention checks ensure name-only updates preserve last-seen amounts
  without promoting them to current offers or carrying them to a new page.
- A 14-request replay of private captured pixels recovers complete neighboring
  names/amounts and refuses cut prefixes. The first affected read takes 397 ms;
  cached repeated reads have a 33 ms median. These are local reader timings,
  not end-to-end overlay latency guarantees. Work/cache bounds remain 24 slots
  and 96 line results, with no new model/runtime dependencies.
- The subsequent live 19-second test captures **58 lossless frames**, including
  actual downward and upward wheel scrolling while descriptions remain visible.
  Exposed new-page listings recover independently of the old popup; already
  loaded comparisons stay visible through hovering. Fresh cut-off names remain
  unknown until exposed. This is sampled live verification, not a claim that
  every scroll transition or completely hidden listing is immediately readable.
- A later inventory investigation reproduces a post-OCR title-proof rejection:
  15 consecutive Grey T-Shirt / Leather Sandals frame pairs have identical
  visible glyphs but changed dark pixels in the title's trailing six columns.
  The new native-panel title proof accepts all 15 while rejecting changed
  letters, colors, bright occluders, lost panels and covered source evidence.
- Inventory associations retain exact source-cell and interior header/frame
  checks; only tiny rounded header corners are omitted. Ten new capture IPC
  cases preserve fresh inventory proofs through stale shop epochs without
  reviving old shop rows, hover descriptions, caches or timeouts. UI cases also
  cover shop retries, source retirement and a far old popup after pointer moves.
- Seven generated native-reader integration tests and ten private conditional
  controls cover cold missing-marker recovery and source/cap ambiguity. Full
  native frames with the primary marker obscured recover Emerald Staff and
  Green Bamboo Hat from their actual primary title letters; obscured source
  headers withhold the equipped comparison. These are stored/generated pixels,
  not a new live two-panel acceptance test; that case remains for user testing.
- Bounded live diagnostics confirm the former Grey T-Shirt switch rejected 13
  correct native callbacks for about 1.96 seconds. After the fix, the available
  Axe Pole Arm / Bronze Ingot readings are accepted on their first correct
  callback (about 152–185 ms of GUI handling in this loaded test). Sold-items UI
  covered the equipped clothing during the later run, so this does not claim a
  direct live Grey/Leather before-and-after timing comparison. Stationary title
  proofs now skip background-only OCR even when a newer frame omitted the raw
  fingerprint; changed title ink still forces a read.
- This is a local source preview with a locally rebuilt reader. Installers,
  physical Windows behavior and package upgrades have not been revalidated for
  these changes. No new package/release was built or published; the installed
  host package remains unchanged. Private evidence stays outside release assets.

## Current release workflow

GitHub Releases is the sole distribution and update source. The optional
alternate publisher, its tests, generated upload copies and active download
instructions were removed after the 1.0.2 publication. All **39 remaining
release-tool tests** pass. This release-workflow/documentation cleanup does not
change the tagged application or its verified installer hashes.
The previous hosted project is saved as an owner-only draft; a fresh editor
reload confirms the setting and an anonymous page check returns HTTP 404.

## Published 1.0.2

[The public stable release](https://github.com/zhuffman68/lupin/releases/tag/v1.0.2)
contains Windows Setup, Arch/Manjaro and Debian/Ubuntu packages, checksums, signed
update metadata, build information and the final package verification report.
The tag peels to `32ed1ec19ae9f174f5047db1a787e3df4ffe63ea`; both staged
application/test trees match that clean commit, including all 244 files.

- All four installed-platform suites pass **985 tests** each: five skips on
  Arch/Manjaro, Debian 12 and Ubuntu 22.04; thirty skips under Windows Wine.
  Each passes an exact 1.0.1 upgrade, removal and a separate fresh-install cycle.
  Both actual local translation workers run; Linux's native local-page market
  helper also passes. User settings/cache markers survive the transactions.
- The new sales-ledger regressions pass with both rebuilt readers. Private
  replay recovers the six actual shop listings without pricing the summary.
  The ordinary inventory-description path remains available.
- Anonymous downloads of all three packages match the signed manifest, GitHub
  API digests, checksums and local files. The pinned Ed25519 signature verifies.
  The public API and browser latest-release link both resolve to 1.0.2.
- The exact tagged 1.0.1 updater offers 1.0.2 for all three package targets;
  the exact 1.0.2 client correctly reports no newer release. These are protocol
  checks on Linux, without installation or physical Windows input/capture.
- Native Windows game capture, production WebView2, mixed DPI and physical
  hotkeys remain unverified. Historical 0.8.0/0.9.0/0.10.0 migration artifacts
  are absent and explicitly skipped. No useful delta met the size threshold.

The host application, installed package and approved sharing session are
preserved. Publication never installs the update on the host. See the release's
[full verification report](https://github.com/zhuffman68/lupin/releases/download/v1.0.2/VERIFICATION-1.0.2.md)
for package transactions, isolation and platform limits. Later verification-only
documentation commits do not change the tagged application or packages.

## 1.0.2 source and native preflight

The full source suite passes **991 Python tests in 167.053 seconds**, with three
platform/offscreen skips. Identity checks cover duplicate names, latest-frame
icon/asking-price changes, lost containers, cursor occlusion, reason-only market
updates and recent-item IDs. Browsing checks cover bounded priority, late epochs,
dragging, native selection palettes and tooltip/annotation exclusions. Shared
cards retain explicit no-sales, missing and unverified-variant states.

GUI tests use a private Xvfb/D-Bus session, software rendering, temporary user
paths and reduced process priority. Private screenshots are replayed locally and
are not checked in. The changelog and patch record contain the README's exact
centered donation footer; the compact update review omits its artwork and HTML.
Source details are in [the patch record](docs/PATCH_1.0.2.md). The authorized
follow-up fixes address the read-only audit: rescans retain active deadlines,
submitted requests carry their captured context, observation/annotation geometry
have separate owners, exact-ID search stays independent of market coverage, and
retired provider/drawing paths are removed. An independent integration review
found no concrete remaining defect.

All **46 release-tool tests** pass. Windows staging rejects absent or wrong-platform
reader inputs before replacing a stage or invoking the installer compiler. Package
QA selects the requested release and explicitly reports migration skips. A harmless
real probe verifies that the shared QA wrapper creates its private Xvfb, D-Bus,
temporary user paths and offscreen Qt environment. Windows QA rejects known-folder
links that escape that private desktop before running Wine or an installer.
A real isolated native-HTML probe also activates its private document portal and
cleans up successfully without changing the child result or the host portal.
Final package transactions and publication checks accompany the release in
`VERIFICATION-1.0.2.md`. No running host app, sharing session or package is replaced.

All **34 Rust reader tests** pass with pinned Rust 1.98.1. Both Linux musl and
Windows gnullvm readers are rebuilt offline. The Linux release is static PIE
without dynamic dependencies; Windows retains its existing unmodified unwind DLL.
Two generated whole-frame regressions pass against the new GNU and musl readers.
Private replay confirms that the sales ledger is excluded, the real shop's six
listings and amounts remain readable, and inventory descriptions remain available.
The original screenshot is not distributed. Native Windows game capture and
WebView2 acceptance remain separate from Wine package checks. Sub-one native UI
scaling retains the existing minimum title-marker-size limitation.

## 1.0.1 regression coverage

- The configured source environment passes **867 Python tests**, with three
  platform/offscreen skips. Nine release-tool tests pass.
  New cases exercise lost recognition, manual-crop validation, source-frame
  clocks, original-character reacquisition, epoch rejection, independent pickup
  work, covered/late results, snapshot expiry and real update-timer delivery.
- Additional session-control regressions cover Stop then Start on another
  character, stopping while paused, preserving a pending failed history save,
  and a sticky tracking-hotkey pause while the game is unrecognized.
- Six real-OCR Python checks and four Rust pickup checks cover system-message
  parsing and fade normalization. Private replay of 205 captured crops recovers
  the complete annotated eight-arrival burst: 165 mesos, including the previously
  identified 137 and a further visible pickup of 28. The initial old pickup is
  seeded, not counted. The checked-in trace has no screenshots, user names,
  private text, absolute timestamps or original visual hashes.
- Structured ledger tests cover repeated equal amounts, partial/unknown reads,
  recovered old prefixes, known coverage loss, invalid geometry, duplicate and
  out-of-order delivery, 1,800 distinct arrivals, and bounded records/buckets.
  Unknown-only evidence cannot confirm a new currency amount.
- The stale-to-fresh integration keeps the shop, cursor and numeric price fixed.
  Production queued signals update the real annotation receiver without another
  OCR pass or changing the row object/key/content identity.
- Update checks are exercised through real Qt timer events, including two
  periodic checks, cooldown/busy/rate-deadline deferral, interval changes,
  disabling a pending launch check, and persistent once-per-version notices.
  An isolated styled preview verifies the compact review sheet; native desktop
  notifications are mocked rather than displayed over the user's session.
- Linux musl and Windows gnullvm readers were rebuilt with pinned Rust 1.98.1.
  Linux is static PIE without dynamic dependencies; Windows retains the prior
  DLL import set and existing unmodified libunwind dependency.
- Production-worker checks read the real clear/faded pickup pair with exact
  amounts, visual evidence and job context. RTen's own thread limit is explicitly
  set to one inference worker; Rayon/OpenMP settings alone do not control it.
  The bounded process exits cleanly. Portable synthetic raster fixtures avoid
  Wine font-substitution failures; identical PNGs produce identical pickup
  results in the Linux and Windows readers, including the actual game crops.
- A separate 30-second candidate check reused the approved sharing session in
  the Free Market without restarting the installed app. It kept approximately
  five crop samples per second and added no false income in the absence of
  pickups. This is idle live coverage evidence, not an active-training accuracy
  or loaded-memory measurement; the counted training evidence is the replay.
- Native Windows acceptance remains unavailable: the dedicated saved QA clone
  resumed headless but supplied neither a usable framebuffer nor GuestControl.
  It was cleanly saved again without OS reconfiguration or game interaction.
  Package transactions, final hashes and publication checks are recorded in
  the release's accompanying `VERIFICATION-1.0.1.md`.

## Published 1.0.0 distribution

- The public stable release contains three native packages, checksums, signed
  update metadata, build information and a verification report. All three
  anonymous downloads match the signed manifest, GitHub digests and local files;
  independent Ed25519 verification passes. The tag resolves to `ed4527a`.
- Final Windows Setup passes 788 installed tests with 30 platform skips and
  install/upgrade/removal checks under Wine. Final Linux packages pass 163
  targeted checks on each of Arch/Manjaro, Debian 12 and Ubuntu 22.04, following
  their successful 788-test initial installed suites.
- The installed 0.17.10 updater and exact tagged 0.17.7 client both recognize
  the public signed 1.0.0 update. No host installation was performed.
- Fourteen older GitHub releases were removed after download verification.
  Source tags and history remain. Later README/media commits do not change
  application code or the published packages.
- The README includes the four-tab screenshot overview and updated header and
  donation layout. Original screenshots and both composite layouts remain local.
- Native Windows acceptance remains unverified. The dedicated test clone did
  not provide a usable display or GuestControl after its Windows configuration
  screen. Its state was saved successfully, closing it without discarding the
  in-flight OS state or changing any other VM.

## Lupin 1.0.0 — source and release preflight

- **794 Python tests pass in 85.012 seconds**, with three platform/offscreen
  skips. The final run includes the legacy-updater success-notification gate,
  writer submission/notification motion, outgoing terminology and portal identity.
  GUI/helper tests use isolated Xvfb/offscreen, software rendering, temporary
  fixture data and reduced process priority. Nine release-tool tests also pass.
  The Rust readers, native market helpers, runtime manifests and both bundled
  models are unchanged from the verified 0.17.10 components.
- Arch/Manjaro, Debian 12 and Ubuntu 22.04 isolated package checks pass the
  explicit 0.17.10 upgrade, fresh install and removal paths, offline OCR/overlay
  startup, native market helper and installed suite: 788 tests with five skips
  on each platform. The six source-only PowerShell methods are skipped as a
  class when that optional developer tool is absent; no test files are missing.
  Final artifact hashes and post-staging checks accompany the release assets.
- Windows test fixtures explicitly bootstrap their temporary helper package
  under embedded Python, use the installed resource root and pause automatic
  animation clocks during manual samples. Fake frames start with defined pixels.
  These fixes keep test behavior independent of allocator contents and VM speed.
  The 32 affected Windows checks pass in isolated Wine. Native Windows game
  focus/fullscreen and updater acceptance remain separate from those checks.
- Prices return-motion fixtures cover Backspace/X, selected/unselected items,
  empty results, rapid interruption, existing card identity and reduced motion.
  The old 12-pixel final-spacing and 26-pixel delayed-count jumps are absent.
  Compact sorting preserves options, navigation/back state and the existing row.
- Writer motion checks cover Enter before and during preview updates, frozen
  geometry and enabled colours, cancellation, reopening, Reduce motion, the
  copied notice's independent lifetime and actual second-monitor coordinates.
  The result notice waits for the editor to disappear and uses the same corner.
- The actual bundled outgoing model was exercised with 40 synthetic messages:
  38 accepted drafts and two blocked corrupted-name results. The checks cover
  MapleStory/party-quest terminology, towns, market/trade shorthand, exact item
  names, numeric roles, questions and negation. Warm model calls ranged up to
  314 ms with two threads. These are scoped examples, not general translation
  accuracy or end-to-end latency acceptance. No real drafts or clipboard data
  were read or written by the audit.
- Thirty-three independent desktop/startup/overlay tests include real versioned
  annotation IPC, bounded automatic/manual recovery, no writer replay, strict
  receipt identity/size/deadlines, FIFO/symlink rejection, fixed diagnostics and
  a fresh interpreter proving that the installer receipt module imports no Qt.
- The Windows helper passes six test groups: 19 actual-script scenarios and two
  deadline cases under cached Linux PowerShell, with native executable actions
  mocked. These cover successful and failed startup, exact token/version/PID,
  live-child checks, Unicode/space paths, cancellation, tampering and duplicate
  prevention. This does not establish native Windows installer/update acceptance;
  that remains for a built installer and Windows test.
- Read-only same-user session-manager probing recovers both missing XWayland
  authentication and the custom GLib schema directory while preserving the
  display. No running application/session environment was changed by that probe.
- A private in-memory copy of the current reference generation yields exactly
  one user confirmation and 14 verified recipe/catalyst proofs: 171 of 208
  scrolls searchable, with 37 other scrolls still unproven. Ten native-observation
  UI fixtures exercise fresh shop/inventory/pinned descriptions and conservative
  rejection of aliases, retained/covered content, screenshots and stale context.
  Availability evidence does not create market prices. Live data was read-only
  during these fixture/audit checks.
- The drinking GIF and Donate artwork appear only in the README footer; no
  application icon/header or existing demonstration GIF was replaced. GitHub
  Markdown rendering retains the centered layout and exact PayPal destination.
  Demo screenshots use temporary state, fresh actual market quotes and realistic
  recorded-rate examples. The combined view appears in the README; all website
  demonstration images stay outside application packages.
- At the user's request, a source preview was launched after a coherent backup
  of settings and application SQLite stores. The installed main process handed
  off its existing sharing helper, whose PID stayed unchanged. The new source
  annotation helper runs with both required desktop fields; startup stderr is
  empty. The user confirmed the Win+F8 writer opens after restoring the stable
  installed desktop identity for the source preview. The development identity
  also now repairs only its own generated stale launcher; desktop-file validation
  and Gio lookup pass without changing custom shortcut assignments. The newest
  source preview was approved for the 1.0.0 release by the user. No host system
  package was replaced; installation remains the user's action.
- The refreshed preview starts its annotation helper successfully and shows the
  shared footer at 12 pixels with weight 650. The earlier preview and sharing
  helper had both exited before this refresh, so it was launched idle without
  requesting a new share. No installer was used.

## Pending compact Korean writer and repository cleanup — source only

- **671 Python tests pass in 71.694 seconds**, with three platform/offscreen
  skips. All **23 Rust reader unit tests** and **nine release-tool tests** pass.
  Rust test outputs use a separate secondary-drive target; no release package
  or installed reader was replaced.
- The writer's real helper pipe and isolated Qt fixtures cover shared drafts,
  explicit copy, late edits/cancels, native fallback, helper startup/failure,
  moving during unacknowledged typing, minimum space and Reduce motion. All
  GUI/helper checks ran under isolated Xvfb, without OS capture or game input.
- The measured HUD footer remains guarded by the existing locator proofs.
  Native tests cover footer retention, clipped editor masks and nonzero ROI
  origins. Python capture checks cover manual-crop-to-ROI exclusion coordinates.
  A 1366 × 768 synthetic preview places the 272 × 201 writer wholly beside the
  HUD. This is layout evidence, not live compositor or native Windows acceptance.
- GitHub's Markdown rendering endpoint returns width-only header images with
  `max-width: 100%` and no injected background or radius. The original transparent
  GIF/SVG and canonical application artwork remain byte-identical. Public source
  has not been updated during this pass.
- Retired portable helpers are removed; historical handoffs are archived with
  repaired links. Setup source removes the retired wrapper during upgrades;
  actual installer transaction tests await a later authorized build. Architecture,
  current technical guidance and the developer entry point describe the new paths.
- The installed app, approved sharing session and public releases remain
  unchanged. Live Wayland/XWayland activation, native Windows focus/fullscreen
  and mixed-display DPI acceptance are still required before release claims.

## Pending Database and Korean translation changes — source only

- All **652 source tests pass in 79.550 seconds**, with three platform/offscreen
  skips, after the combined interface and translation changes. New checks cover
  per-section browsing memory, ancestor/search-scope navigation, exact linked
  locations, quest-category retention and artwork selection, cropped minimap
  projection, recorded recruitment phrases, unknown-clause rejection, changed
  text priority, bounded scan cadence and translation-history scroll anchors.
- The follow-up breadcrumb spacing correction passes all eight navigation
  checks. Refreshed compact previews confirm that root/category links stay
  together on the left and long paths retain their ancestor menu and elision.
- Private offline previews use the current 432-pixel Database content width
  within a 464-pixel frame, copied reference data and clearly marked sample
  prices. The redesigned selected-item card is shared with Prices. No live
  reference cache, installed app, screen-sharing session or game is modified.
- The newest recording isolates two translation errors with substantially
  correct Korean OCR: an incomplete King Slime recruitment request and a
  hallucinated bonus/rush joining message. Actual bundled-translator replay now
  uses complete phrase handling for both, preserving the stated `3/4` count and
  both party options. Unknown clauses still require conservative model/partial
  handling. This does not establish general translation accuracy.
- A four-second controlled frame/worker probe requests 16 frames, accepts a new
  source introduced at 1.4 seconds, retains two distinct history events and ends
  idle. This verifies scheduling/event behavior with a simulated worker; it is
  not a live game detection or latency benchmark. Compressed OBS frames remain
  unsuitable for proving strict raw-pixel detector coverage.
- A fresh check using the installed ReleaseClient succeeds: installed v0.17.7
  and GitHub's latest published v0.17.7 match, so no update is offered. v0.17.9
  remains unpublished at the user's request. These changes have no new package
  build or Windows acceptance claim; existing local v0.17.9 artifacts predate
  them. Publication is held for the later approved release.

## Lupin v0.17.9 — pre-build source checks

- All 638 source tests pass in 68.186 seconds, with three platform/offscreen
  skips. Nine release/publisher script tests pass. The Korean reader, cache,
  body/header tracking and recorded-phrase evidence described below are retained.
- Normal release checksums, signed manifests and publishing plans contain only
  Windows Setup, Arch/Manjaro and Debian/Ubuntu native packages. Obsolete portable
  files are excluded from upload staging. A retired portable updater target gets
  a clear instruction to use Windows Setup. Legacy swap/archive checks remain
  available for historical compatibility; no portable binary is distributed.
- The README opening is revised, its screen-only sentence is bold and portable
  download instructions are removed. The approved demo GIFs remain source-only.
- The unpublished v0.17.8 draft is superseded; its source tag and local builds
  are retained. Public portable download assets have been removed as requested.
  Final rebuilt package checks, hashes and public signed-feed validation are
  recorded beside v0.17.9. The installed host package stays at v0.17.7 until the
  user chooses Download & install in the app.

## Lupin v0.17.8 — pre-build source checks

- All 637 source tests pass in 67.096 seconds with three platform/offscreen skips.
  The focused Korean reader/writer/event/layout suite passes 63 tests in 3.355
  seconds. New checks cover constrained CTC alternatives, complete invitation
  phrases, component geometry, exact-pixel cache invalidation/bounds, rescan
  priority and full-window fairness, speaker-verified movement, ambiguous and
  uniform rejection, padding-independent arrival identity, repeat groups and
  stable widget reuse.
- The recorded bubble's line crop reproduces the uncertain first syllable. Its
  model probabilities are approximately 0.483 for the first reading and 0.285
  for the correct alternative. The supported complete phrase resolves to
  “Please invite me to the bonus party,” marked as a possible OCR correction.
  The compressed recording is supporting OCR evidence, not an identical raw
  capture or a live acceptance test. Private frames stay outside packages/Git.
- A generated 24-bubble scene measures about 568 ms to its first result and
  0.3 ms to a verified known-source rescan result after warming models. The full
  rescan batch takes about 197 ms. These exclude capture, IPC and compositor
  presentation, and the synthetic font still produces a conservative partial
  reading for its different ambiguous syllable. No general half-second or
  translation-quality guarantee is claimed. Full-window detection continues
  after priority results; the local translation models remain unchanged.
- The README embeds the two approved GIFs and centers the four tabs. Hash-exact
  copies were delivered to the authorized Pixel 6a. Demo files under docs/media
  are excluded by the existing package documentation allowlist.
- This section records source evidence before packaging. Completed package
  transactions, artifact hashes and signed public-feed checks are supplied
  beside the builds. No host installation, live UI reload, capture-helper
  restart, game input/process access or desktop shortcut change is performed.
  The user installs this release through the app's updater. Native updater
  authentication/installation and physical Windows gameplay remain separate
  acceptance checks.

## Lupin v0.17.7 — pre-build source checks

- All 627 source tests pass in 66.513 seconds with three platform/offscreen skips. All 155 selected Windows update/UI/history/annotation/tray tests pass in the bundled runtime under isolated Wine in 46.231 seconds. Nine source release-script checks pass. No native Windows installer transaction or physical capture acceptance is claimed.
- A new regression reproduces a six-pixel card-width change and lost outgoing snapshot when the automatic scrollbar disappears. The fixed gutter makes it pass. Two-second retention, canonical identities through brief unknown reads, natural history retirement, native-title masking/verified source fallback, description-reference placement and current-offer separation are covered.
- Update tests include RFC 8032 known signatures, altered/unknown signatures, repository/platform/version/asset binding, duplicate metadata, fake conditional GitHub checks, no downgrades, cached-offer revalidation, cancellation, launch/timer behavior, deduplicated notices, failed-install receipts, a real child-pipe commit/EOF handshake, portable archive paths, native package identities and Linux/Windows capture handoff policy. No test executes a real installer, authenticates as root or sends game input.
- Chunked delta probes reconstruct all four existing 0.17.6 target archives from 0.17.5 with exact SHA-256 results. Portable ZIP: 425,375,939 bytes to 22,682,647 bytes, 1.747-second creation / 0.758-second apply, about 81 MiB peak RSS. Windows setup/Arch/DEB patches remain 98–100 percent of full size and are rejected by the usefulness threshold; their updater path uses full native downloads. All probes stay below 96 MiB peak RSS and their temporary payloads are removed. Actual Arch/DEB metadata queries are read-only and pass.
- An initial Windows QA invocation did not pass the offscreen variable through Wine, so test copies/helper windows appeared on the desktop and its screen-dependent fixture checks failed. That run was discarded. The test bootstrap now sets the variable inside Windows Python before QApplication; subsequent Linux/Wine UI/helper checks use distinct Xvfb displays with Wayland unset and software rendering. The successful final runs are isolated. A startup-timer test also waits for its event instead of assuming a 1,500 ms coarse timer always fires within 1,550 ms under concurrent load.
- Source documentation and release-signing preparation are included. The private key is stored outside the repository and only its public key ships. No new model/Python runtime dependency is added; Linux declares its normal polkit/OpenSSL prerequisites. This section records the source evidence before packaging. Final artifact hashes and package-transaction results are supplied separately beside the builds. No host installation, live app reload, source push, publication or visibility change is performed. Public signed-feed/native updater acceptance remains distinct from packaging checks. See docs/archive/patches/PATCH_0.17.7.md and docs/UPDATES.md.

## Lupin v0.17.6

- The final source suite passes 597 tests in 74.936 seconds, with three platform/offscreen skips. Twenty native Rust tests pass. GNU, static musl and Windows/Wine readers each pass 26 supplied/control image checks plus a five-frame simulated primary-marker-loss/recovery/pair-departure sequence. Untouched inventory screenshots resolve Emerald Staff and Green Bamboo Hat at valid source cells; covered cells explicitly reject. These are supplied/generated fixtures and isolated native execution, not live game acceptance.
- On-screen GUI cards retain one second of grace. Natural event-loop tests verify that history moves up after expiry without a locator/map change, including first retirement, existing history and reduced motion. Bottom-up layout measurement and showing cards after insertion remove stale empty canvas height. This retention never supplies overlay labels or verified offers. Asking-price captions now read “Last seen price”; their meaning/retention rules are unchanged.
- A verified shop description enters a GUI-only item focus and animates back to cached shop widgets when its body/title/source disappears. All actual shop observations remain active for history bookkeeping; label opacity, offered amounts and service demand are unchanged. Focused UI/motion/history tests pass 107 checks; nine final focus/snapshot checks include interrupted switching, self-label exclusions, inventory/search/watch precedence, reduced motion and a missing-to-available market reference without another OCR result. Exact focus identities join local snapshot-generation refresh; no individual API request is added.
- Native inventory association requires captured tabs/controls, a valid grid cell and a fitted adjoining framed description pair. One proven pair retains body geometry so transient marker loss cannot restore nearest-comparison selection. Genuine pair departure restores the ordinary single-item path. Repeated lost-header frames remain rejected within their bounded source scope, and out-of-frame pointers bypass source search safely. Python validates source/slot/name/frame guards against submitted and newest pixels, clears the short description bridge on rejection and expires a cell binding on pointer changes. Wider inventories, centered marker-free pairs and unproven placements remain outside this narrow override; no fuzzy pricing or game identity access is introduced.
- Stable visual character identity can refine a provisional display spelling only from fresh numerically accepted evidence. Cached/stale/rejected/paused reads cannot vote; correction preserves gains, rates, timer and numeric-update cadence. Same-key JSON history can refine, while legacy records without a proof key remain untouched and opaque identity keys stay out of CSV. Consistently wrong OCR still needs corroborating fresh evidence. The meso-overlay option now aligns to the tracking panel's right edge.
- Twenty-three focused Korean scan/pipeline/event tests pass, and the combined final chat/writer compatibility run passes 39 checks. Colored generic candidates alternate with bubbles under the existing worker budget. Source roles require structural/prefix/context evidence; a bounded same-event bubble/chat ledger prefers the bubble anchor, replaces verified fragments atomically and retains distinct speakers/repeats. Scan/finishing/restart states reject obsolete results. General recruiting templates fix the recorded complete phrase structures; separate private probes retain the raw local model's poor outputs rather than presenting template results as model quality. A synthetic colored chat/store scene emits both expected roles/results in 172 ms under current load; this excludes live capture/compositor latency and is not a speed guarantee.
- Forty-one translation geometry/paint/annotation/tracker checks pass. Content-sized cards preserve 13-pixel English and 11-pixel Korean, prefer a five-pixel source gap, avoid sources/other cards/occupied annotations where space permits and retain a stable side through modest movement. Unverified anchors freeze during linger. A synthetic crowded render is inspected; live crowded-scene and physical Windows capture acceptance remain separate. One broad pass caught a new percentage guard rejecting existing Korean 퍼센트/프로 writer forms; matching the shared numeric parser restores those explicit equivalents without dropping numeric, scale, currency or percentage-role checks. The final full-suite pass includes that correction.
- Both pinned local translation model bundles, runtime dependencies, vendor revision and full-market refresh policy are unchanged. No live app reload, new sharing chooser, capture-helper restart, game input/process access, host installation, source push or publication is performed. Private recordings, user data, model probes and diagnostic images remain excluded. This section records source/fixture evidence at staging time; completed package transactions, hashes and platform limits are supplied beside the local builds.


Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each pass all 597 installed application tests. Full-suite timings/skips: Windows 95.399 s / 8 skips; pacman 63.907 s / 4; Debian 58.131 s / 5; Ubuntu 59.223 s / 5. Windows completes the 0.17.5 running-app upgrade, offline OCR/overlay self-test, second-launch/minimize, running-app reinstall/removal and file/cache preservation in a 212.972-second harness. Wine deliberately skips unavailable native WebView2 preparation; physical Windows gameplay, current native WebView2 market refresh and compositor acceptance are not established by this patch's checks.
- Pacman, Debian and Ubuntu exercise the legacy 0.8.0 → 0.9.0 → 0.10.0 → 0.17.6 migration chain, current installation, file verification, removal and user-cache marker preservation. Transaction harness times are 84.864, 123.853 and 164.635 seconds respectively. Pacman verifies 6,401 files with none altered. Debian/Ubuntu also pass isolated X11 registration checks (nine tests, one Windows-only skip) and the native market helper's Korean Unicode self-test.
- Both stages match all 110 final application/resource files and 63 test/data files. Their readers match the final compiled musl/Windows targets; both pinned local translation bundles are retained and verified. Windows verifies all 2,166 staged manifest hashes and the exact 2,167-member ZIP allowlist. Private captures, diagnostic data, downloaded reference/image caches, user records and recordings are excluded.
- All four final SHA-256 checks pass in dist/SHA256SUMS-0.17.6.txt. Artifact sizes and hashes are recorded in docs/archive/patches/PATCH_0.17.6.md. The Windows installer is 408,892,403 bytes, about 21 KB above 0.17.5. No new dependency or model is added.
- The installed/running host copy and its sharing helper are not reloaded, installed over or signalled. The user can test the new live behavior later. No game input/process access, source push, GitHub release or itch.io upload is performed. Packaged documentation records staging-time source evidence; this completed report is supplied separately as dist/VERIFICATION-0.17.6.md. Final source commit and stage/artifact hashes are recorded in dist/BUILDINFO-0.17.6.json after the local commit.

## Lupin v0.17.5

- The complete source suite passes 534 tests in 49.477 seconds, with three platform/offscreen skips. Ten native Rust tests pass. Focused motion/history/UI tests cover the exact 499/500 ms boundary, early and cross-context replacement, same-page row omissions, real source changes, intermediate height/opacity, interrupted transitions, quote refresh during movement, scroll anchoring and reduced motion.
- Active-card retention is GUI-only: game annotations, service observations and offer verification still use current readings. Recent history has its own fixed canvas for header, rows and spacing. A bounded first-retirement probe measures combined heights of 132, 132, 130, 118, 106 and 104 pixels through the transition, removing the former initial header/gap jump. History has at most 100 unique session entries and only nearby rows are painted.
- Shop labels use verified page/item/list-local slot identities. Retained display amounts stay separate from current offers, expire after thirty seconds and require the original fresh compatible quote generation. Changed quotes, page/item evidence or unsafe guards invalidate that presentation. A single 200 ms opacity-release deadline spans a normal 150 ms delivery interval; repeated commands cannot postpone it indefinitely. Focused painted-row checks pass, but the original intermittent live-hover sequence was not reproduced as a complete live recording.
- Both untouched pricesmega screenshots now cold-locate and their marker-free retry crops resolve exactly to item IDs 1702046 and 1702048. Original title bounds remain available for panel validation. Explicit title-reader provenance preserves marker-free cyan names. Orange scrolled-title and centered cash-title controls retain their original direct-image recognition; no fuzzy matcher or per-item alias was added.
- Cold footer-gap recovery retains separate LV, caption, rim-endpoint, marker, frame and dark-body proofs. Scaled fixtures cover 1.25, 1.5 and 2 times size with both Nearest and Triangle resampling; missing-marker/frame/plain-box controls still reject. GNU, static musl and Windows readers each pass fourteen supplied/control fixture checks; Windows execution uses an isolated Xvfb/Wine prefix. Existing marker-free or adjacent-description cold-acquisition failures remain conservatively rejected. Private supplied images, simulations and diagnostics stay under ignored evidence and are excluded from packages.
- The tracking page explains both recent windows once with “Rates based on the last 5 minutes”. Normal overlay basis text is removed, bold EXP/MESO headings start beyond the plus gutter, and warmup/paused/held messages remain. Timers, accounting, rate windows and both local translation model bundles are unchanged. The 520 × 840 tracking layout was inspected offscreen; the source tracking and painted-overlay suites pass.
- This section records source and fixture evidence at staging time. Completed installer/package transactions, platform limits and final hashes are supplied beside the local builds. No new sharing session, game input, game-process access, host installation, source push or publication is part of these checks. Physical Windows gameplay and live compositor acceptance remain separate.
- The first pacman run found a scheduling-sensitive test baseline: it recorded 137 pixels before comparing against a finished 138-pixel height. The original animation clock was not recorded. A controlled replay at 194/220 ms reproduces that exact failure; natural repeated/prefix cases remain steady after settling. The test now explicitly completes its initial animation and asserts the settled height before exercising interruption. Its strict final height and stationary-content checks are unchanged. Forty focused repeats pass with bundled pacman Python/Qt, including twenty against the installed app with only the corrected test method supplied in memory. No watched-list product code was changed for this test correction.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each pass the final 534-test installed suite. installer: 8 platform skips, 127.7 seconds; pacman: 4 platform skips, 120.477 seconds; debian: 5 platform skips, 101.119 seconds; ubuntu: 5 platform skips, 95.625 seconds. Linux package install/check/remove and cache retention pass. Debian/Ubuntu additionally pass isolated X11 hotkey and native market-helper checks. Windows passes per-user installation, v0.17.4 upgrade, offline OCR/overlay, second launch, running-app upgrade/removal and cache retention.

- Final stages match all 108 application/resource files and 58 test/data files. Both packaged readers match the verified compiled targets; both pinned local model bundles are included. Private screenshots, diagnostics, caches and user records are excluded. All four artifact SHA-256 checks pass in dist/SHA256SUMS-0.17.5.txt. Artifact sizes and hashes are recorded in docs/archive/patches/PATCH_0.17.5.md.

- The original live intermittent shop-hover sequence was not captured as a full regression recording for this patch. Screenshot replays, native Wine execution and painted/offscreen geometry checks do not establish physical Windows gameplay or live compositor acceptance. No sharing chooser was opened or capture helper restarted, and no game input/process access was used. Host installation, pushes and uploads remain separate and were not performed.

- Packaged documentation records staging-time evidence. This completed record is supplied separately as dist/VERIFICATION-0.17.5.md, including the clarification that 194/220 ms is a controlled replay rather than a recorded clock from the initial failure.

## Lupin v0.17.4

- The full source suite passes all 503 tests with three platform/offscreen skips. All 72 focused tracking/identity/layout checks pass; final proof-bound validation also passes. Captured name masks remain bound to one character across injected Z/2 OCR spellings, while different name pixels retain separate keys. Real public HUD samples verify known-name continuity across UI/raster scales. The source reader supplies proofs from the submitted frame used for native recognition, not a newer capture. No native reader/vendor/model change is required.
- Map-history boundaries retain EXP events and pace time while watch totals and meso recent buckets continue independently. Tests retain pace/gains/last pickup across maps and pause/resume, then require fresh warmup on Stop/Start. Meso rate buckets expire after five active minutes without reducing session gain and remain bounded. Native IPC, reference identity/cache checks and cross-client paused-session checks still pass.
- Cards narrow to 200 logical pixels before the above-HUD fallback; generated 200/220/236-pixel lanes preserve HUD guards, and real painted overlays still preserve native location at four UI/window scales. Timers retain one-second updates while changing gains/rates/ETA remain on two-second snapshots. Larger percent text, plus-signed meso figures, middle-dot ETA, last-pickup footer, paused-header behavior, fitted badge and price-chip spacing are rendered locally.
- UI handoffs preserve sharing helper 1984295 and its start time. The previous session is saved before reloading. An initial preview covered the game's caption/status area and was left stopped; the check resumes after minimizing only Lupin's own panel. Preview 2083546 binds the visible character and runs a bounded live test, including a short own-UI pause/resume. It does not send game input. The pickup log is obscured by the open shop, so current real meso pickups are not claimed verified.
- Source/staging checks and final artifact hashes are completed beside the builds. Private captures, diagnostics, settings and caches are excluded. Both translation model bundles and native readers are unchanged. No push or publication is authorized; physical Windows gameplay remains separate from Wine/package checks.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each pass the 503-test installed suite, with eight/four/five/five platform skips. The final runs take 83.485/54.838/51.852/48.235 seconds respectively. Windows per-user installation, offline OCR/overlay, second launch, running-app upgrade/removal and cache preservation pass. Linux package transactions, file checks and removal pass; Debian/Ubuntu also pass isolated X11 and native market-helper checks. No test starts game capture or sends game input.
- A Windows test-only QTest wait loop twice reaches its three-second deadline without scheduling the Python reference worker. The same worker completes in about 68 ms with explicit Python yielding. Adding a one-millisecond scheduling yield while pumping Qt fixes the focused test and the full installed suite without changing production refresh code. Final artifacts include this test correction.
- The bounded live Linux trial records 84 EXP results from one captured identity/run. Pace becomes ready at 31 elapsed seconds, after about 31 clear seconds. Eleven paused samples retain the clock, gains, rates and ETA; Resume keeps the ready window, and running clocks advance in one-second steps. Real pickup arrivals remain unverified because the shop covers their log. A separate replay uses real name pixels with injected Z/2 OCR spellings and retains one run plus 1,534 EXP / 1.6% gain; it is not a live reproduction of the original spelling flip.
- The final narrow-window layout reserves a full measured status-row height above the LV guard when using the above-HUD fallback, also clearing the chat/input strip. All 27 final layout/tracking checks pass after that spacing change. The usual left-corner placement is unchanged.
- All four final SHA-256 checks pass in dist/SHA256SUMS-0.17.4.txt. Both stages match all 108 application/resource files and 53 test files. Packaged readers match their unchanged compiled targets, and both pinned translation bundles remain included. The Windows installer is 408,845,113 bytes; complete sizes/hashes are in docs/archive/patches/PATCH_0.17.4.md. Private captures, diagnostics and user data are excluded.
- A final normal source preview, 2117207, replaces the bounded QA launcher after backing up settings/history and saving its session. Tracking starts stopped. Only Lupin's own panel is minimized to avoid covering the game's caption; helper 1984295 retains start time 18497686 and the existing share. Packaged documentation records staging-time checks; this completed report is also supplied separately as dist/VERIFICATION-0.17.4.md. Permanent host installation remains deferred. No source push, GitHub release or itch.io upload occurred. Native Windows gameplay and real meso-pickup acceptance remain separate live checks.

## Lupin v0.17.3

- All 486 source tests pass with three platform/offscreen skips; all 45 focused tracking checks pass. The earlier implementation fails the new initial-misread/recovery tests. Coverage includes mutually compatible changing numerical evidence, duplicate and unchanged rejection, occasional compatible observations that formerly retained a wrong total, preserved confirmed gains, context boundaries, differentiated waiting states and explicit warmup/rolling-window labels.
- Both cards use a large rolling gain beside two smaller rate lines, bold headings, aligned percent/16-pixel coin units, dedicated timers and an ETA footer. The 114-pixel stack occupies the same verified empty left corner. Actual painted overlays preserve the native game locator at four UI/window scales; exceptional 15-digit totals fit without overlapping their units, clocks or rate column.
- A fresh live Linux start uses the existing helper 1984295 without changing its start time. The previous session is saved in local history. The new preview is 1998973. EXP samples are accepted immediately and a pace appears after about 31 clear seconds; the stationary character correctly produces zero rates and no positive-gain ETA. Private bounded diagnostics/captures are excluded from staging. The earlier transient outage was not caught and its original cause is not claimed proven. Numerical recovery and positive ETA are covered separately by tests.
- OCR binaries, pinned vendor source and both verified translation models are unchanged. No game input, process access, memory/file/packet inspection or hook is used. Post-build installed checks and artifact hashes are supplied beside the final builds. No upload/publication is authorized.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 pass all 486 installed application tests, with eight/four/five/five platform skips. Per-user Windows installation, offline OCR/overlay, second launch, running-app upgrade/removal and cache retention pass. Linux package transactions, file checks and cache preservation pass; Debian/Ubuntu also pass isolated X11 and native market-helper checks. These are separate from physical Windows gameplay, which was not tested for this patch.
- The bounded live trial retains 93 of 93 accepted EXP samples over about 143 tracked seconds. First response arrives about 2.34 seconds after capture; the first numerical rate exists at 31 clear seconds and displays by about 32.8 seconds. Median capture-to-feed latency is about 314 ms under the concurrent desktop load. A later real frame at 5:52 shows Last 5 min beside the continuing session timer; native pixel detection still finds the exact original game area and reads 52,489 EXP / 54.85%. No missed reading is reproduced in this trial.
- All four artifact SHA-256 checks pass in dist/SHA256SUMS-0.17.3.txt. Both staged trees match all 107 final application/resource files. Model validation and reader hash checks pass without changes. The Windows installer is 408,838,802 bytes. Private diagnostics, screenshots, caches and user data are excluded.
- Packaged documentation records staging-time evidence. This completed record is supplied separately as dist/VERIFICATION-0.17.3.md. Source preview 1998973 and sharing helper 1984295 remain live; the helper's start time is unchanged. The host package is not replaced automatically. No source push, GitHub release or itch.io upload occurred.

## Lupin v0.17.2

- The 478-test source suite passes with three platform/offscreen skips. All 49 focused follow-up checks pass after the final alignment/cadence refinements. New coverage includes 66-pixel corner geometry, logical/capture scaling, large totals/aligned units, shared two-second EXP/meso GUI/overlay numbers, the complete map header beside a visible character/level, a long paused ETA, cross-character pause/return, persistent history rows and changed-price-only animation.
- The current shared display shows the former pair occupying about 174 pixels above the HUD. The revised pair uses two 32-pixel cards plus a two-pixel gap, entirely left of the status panel on the observed 1366-pixel game. Real painted cards preserve native game-area detection across four window/UI-scale fixtures; no locator check was weakened. Numeric totals align beside a shared unit column, tested through 15-digit meso totals without geometry overlap. The coin reuses the existing SVG at 12 pixels, with no new model/image download.
- A paused A → B → A test retains the same run, map, totals, timer, EXP/pickup pause flags and history. Another identity hides only tracking annotations and disables Resume; two fresh original-name readings restore the paused cards. A separate test holds the last displayed rate/ETA through more than ten minutes of simulated pause. Underlying readers still sample independently of the two-second display snapshot.
- A private NPC sell-list capture first produces an empty right-hand table and suppresses generic hover in the former context. Replaying through the updated Python reader clears that context and recognizes Green Bamboo Hat on the next full-frame hover read. The unchanged native reader also reads the item independently. A generated IPC check covers the empty-table/request transition. No item-name exception, game access or per-item price request was added.
- UI handoffs retain sharing helper 1891072 with its PID/start time unchanged. The latest preview is 1946714. Settings and history were backed up before the reload; the paused session was saved and tracking begins stopped afterward. A fresh 1920 x 1080 frame arrived through the existing share. The user deferred live layout/NPC/pause follow-up checks; these remain separate from the replay and fixture evidence. Uploads remain on hold.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each pass all 478 installed application tests, with eight/four/five/five platform skips. Windows also passes per-user install, offline OCR/overlay, second launch, running-app upgrade/removal and cache retention. Linux package transactions, file checks and cache preservation pass; Debian/Ubuntu include isolated X11 and native market-helper checks. These checks never start game capture or send game input.
- All four final artifacts have verified SHA-256 checksums in dist/SHA256SUMS-0.17.2.txt. Both staging trees match all 107 final application/resource files. The readers match their unchanged compiled platform targets, and both model manifests are retained. Private screenshots, caches and user data are excluded. The Windows installer is 408,835,645 bytes.
- Packaged verification describes staging-time evidence. This completed record is supplied separately as dist/VERIFICATION-0.17.2.md. Permanent host installation is deferred to the package command; physical Windows gameplay remains untested for this patch. No source push, GitHub release or itch.io upload occurred.

## Lupin v0.17.1

- The final source suite passes 471 tests with three platform/offscreen skips. New checks exercise actual annotation pixels through native game-area detection at four window/UI-scale combinations, independent visibility settings, map-header rendering, native description validation and stale annotation-occlusion reset. Switching away from Both also clears the extra raw-EXP line in the reused compact card.
- Painting the former 132-pixel tracker reproduces loss of the LV/HUD anchor. Compact vertical cards reserve that anchor and preserve detection through repeated frames. The native locator and its strict guard validation are unchanged. These are public/generated fixtures and a local render over a captured frame, not live gameplay acceptance.
- An 18-second recording from the existing approved share reproduces the user's cyclic shop dimming. Replaying nine sampled frames accepts the bright shop pane as a description before the fix and rejects it afterward. Recognized borders now require a dark native interior, with our own annotation rectangles excluded from the evidence. Public real tooltips, warm translucent/comparison descriptions and partially covered panels retain their geometry checks. The nearby character's sole responsibility is not established.
- The complete Tree Dungeon name was present in tracking data and native OCR; the narrow right-aligned header clipped its left edge. The header now omits a redundant street and elides at the right, keeping full data and hover text. A rendered regression verifies the actual paint direction.
- UI handoffs reuse sharing helper 1807381 with its PID/start time unchanged, including final source preview 1871907. A fresh 1920 x 1080 frame was delivered without a new sharing chooser. The user subsequently closed Lupin, confirmed that closure and deferred testing the updated shop/tracking behavior. The app was left closed; live acceptance remains pending. No game input or game-process access is used. Uploads remain on hold.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each pass all 471 installed application tests, with eight/four/five/five platform skips. Installation, offline OCR/overlay, upgrade/removal where supported, file checks and user-cache preservation pass. Debian/Ubuntu also pass isolated X11 and native market-helper checks. No check starts game capture or sends game input.
- The initial Windows full-suite attempt exceeded its 120-second harness deadline without retaining the last test name. The final verbose run passes in 98.844 seconds; no individual failure is reproduced. The suite now has a separate 300-second harness deadline while per-test/transaction bounds remain. This is Wine evidence, not physical Windows gameplay acceptance.
- All four artifacts have verified SHA-256 checksums in dist/SHA256SUMS-0.17.1.txt. Both staging trees match all 107 final application/resource files, and their readers match the unchanged compiled platform targets. Both verified translation bundles are retained. No private evidence, downloaded image/database caches or user settings ship. The Windows installer is 408,829,051 bytes.
- Packaged verification records the source evidence available at staging time. This completed post-build record is also supplied separately as dist/VERIFICATION-0.17.1.md. No source push, GitHub release or itch.io upload has occurred; permanent host installation is deferred.

## Lupin v0.17.0

- The source suite passes 461 tests with three platform/offscreen skips; both additional sizing/pause regressions pass in a 20-test targeted run. Native Rust parser/price/title checks pass. New tests cover pickup arrival confirmation, repeated equal amounts, continuously arriving lines, fading/scrolling, context loss, independent EXP/pickup replies, old asking-price retention, exact shop/box identities and cache behavior, popup Enter/late-copy behavior and Escape cancellation. Final packaged test counts are recorded after building.
- Native OCR reads synthetic outlined pickup messages at 12/14/16 pixels and retains repeated equal amounts as separate rows. Unchanged line masks reuse recognition. This proves the fixture pipeline, not real-game font/occlusion/pet-burst accuracy. The user has been invited to expose actual pickup messages; that acceptance remains pending. Meso totals count visible pickups and can miss obscured/fast bursts. Legacy saved wallet runs retain their basis.
- The generic tooltip reader passes descriptions placed on both sides of a synthetic trade-sized panel using public tooltip pixels. Actual live trades remain untested. The pinned Minerva checkout is unchanged; the removed wallet reader is replaced only in our own bounded pixel bridge. No game process, files, memory, packets or input are accessed.
- Production widgets were rendered at 520 x 840 and 460 x 840 with sample tracking/price values and a read-only snapshot of public references. Normal tracking, selected item and Translation pages have no page scroll range. Sources/history lists scroll independently when populated. Title width, compact level badge, rate/coin alignment, right-aligned timing values, lifted Overview/Sources and separate bottom-left overlays were inspected. These are isolated renders, not screenshots of live game acceptance.
- Named NPC import matched 599 exact item/NPC rows across 31 NPCs on the public page; Stolen Fence resolves to Silver's published 2,000-meso NPC purchase entry. Reward-box parsing finds the two reported boxes on Green Bamboo Hat. Source identities remain verified separately, and NPC costs never become market prices. All 44 existing raw Other-target scroll records normalize through a matching ID family/name while their original payloads remain unchanged.
- New defaults are screen-relative logical geometry (27.0833% x 77.7778%, equivalent to 520 x 840 at 1920 x 1080), clamped to the work area/minimum width. Existing custom sizes migrate and manual resizing persists. Both local translation models and their allowlists are retained. All uploads remain on hold.

Post-build checks:

- Windows/Wine, pacman, Debian 12 and Ubuntu 22.04 each run all 463 application tests, with eight/four/five/five platform skips respectively. Installation, offline OCR/overlay, running-app upgrade/removal where supported, file checks and user-cache preservation pass. Debian/Ubuntu also pass isolated X11 and native market-helper self-tests. These checks never start screen sharing or send game input.
- All four artifacts have verified SHA-256 checksums. Both staging trees match all 107 current application/resource files byte for byte; the package readers match the newly compiled musl/Windows targets. No private evidence, downloaded item/database caches or user settings ship. Both translation model bundles remain intact. The Windows installer is 408,829,686 bytes.
- Linux preview 1709184 reconnects through the original sharing helper 1622436. Its log is clean and a current 1920 x 1080 frame is delivered without a new sharing chooser. No Classic World window is visible on that shared display during this check, so pickup/pet-burst accuracy and live trade acceptance remain pending. Permanent installation remains deferred to the user's package command. Physical Windows game capture/paste are not established by Wine.
- Reproducing Resume with an existing session keeps the reading panel at 102 pixels and the tab origin at 224 pixels in both states. Production-render checks also catch and correct title sizing and keep the level badge close to the name. These are isolated widget checks, distinct from live acceptance.
- Staging-time verification ships inside the artifacts; this post-build record is supplied separately as dist/VERIFICATION-0.17.0.md. No upload or source push has occurred.

## Lupin v0.16.0

- Source checks pass 449 tests with three platform/offscreen skips. New coverage includes released-content evidence, map/quest identity and availability, separate reward pools, source/back navigation across tabs, bounded session history, visible-only imagery, projection verification and stable price-card geometry. Seven publisher tests remain separate and never publish.
- The native reader's three Rust unit tests and 13 real OCR fixture tests pass, including orange/yellow centered multiline item links low on the screen and away from the cursor. Marker-based warm/gold titles, native-frame/occluder rejection, selected shop rows and ordinary names/prices retain their checks. This is fixture validation, not acceptance of a newly observed failing live smega.
- The checked public indexes expose 1,742 source-confirmed items before dated market circulation evidence, 70 ordinary monsters, 332 maps and 332 quests. Raw files include 343 quest records and 301 NPCs. Exact IDs/names, allowed chain decorations and known unavailable/developer exclusions govern browsing; raw client presence does not establish availability. This remains a conservative sourced subset, not an official exhaustive release ledger.
- Item cards share a compact price column and sliding Overview/Sources panel. Normal status no longer repeats the report-period line; sales counts retain their actual window. Equipment separates requirements and stats. Named quest sources and reward/requirement thumbnails navigate internally, with Back restoring the original tab/subpage. Market reports is removed from item cards; quest currency/EXP totals sit beside their units. Private renders fit 509 x 829 and 460 pixels wide; saved user sizes remain respected.
- A refresh-message appearance reproduced a 21-pixel layout shift. Per-card progress is removed and selected-card geometry is retained through quote updates. Session history stores no frames or persistent file: 100 exact items maximum, one native painted row per item, thumbnails on the left and larger rolling prices on the right. Expired references are muted; history does not issue market requests.
- Maps retain minimaps, symbols, linked monsters and connections. Optional spawn markers require canonical portal anchors, matching native content hashes and matching terrain/palette projection. Both checked real examples failed projection verification, so their dots stay hidden. A generated aligned-map case passes and a shifted map fails. This avoids claiming that full-render coordinates always fit a minimap. Counts remain exported spawn points rather than live population or timing.
- Reference refresh checks seven file hashes and downloads only changed/missing files, including when upgrading a cache whose manifest was saved before NPCs/quests were used. Images stay outside installers with four-request, eight-MiB/128-image and 64-MiB/1,024-file limits. One selected monster animation uses native timing and pauses while hidden/minimized or under Reduce motion. The selected-map worker is cancellable, caches failures and retains matching last-good geometry after network errors; any native decode is limited to eight million pixels and is not retained.
- The pinned Minerva revision and both translation model bundles remain unchanged. The local Linux reader and packaged Linux/Windows targets were rebuilt from our own updated reader source. Eleven Lupin-only design screenshots, clearly labeled with sample prices, were transferred to the Pixel 6a and SHA-256 verified. The user accepted the layout subject to the final button/reward/history refinements.
- Builds and a local commit are now authorized. Package transaction checks and final artifact hashes are recorded after building. Uploads remain on hold. Native Windows game capture for this patch is not established by Wine/offscreen checks.

Post-build checks:

- Windows/Wine runs 449 tests (eight platform skips) and passes per-user installation, offline OCR/overlay, second launch, running-app upgrade/removal and cache preservation. Arch/pacman runs 449 tests (four skips), complete transactions and file checks. Debian 12 and Ubuntu 22.04 each run 449 tests (five skips), isolated X11 checks, package checksums and removal. Seven publisher tests pass without uploading.
- All four artifacts have verified SHA-256 checksums. Both staged application trees match the final Python/resources, and their readers match the newly compiled platform targets. The Windows installer is 408,800,043 bytes. No cached datasets, downloaded pictures or private evidence are included.
- Live Linux source preview 1374391 retains the existing capture helper 786039. It loads NPC/quest data and release-index schema 2 with no logged UI errors. No new sharing picker or game input was used. Permanent host installation is deferred to the install command. Native Windows live-game acceptance remains distinct from Wine/package checks.
- The final history, equipment, item Sources and quest reward screenshots replaced their earlier copies on the Pixel 6a, with transferred hashes verified. Packaged documentation records staging-time source evidence; this post-build section is also supplied as dist/VERIFICATION-0.16.0.md.

## Lupin v0.15.0

- Database is the fourth tab, with local item/monster/skill search, category/job filters, linked details, maps, drops and skill ranks. Exact-ID market/watch controls reuse the current snapshot without individual price requests. Source records, empty-result/error caches and downloaded images stay in per-user storage outside packages.
- The 37 focused reference/integration checks pass. They cover atomic hash/world/shape/identity validation, changed-file refresh, cancellation rollback, exact drop joins, daily/error caches, independent provider identities, unknown rates, retained search rows, rank layout, image limits, native-timed/pauseable animation and browsing without capture or price requests. The full source suite passes 406 tests with three platform/offscreen skips.
- Real public-data downloads validate 5,164 named items (regular and cash), 117 monsters and 99 skills. The dated Wiki table has 158 exact matching observations. Independently validated Nia reports expand Green Mushroom to 32 combined relationships and link Pan Lid back to it. Community votes remain separate from percentages. These are partial reported tables, not authoritative server probabilities.
- Current published numeric skill tables were cross-checked against Bubbling and mechanics against NiaMeowDB. Arrow Bomb displays its linked explosion, not the zero-damage delivery arrow. Identified stale Rush/Power Knockback English strings use guarded numeric presentation, with no interpolation and unchanged raw records. The evidence and remaining source-versus-live-combat distinction are in docs/DATABASE_SOURCES.md.
- Rendered 460- and 509-pixel panels fit all four main tabs and keep horizontal detail scrolling off. A real Green Mushroom WebP decodes four frames and plays at native speed; hidden/clipped/minimized or reduced-motion views pause animation. Reference downloads use at most two connections, one selected movie and bounded memory/disk caches.
- Post-build installed checks pass: Windows/Wine runs all 406 tests (eight platform skips) plus per-user installation, second launch, running-app upgrade/removal and cache retention. Arch/pacman runs 406 tests (four skips) and complete package transactions/file checks; Debian 12 and Ubuntu 22.04 each run 406 tests (five skips), isolated X11 shortcut checks, package checksums and removal. Seven publisher tests pass without publishing. Each skip is platform or headless-context related.
- The live Linux v0.15.0 preview downloads the reference generation without a core/drop error and renders the real selected monster animation. UI handoff retains capture helper 786039; the actual normal window retains the user's 509 × 835 preference. No new sharing picker, game input or process access is used.
- All four artifacts have verified SHA-256 checksums. The Windows installer grows by 27,208 bytes over v0.14.3. OCR/Rust binaries match their existing compiled-target hashes; the pinned vendor revision and both translation models are unchanged. This post-build report is also supplied separately as dist/VERIFICATION-0.15.0.md; packaged documentation describes the source checks available at staging time.
- Native Windows v0.15.0 game capture remains untested; Wine/offscreen tests do not establish it. The permanent host package remains v0.13.2 until the supplied pacman command is run. Uploads remain on hold.

## Lupin v0.14.3

- The 369-test source suite passes with three platform/offscreen skips using the bundled runtime. Public/generated regressions cover warm translucent headers, colored title ink, bright foreign occluders, absent frame evidence, centered multiline titles with no marker, separate comparison panels, exact equipment upgrade suffixes and hour-timer layout. The vendor revision and both model bundles are unchanged.
- Replaying three private captures recognizes Fairy Wand (+3), Axe Pole Arm and Pumpkin Hat on the first read. Ordinary title reads took about 60–100 ms in the dated local sample, with a 73 ms warm median; these reader-only measurements do not promise end-to-end latency. The user confirmed most linked descriptions now work promptly, then supplied the centered Ink-and-Wash case.
- Ink-and-Wash Painting Name Tag Ring uses a centered two-line title with no cyan bullet. A structurally verified frame/header reader now reads its exact full name and retains the final g descender. Its captured frame took about 102 ms cold and 19–22 ms with the exact-header cache. The GUI accepts the independently validated full panel; no name-specific guess was added. Private captures remain excluded from source/packages.
- The timer and controls share the row above both EXP and MESO, with the larger timer on the left. Hours appear as 1h 00m 00s. Rendered 460- and 509-pixel layouts fit without scrolling and retain button positions across the hour boundary. Prices-page item additions/removals use the shared content transition; numeric updates retain their cards. Sampled transition frames retain exact outgoing pixels and settle cleanly to the ready panel.
- Overlay references show latest-sale ages rather than repeating cache ages; explicit expiry, refresh and report-age warnings remain. Their new regression separates the observed-sale time from the snapshot check time.
- GNU/Linux, musl and Windows readers build successfully. Windows/Wine installed checks pass all 369 tests with eight platform skips, plus per-user installation, running-app upgrade/removal and cache retention. Arch/pacman, Debian 12 and Ubuntu 22.04 installed checks and transactions pass. Seven publisher tests pass without publishing. All four artifacts have verified checksums; both translation models retain their pinned hashes.
- The live Linux preview preserves capture helper 786039 through both UI handoffs. Native Windows installation remains v0.14.1; the new patch's physical Windows game capture is untested. Uploads remain on hold.

## Lupin v0.14.2

- The 362-test source suite passes with three platform/offscreen skips; both Rust unit checks pass. A fresh image from the preserved live sharing session confirms that the orange Skull Beanie now has its FM 40,000 reference and +67 percent comparison alongside all other listings.
- The existing shared capture showed the orange Skull Beanie listing omitted from the raw reader output. Its fill was darker than the pinned reader's selected palette, independently of the normal bands' brightness. A bounded background adjustment recovers all six actual listings, including 1 for 66,666, without changing the other names or amounts. Private captures stay outside source and packages.
- The primary OCR engine is reused; only recognized selected-background pixels inside a verified shop band are adjusted in a copy. Glyphs, separator rules and foreign/occluding pixels remain intact, and the original strict name/price reading still decides the result. Up to eight pixel-keyed results are cached; list, amount, position and occluder changes invalidate reuse. No previous listing amount is assumed.
- Public fixtures generate darker selected bands in the first, middle and final slots and pass cold-reader checks. Another same-process check changes the amount, then covers its digits, proving the cached price changes and is not reused for covered text. The focused reader/UI/tracking suite passes 85 checks.
- Replaying the saved full-display frame took about 516 ms initially and 54/38 ms for subsequent same-frame reads in one process. These are dated local samples, not end-to-end or cross-machine guarantees. The vendor/model remain unchanged.
- The existing rolling tracking timer is moved into a restrained, borderless row above EXP and MESO. A rendered 509 × 829 panel has no vertical overflow; existing rate-column and timer/accounting checks pass.
- GNU/Linux, musl and Windows readers build successfully. The Windows binary also recovers all six listings from the same private frame under Wine. Installed Windows/Wine checks pass 362 tests with eight platform skips, plus install/upgrade/removal and cache retention. Arch, Debian 12 and Ubuntu 22.04 package transactions, installed tests and file checks pass; seven publisher tests pass without publishing. Both model bundles retain their verified hashes.
- The live Linux preview retains the approved capture helper. The v0.14.2 installer is on the Windows test VM desktop; that VM's installed application remains v0.14.1. Native Windows v0.14.2 game capture is a separate acceptance check. Uploads remain on hold.

## Lupin v0.14.1

- The 360-test source suite passes with three platform/offscreen skips. The user confirmed the new watched-selection transition and collapsed spacing in the live Linux preview. Tabs now use the approved plain-label style with the filled active background.
- Reproduced the watched-selection layout retaining unused vertical space and an empty summary line. Search controls now stay separate from one shared content area. Selected-item and ready cards use the same top edge; the gap below the watched panel remains eight pixels throughout sampled collapse frames.
- A 150 ms fade through the background replaces the outgoing content before showing the incoming text. Rapid select/deselect, collapse and reduced-motion checks pass without the old height animation or overlapping text layers. Private rendered frames stay excluded from packages.
- New market generations refresh retained item references and the selected card even while screen reading is paused. An integration check applies changed and withdrawn references to the actual PriceService and verifies selected/watched/paused-shop values without any item-network request.
- Windows/Wine installation, upgrade/removal, cache retention and the installed 360-test suite pass (eight platform skips). Arch/pacman, Debian 12 and Ubuntu 22.04 install/test/file-check/removal transactions pass. Seven publisher tests pass without publishing. Both local model bundles retain their verified hashes.
- The ordinary native Windows 11 setup wizard upgrades v0.14.0 to v0.14.1, closes the prior app and launches the installed version. Its GUI has plain tab labels and compact ready-panel spacing. A fresh post-upgrade generation contains 1,918 items and 1,355 prices, confirmed by read-only cache inspection; search displays the market reference normally. Linux UI handoffs retain the same approved capture helper. Uploads remain on hold.

## Lupin v0.14.0

- The 358-test source suite passes with three platform/offscreen skips. New checks cover exact-ID stars, retained card identity when hover items appear, unique clipped-name/font variants, separate startup retries/backoff, bounded diagnostic retention, strict row-pixel restoration, remote item-description recognition and game-bounded static labels. All use generated/public fixtures; no test drives the game.
- Replaying the user's local recording through the new pixel reader retains the same game bounds before, during and after the tall Kitty Chat Ring description. The description covers the footer rim; the cached span now requires independently verified LV/caption anchors. Caption comparison also tolerates mild recorded colour variation. Private recording/crops remain excluded from builds.
- The current catalog resolves `Ink-and-Wash Painting N...`, initial I/l variants and the tested g/q/ellipsis punctuation variants to 1112223. The shorter `Ink-and-Wash...` remains ambiguous. The exact reported live reading was unavailable, so that individual case still needs a live check.
- Offscreen renders verify underlined main/translation tabs, inline watch controls and the requested 509 × 829 size. The default tracking page has no vertical overflow. Watched rows are mouse-tracked and expansion clips fixed content rather than repeatedly reflowing it.
- The user's motion follow-up was reproduced as up to eight pixels of transient vertical displacement while parent layouts lagged behind the animated height. Synchronous ancestor layout settlement keeps the contents' top edge fixed across sampled expansion/collapse frames; the failed snapshot-only workaround was removed. Search refinements retain matching row objects/icons and do not restart the reveal animation for unchanged results. The Linux preview was handed over with the same persistent capture helper.
- The earlier Windows market warning did not reproduce: an independent native fetch succeeded in 6.068 seconds, and the actual `SnapshotFetcher` with the existing profile succeeded in 2.287 seconds. Its original reason was not retained, so overload/timeout is unconfirmed. The new build distinguishes timeout/network/runtime/initialization failures and preserves bounded stage/error codes. It permits one 15-second transient startup retry before normal backoff, retaining last-good prices throughout. No per-item market calls were added.
- Both local translation models and dependency manifests are unchanged. Linux musl and Windows readers, and the Windows WebView2 helper, rebuild successfully. A public-fixture description placed beyond the real pointer's search area is recognized through pixel analysis; a live super-megaphone description remains a manual acceptance check.
- The v0.14.0 installer completed through the ordinary Windows 11 desktop wizard, including destination confirmation, desktop-shortcut selection and Launch Lupin. The installed GUI fetched a fresh Classic World generation containing 1,917 items and 1,355 prices without the earlier warning; a Work Gloves search showed its thumbnail, 1,899 reference and 569 reports. Closing the app with its title-bar button and reopening its desktop shortcut produced another fresh generation, confirmed by a newer cache check time. Cache inspection was read-only and did not initiate either fetch. The original intermittent warning's cause remains unconfirmed.
- Leaving that Windows app open also produced a later automatic generation containing 1,918 items and 1,355 prices at the selected 15-minute interval. The cache check time advanced without a manual refresh; inspection again used read-only SQLite access.
- The packaged Windows/Wine suite passes 358 tests with eight platform skips; install, running-app upgrade/removal and cache retention pass. Arch/pacman, Debian 12 and Ubuntu 22.04 package install/test/file-check/removal transactions pass. Seven publisher tests pass without uploading. Checksums cover the Windows installer/ZIP and both Linux packages.
- The native Windows VM already included WebView2; its missing-runtime bootstrapper branch and physical-Windows/mixed-DPI game capture remain separate acceptance checks. No game is installed in this clean test VM. Uploads remain on hold.

## Lupin v0.13.3 Windows installer follow-up

- The unmodified v0.13.2 installer completed on a clean Windows 11 linked clone under a normal user, without a registered system Visual C++ runtime. Setup returned 0, registered the correct version/path, created the desktop shortcut and required no reboot. The recorded completed transaction took about 82 seconds. Its installed OCR/overlay/media/certificate checks and native WebView2 local-page check passed; the regular desktop shortcut opened the actual application.
- That clean environment exposed the outgoing translation worker's missing C++ DLL search path. Its original standalone worker exited 1 before readiness. The corrected worker reuses the DLLs already included with PySide6 and reached readiness/exit 0 without installing system runtimes or copying additional DLLs. The incoming Korean worker also reached readiness/exit 0. These were background-only model checks with no clipboard, desktop input or game access.
- Cold model loading in that busy VM took approximately 40 seconds for the writer and 32 seconds for the reader. Writer startup now permits 60 seconds, separately from the unchanged 12-second inference deadline. Those observations are not performance guarantees.
- The v0.13.3 upgrade was completed through the normal interactive Windows installer, including its existing-folder confirmation and completion page. The desktop shortcut then opened the installed GUI. This launch displayed a market-refresh warning and retained saved references; it does not establish a successful fresh fetch. The test VM remains visible for manual testing. The 347-test source suite passes with three skips; the packaged Wine suite passes with eight skips and its install/upgrade/removal transactions pass.
- The clean snapshot already included WebView2. Its missing-runtime bootstrapper branch remains a separate acceptance boundary. Uploads remain on hold.

## Lupin v0.13.2

- The 346-test source suite passes with three platform/offscreen skips, and seven publisher tests pass without uploading. Native helper tests exercise local HTML/Korean Unicode; process tests cover UTF-8 chunks, malformed/oversized output, deadlines, cancelled/late output, restart after failed startup, coalescing and shutdown. Snapshot tests also exclude unverified source aliases without blocking exact items, while preserving strict malformed/duplicate/world validation and last-good generations.
- Linux's independent WebKitGTK helper fetched and validated 1,917 rows/1,333 prices in 2.322 seconds. Windows' production WebView2 helper fetched the live Classic World document; after excluding one newly present listing/catalog-ID alias, 1,917 rows/1,342 prices passed validation. A warm Windows measurement inside the VM took 2.256 seconds. Early cold VM attempts reached the deadline; saved data is retained on failure. These are samples under variable load, not latency guarantees.
- Native Windows local-page tests verify Unicode and actual renderer initialization. An independent job owned by the test tracked seven helper/renderer processes on normal completion and three during forced cancellation; both returned to zero without global process discovery or termination. The shipped helper's private kill-on-close job contains only itself and its descendants. The Microsoft loader and setup bootstrapper both have Valid Authenticode signatures from Microsoft Corporation, in addition to pinned download hashes.
- Browser discovery, DevTools sockets and the old snapshot_browser module are removed. The helper uses system WebKitGTK/GTK on Linux and a shared production WebView2 runtime on Windows. No browser engine is bundled. Linux dependencies declare the libraries; Windows setup checks/prepares its runtime before closing an existing Lupin installation. The portable launcher also prepares it. Both translation model bundles remain unchanged.
- Windows shutdown waits for the process behind Lupin's own local pipe, with synchronization-only access and no process enumeration or termination. A real delayed-exit fixture reproduces the distinction between closing the pipe and unloading DLLs. This prevents removed Qt WebSockets files surviving an upgrade.
- Package transactions are checked in isolated pacman, Debian 12, Ubuntu 22.04 and Wine roots. Wine uses an explicit runtime-preparation opt-out; it does not validate WebView2 rendering. Native Windows checks are separate. The Windows VM already has WebView2, so a first installation of the shared runtime onto a clean Windows machine remains a manual acceptance boundary. Physical Windows/mixed-DPI capture is also separate from these helper checks.
- Private VM credentials, profiles, public-data test copies and evidence stay outside packages/source. No screen sharing or game input is required for market-helper tests. Uploads remain on hold.

## Lupin v0.13.1

- The current 334-test source suite passes with two offscreen platform skips; seven publisher tests pass without uploading. Removed tests covered retired individual-price providers/queues/imports. Their replacements verify launch and selected-interval full-market refresh, local-only reads for missing/expired/unchanged items, cache ages, exact snapshot identities, failure preservation and catalog retries. Focused UI checks cover watch selection/deselection/collapse, stable clipped contents, three-row scrolling, cached thumbnails, currency semantics and conditional units.
- Native Windows 11 VM capture reads the running Classic World client and its four active shop listings; two sold-out rows are correctly excluded. The user confirmed that disabling VirtualBox 3D acceleration restores game rendering. Lupin separately uses selected-display GDI capture, without game handles or process access. A general two-resampling OCR retry reads Sabretooth as one for 149,999 mesos; unchanged patches reuse the result. The vendor reader/model are unchanged.
- A live VM frame-backlog reproduction led to newest-completed-frame delivery. Subsequent samples have frame ages around 0.17–0.26 seconds and an example OCR/read delay around 293 ms. Native Windows local-pipe checks pass ten tests, including repeated full-display images, pause/reconnect and coalescing. These are dated measurements under VM/host load, not a physical-PC or uncached-network latency guarantee.
- Native Edge bulk downloads return the current Classic World list (1,865 rows in sampled runs), including when its launcher hands off to the existing app-owned profile. The alternate endpoint comes only from that profile's validated DevToolsActivePort file. Repeated downloads took roughly 2–4 seconds after a cold 8-second run; graceful browser shutdown is checked. The running app accepted a generation containing 1,295 positive prices. Individual price APIs and provider-ID indexes are removed.
- Full snapshot validity honors the selected 5/15/30/60-minute interval and the one-hour source-publication limit. Launch always refreshes; view activity never makes price HTTP calls. Failed refreshes preserve old ages. The larger item card shows latest observed-sale timing; the source list does not establish an individual transaction amount. Missing/thin/old data remain neutral.
- Windows rendered checks show Inter typography, shop thumbnails, colored checkboxes and compact tracking controls. MESO remains a heading, its unit coins appear only with available numbers, and GUI currency uses the small icon while overlay text stays plain. Watched-item alerts shimmer twice inside a steady border. A white-background rendering comparison verifies changed interior pixels and an unchanged border. Details and on-top controls are removed, including their callbacks/preferences.
- Native Wayland checks exercise page slides during layout changes and viewport resizing. Desktop-sized saved geometry no longer masquerades as maximization: a prior 1896×948 normal size falls back to compact geometry; the newer 484×829 user preference is preserved. Fresh defaults are measured from controls; an isolated 1920×1080 Linux render fitted 460×913 with tracking controls unscrolled. Long result/history lists remain independently scrollable. Maximization restrictions remain enabled.
- Program payloads use /opt/lupin, the lupin launcher, Programs\Lupin and lupin-screen-reader. Windows migration checks exercise a running old version, additional files, cache retention and uninstall; pre-commit setup can restore the moved directory. Empty migration residue is pruned without deleting unknown files. Stable settings/socket/portal identities preserve data and sharing approval. Linux and Wine transaction checks use isolated roots; native VM evidence is kept separate from physical-Windows/mixed-DPI acceptance.
- Both translation bundles are retained and verified by packaging manifests. Private screenshots, credentials, browser profiles, caches and evidence are excluded. Uploads remain on hold.

## Lupin v0.13.0

- The 329-test application suite passes: two source/offscreen skips, three in each Linux package environment and seven under Wine. The seven publisher tests pass without publishing. New coverage includes exact-ID watch persistence, two pulse peaks and settling, quote/drag/OCR-gap stability, reduced motion, retained covered-shop opacity, real-display dropdown indices, missing-screen rejection, verifying direct/proxy TLS contexts, bounded catalog retries and own-window maximization handling.
- Per-user Windows installer checks under an isolated Wine prefix pass install, offline OCR/overlay/media/plugin checks, the installed suite, second launch, running-app upgrade/removal and cache preservation. Arch/Manjaro disposable-root and Debian 12/Ubuntu 22.04 isolated package checks pass install, launch, installed suite, file checks and removal. Both verified translation model bundles remain included. No test sends game input or touches a game process.
- Native Windows 11 VM checks use the staged 0.13.0 runtime and ordinary desktop capture. The dropdown contains one real display, preselected at index zero, with Start reading and no extra OS picker. Windows-native trust loads all 5,164 catalog items into a fresh application cache without a retry; hostname/certificate verification remains enabled. The main window has no maximize box, rejects its own maximize system command, and still resizes/minimizes/restores.
- Native QScreenCapture receives four real 1600×900 frames containing both changing fixture colors, with a 1.361-second first frame and 2.221-second total in that warm VM run. Earlier Windows display blanking left the virtual GPU producing black/stalled capture frames; changing the virtual display mode restored capture. Failed attempts are retained as private evidence. These results verify the VM desktop, not a physical Windows game, mixed-DPI alignment or a general latency guarantee.
- On the live KDE Wayland desktop, Qt's maximize-button hint alone briefly painted a maximized frame. A backed-up, Lupin-only KWin rule prevents that frame, while native maximize requests, manual resize and minimize/restore are checked. The rule matches only Lupin's normal windows, preserves other rules and is idempotent. The source UI is updated without opening a new sharing session; the system package update is deferred.
- README/Windows help, architecture and the future media capture plan include watched items and the platform-specific display flow. No private capture, cache, chat, VM credential or evidence file is packaged. Uploads remain on hold. The new installer is prepared for a fresh manual VM install; that native installer transaction and physical Windows gameplay remain user acceptance checks.

## Lupin v0.12.0

- The 297-test application suite passes (two offscreen platform skips). The wallet parser also passes its Rust unit test. New checks cover confirmed positive/negative/zero balances, stale inventory reconciliation, pause and capture exclusions, wallet-only history, independent OCR proof invalidation, stat/tier/color/gender preservation, digit-place animation interruption, size restore/clamping, a common shortcut footer and translation button/corner layout. EXP and meso cards share gain/minute/hour columns, verified at compact and wider sizes. Inline session fields replace the options dialog; stopped/healthy tracking has no redundant status line. Numeric caption changes retain fully opaque surrounding text and stable number-field geometry. A pixel regression verifies that static words have identical positions before, during and after a digit roll; numeric captions no longer switch between native and animated text spacing. Live page slides retain current timer zeros, accept updates during the slide and handle rapid tab changes without freezing a screenshot. No automated check shares a screen or sends game input.
- Already-shared real pixels reproduced three equipped-item misses. Red Hwarang Shirt (M) reads correctly but the catalog stores its gender separately; matching now requires explicit gender metadata. Leaf Earrings and Old Raggedy Cape were read as Leaf Earrins and Old Raqgedv Cape. A bounded second OCR pass produces their canonical names using alternate contrast/crop/resampling, without new word-specific substitutions or nearest-name guesses. Proofs require one catalog ID and matching name pixels. The user confirmed the updated live cards work.
- Real inventory pixels read a 2,121-meso balance at native and doubled UI sizes. An unchanged frame revalidated its wallet pixels and reused recognition. These are dated private test readings, not shipped fixtures. Meso tracking records net wallet change, including transactions; it does not claim carried-potion costs or unsold loot as farming profit.
- The default and minimum width are both 460 logical pixels, fitting beside a 1366-wide game on a 1920×1080 display. Normal controls were rendered at 460×960 without vertical scrolling; the footer's Y position stayed identical across all tabs. Wide-screen-size restore is clamped to the current work area and ignores maximized/minimized dimensions. Populated results/history can scroll.
- A live source handoff retained the existing OS sharing helper and started tracking stopped. The system package update remains deferred; source, installer and package evidence are separate. Local artifacts are prepared without a git push, release or itch.io upload. Native Windows live capture, clipboard/game focus and mixed-DPI playtesting remain unverified by Wine.

## Lupin v0.11.0

- The application suite has 271 tests; seven publisher tests run separately. New coverage includes real reader IPC for inventory and shop recognition in the same frame, missing-tooltip enum handling, exact stat/tier preservation across observed OCR letter errors, clipped name-tag-ring/search normalization, guarded brief tooltip retention, shortcut migration/unified editing, scan cancellation with late-result rejection, full-area Korean bubbles and timed no-result cleanup. No test starts screen sharing or sends game input.
- Live diagnosis reused already shared pixels, without querying either game client. The Nexon scroll's captured OCR was `Overall Armor DEX Soroll: Greater`; the bounded correction resolves the exact Classic World item 2040510. The visible native shop panel had also suppressed inventory recognition. The updated rule allows inventory/equipment outside a shop list while retaining shop labels and suppressing duplicate listing cards. Private frames are not packaged.
- The approved 32px icon matches the master pixel-for-pixel. Native exports and fractional-DPI Qt rendering were checked at 16/20/22/24/32/40/48px and 1/1.25/1.5/2 scale. Actual default 640×752 widgets were rendered: Prices, EXP Tracking, Read Korean and Write Korean had zero vertical scroll range with their normal controls. History/results can scroll when populated.
- Linux staging removed 194.4 MiB and Windows 172.1 MiB of unused runtime files. Both model allowlists/hashes, desktop/capture/media/TLS/image/font plugins, FFmpeg and software rendering are retained. The trimmed Linux runtime loaded its actual X11/Wayland/media plugins, initialized a local media frame and passed offline reader/annotation IPC checks without OS sharing. Installed upgrade/removal checks validate the final artifacts, including exact unused-file cleanup on Windows.
- Under existing machine load, a repeated-frame scan benchmark delivered first translations in 161–322 ms for four supplied screenshots and 1,535 ms for the busiest bubble case; a separate corrected banner check found the sixth image's Korean heading in 927 ms. These include local OCR/worker transport but exclude capture age/compositor presentation and model startup. They demonstrate broader coverage, not a universal half-second guarantee. The warm reading worker used about 258–270 MiB PSS with zero CPU ticks during two seconds idle. Other workloads were not changed.
- The KDE shortcut cleanup verified that only Lupin's obsolete IDs were removed and every unrelated shortcut remained unchanged. Both platforms use Super/Win+F9 prices, +F10 EXP, +F11 Korean reading and +F8 writing by default; custom assignments remain. All entry points share one OS chooser/editor.
- Normal Linux installation remains deferred to the user. A live UI handoff preserves the existing capture helper; fixture/plugin/installer success remains separate from physical Windows capture, native game clipboard delivery and mixed-DPI playtesting.

- A 24-frame private shop-hover sequence reproduced animated-portrait and self-overlay feedback in the old page guards. Replaying it with static table-rim guards, masked own-label pixels, canonical item identities and recovered panel height retained all six previously read rows throughout the tested occlusion sequence. Covered labels now use the user's preferred 25% opacity, and age-only updates do not re-fade the price text. Native-panel disappearance immediately restores retained market-label opacity while listing amounts await OCR.

## Lupin v0.10.0

- The 255-test application suite passes (two platform-specific skips under offscreen Qt). New coverage exercises explicit-only clipboard writes, edit/dismiss/catalog-change cancellation, protected names, numbers/scales/currency/percent roles, contextual trade/party shorthand, UTF-8 real-worker inference and idle shutdown, including a draft change during model startup. No test starts OS sharing or sends game input. Portal tests cover four actions and forwarding activation tokens only for the matching own session/action.
- Actual Qt composer and search widgets were rendered and inspected using isolated settings/service fixtures. Search previews use real cached public catalog images but synthetic prices; they do not establish current market values. Enter originally activated a dialog's shortcut button as well as copying; disabling automatic default buttons fixes that behavior, checked through the real editor.
- A separate 12-draft real QProcess benchmark measured 770 ms for cold freeform inference, 190–320 ms warm and 0.1–1.1 ms for glossary fragments. Warm worker PSS was about 263 MiB with zero CPU ticks over a two-second idle sample. Other workloads were left untouched. These exclude typing debounce, OS activation/clipboard delivery and presentation; they do not establish universal sub-half-second response or perfect prose translation.
- OSMS's current Classic World item-image route returned valid PNGs for exact Work Gloves and Blue Hawkeye IDs through the same Qt networking stack used by the app. Isolated local HTTP tests verify restart reuse, negative caching, two-download concurrency, obsolete queue removal and invalid/oversized response rejection. Search image requests do not invoke the price API.
- Both local translation directions ship as pinned, verified model allowlists. Outgoing drafts/chat remain in memory; models and third-party notices are the only new staged data. The Windows and Linux runtime framework is shared. Manual Linux Korean paste was confirmed by the user; native Windows game paste/focus, live capture and mixed-DPI behavior remain separate playtests.
- Package transaction and release acceptance are recorded in the release notes after artifact verification. Host installation is deliberately deferred; isolated package tests do not update the user's installed application.

## Lupin v0.9.0

- The 236-test source suite passes (two platform-specific skips under offscreen Qt). Seven publisher tests pass separately. Coverage includes three independent shortcut actions in one real-marshalled portal session, manual EXP start/pause/resume/stop, stopping before the first EXP read, integrated search demand/layout, synchronized overlay settings and stable display/tab geometry. No test starts OS sharing or sends game input.
- Actual reader IPC fixtures check focus-color changes without game-area loss, stable shop geometry, temporary occlusion and recovery of the full shop crop after a tooltip hides its first rows. The native description-panel fixture is clipped at the display edge; affected shop labels fade to 15 percent opacity and recover in place, while unaffected labels remain opaque. Covered references cannot borrow an unverified listing/deal from another page.
- A synthetic captured-page benchmark runs real Rust OCR, Qt classification, five cached shop rows and enabled EXP sampling. Six first-page/move reads took 167.7, 191.2, 8.8, 15.1, 6.8 and 14.1 ms with zero price API calls. These exclude OS capture age and compositor presentation and do not establish live-game latency.
- Real QWidget previews were inspected for Prices, selected manual search, EXP Tracking and Translation using isolated fixture settings/history. EXP previews use controlled clocks and synthetic gains. The approved revision-1 Lupin portrait is exported from its unchanged native tile to all PNG/ICO sizes. The desktop icon resource changes while the desktop/portal identity stays stable.
- Linux package metadata is now `lupin`, explicitly replacing `classic-price-lens`; hidden install/settings/socket identities remain compatible. Shortcuts are F10 prices, F11 EXP and F12 translation, with F9 translation on Windows because its global-shortcut API reserves F12. Prices can pause independently of an active EXP session.
- The v0.8.0 local Korean benchmark below remains the translation timing/resource baseline. v0.9.0 adds one fresh-frame no-result retry, clearer controls and formatting; it does not claim new live timing measurements. The original-game walk/attack delays remain unchanged.
- Package transaction, artifact-checksum and release-upload acceptance are recorded in the release notes. Physical Windows game capture, mixed-DPI alignment and a sustained live training/level-up session remain separate playtests; Wine, fixture and process-level results do not prove those behaviors.

## Lupin v0.8.0

- The 219-test suite covers exact Korean/English numeric units, refusing invented currency or scale, contextual game phrases, source-pixel/timeout retirement, wrapped cards within game bounds, independent shortcut actions, complete animation delays, attack completion and hidden/reduced-motion idling. A real isolated worker reads a synthetic Korean speech bubble and unloads cleanly. No test starts sharing or sends game input.
- All six supplied screenshots were processed locally. The five containing Korean speech bubbles produced first cards in 72–225 ms after preload; complete scans took 221–831 ms, including local IPC/OCR/translation. Repeated full scans took 19–29 ms after fixing padding-dependent crop-cache keys. The sixth image correctly returned no Korean speech-bubble card. Cold readiness took 778 ms. Worker PSS was about 229 MiB, with zero CPU ticks in a two-second idle sample. These are fixture timings under existing machine load, not live capture/compositor guarantees.
- Rendered cards were inspected against a supplied screenshot, including Korean font fallback. They retain the original and label partial or approximate translations. Unknown shorthand is preserved. Numeric validation cannot repair an OCR digit error. The first version reads visible neutral speech bubbles on demand, not expanded chat history or megaphone banners, and retires rather than follows moving bubbles.
- The source and bundled Linux suites pass. Windows-binary tests under isolated Wine exercise local model inference, UTF-8 worker IPC and both shortcut identities. A legacy Windows pipe code-page failure was reproduced and corrected by explicitly writing UTF-8 bytes.
- The complete original-game Lupin exports retain all four walk and eleven attack frames, with their 670/2250 ms cycle durations. This fixes shortened community previews; exact current Classic World timing has not been measured live. The pixel wordmark changes; the approved application icon does not.
- Model input/output hashes and inference wheels are pinned. Staging includes only the verified model allowlist and dependencies; private screenshots, transcripts, benchmarks and caches stay excluded. Package transactions and native capture limits are recorded below and in packaging/README.md.

## Lupin v0.7.0

- The 212-test application suite covers automatic EXP watching, percent/raw/both units, history continuity, persistent cards, stable display/tab geometry, interrupted motion, hidden-sprite idling, shop priority, guarded occlusion, moved-shop crop recovery, request cancellation and validated ID-index reuse. Tests use offscreen Qt and local fixtures/servers; no test starts desktop sharing or sends game input.
- A synthetic captured-page benchmark uses real Rust OCR, the Qt classification path, five cache-backed shop rows and enabled EXP reading. Four page reads/movements completed in 187.6, 224.9, 11.2 and 32.2 ms with zero price API calls. These exclude OS capture and compositor presentation and are not live-game latency guarantees. The benchmark exposed partial crop clipping after a 25-pixel shop move; that path now retries the full frame before publishing incomplete prices.
- A real local HTTP server holds a response open while cancellation shuts down the client's socket; the waiting worker exits within 500 ms without retrying. Quote and identity jobs keep the existing three-worker/64-queued limits and cache TTL/backoff rules.
- The public 1,608-entry ID index matched 153 existing verified mappings, with 45 not covered and zero covered mismatches. A direct index download took 205.7 ms in one sample. Only previously verified identities can use it; source-check age is preserved and new/changed/old-index cases fall back to normal validation.
- Source and package tests verify the original local Lupin WebP animation decodes and stops while hidden/reduced, the vector wordmark loads, percentage rates are the default, and two/three-line EXP cards share the same bottom-left game anchor.
- Snapshot checks cover live-world/schema/identity/unit validation, separate check/publication/report ages, thin data, atomic last-good persistence, restart reuse, zero per-item calls for covered rows, launch refresh despite a recent cache, hourly/expiry-aware scheduling without stale-publication loops, coalescing, disable and bounded failure retries. A live browser refresh downloaded/validated 1,865 rows and 1,277 positive prices in 1,686 ms; the headless browser exited afterward. Exact catalog validation accepted 1,269 prices, including 175 cash items. No snapshot/browser profile is packaged.
- Native Windows game capture and mixed-DPI alignment remain unverified; Wine validates Windows binaries, rendering, OCR and installation behavior. The full-market browser refresh has live Linux proof; native Windows Edge/Chrome access needs a Windows playtest.

## Lupin v0.6.0

- The current 174-test application suite covers the shared Linux/Windows behavior; seven separate publisher tests cover release staging.
- EXP now uses a focused pace card, three session metrics, state-dependent session actions, and separate History/Session options dialogs. Rendered previews use fixture data; no private screen is packaged.
- Manual Search uses the local catalog, requires no sharing, resolves duplicate names against current provider identity, and shares quote caching and request limits with the overlay. Regression checks cover typing without requests, late results, duplicate names, cache reuse and identity cooldowns.
- HTTPS reuse is tested through real local HTTP/1.1 exchanges, including stale connections, response-size limits and API error bodies. Source timings and limits are recorded in `docs/PRICE_LOOKUP_LATENCY.md`.
- App/menu/tray/installer branding is Lupin; legacy settings, package, installation and socket identities are preserved. Native Windows screen capture remains unverified.
- Package transactions passed in isolated pacman, Debian 12 and Ubuntu 22.04 roots, including launch, OCR/overlay self-tests, application tests, file verification and removal. Pacman also upgrades the v0.5.0 package under the existing package name.
- Wine checks passed for the v0.5.0-to-Lupin rename, new Start menu shortcut, legacy shortcut removal, unchanged user-cache location, second launch, running-app upgrade and removal. These exercise Windows binaries and installation, not native Windows capture.


## EXP tracking in v0.5.0

- The 157-test Linux suite includes 23 new EXP checks: real OCR at multiple Classic UI scales, hidden EXP rejection, unchanged-pixel caching, independent EXP/shop IPC, gains and losses, level-ups, inconsistent readings, character/map changes, paused and missing intervals, bounded rolling data, persistent history, CSV export and panel controls. No test starts desktop sharing or sends game input.
- The reader successfully identified level 29, raw EXP 52,140, 62.28% and Kerning City in an existing recorded OS-capture frame. The frame was several minutes old; this verifies the actual UI format, not a live training session. A sustained live EXP/level-up session still needs gameplay acceptance.
- Offscreen rendered previews verify the EXP tab, controls and session table at the panel's normal width. Preview session values are synthetic and never enter the real history.
- EXP uses the existing model/process and sharing connection, one request per second, cropped to the bottom status region except a map read every five seconds. It introduces no price API calls. Runtime CPU measurements below predate this feature; fixture timings are separate from sustained game-resource measurements.
- The Minerva checkout remains pinned and unmodified. New code uses only the public pixel-reading library; no game window handles, processes, memory, files, packets or input hooks are used.

## Current build

- **v0.7.0 targets Windows Setup, pacman and Debian/Ubuntu packages.** Python 3.14.9 and Qt/PySide 6.12.0 are bundled. The Linux OCR helper is static musl; the Windows x64 helper uses official Rust 1.98.1 and llvm-mingw 20261020. End users do not need Python or Rust installed.
- The existing regression checks cover real OCR, IPC, price caching and scheduling, UI context, automatic area tracking, tray behavior, capture state, plugin isolation, overlay animation and shortcuts. Platform-specific checks are skipped on other systems. The Linux package checks use real pacman transactions and isolated official Debian 12 / Ubuntu 22.04 filesystems, including dependency installation, offscreen and isolated X11 self-tests, installed-file checks and removal. Windows installer checks under Wine cover per-user installation, second launch, upgrade and uninstall while the app is open, complete application-file removal and user-cache retention. Wine builds/tests disable shortcut export to the Linux desktop.
- New scheduling regressions use controlled workers and clocks with no network or OS sharing: hovering promotes an item into the next available slot, all-view batching gives it priority on first detection, leaving a shop or pausing drops queued work, revisiting creates no artificial cooldown, and the queue stays bounded at 64 waiting jobs with three workers. Completion signals return to the owning Qt thread. Early refresh tests cover all four TTL settings, 500 repeated observations, old/thin/empty/uncertain response caching, and failure backoff without changing old quote timestamps. Panel/annotation fixtures prove that both shop and inventory retain old values with refresh progress, expired comparisons stay disabled, and a recent lookup of old market reports is explained accurately. See [ARCHITECTURE.md](ARCHITECTURE.md).
- A desktop-supplied `QT_PLUGIN_PATH` could select incompatible system plugins, causing the helper's Wayland shell and multimedia backend to fail before the OS chooser. Every app/helper entry point now uses its own PySide plugin directory and passes that path to children. A regression launches the real capture-helper entry point with foreign plugin paths and initializes a real media sink without starting capture. The offline self-test now proves that the media backend accepts a local frame, in addition to loading libraries. Helper launch failures, connection deadlines and constructor-time capture errors are reported instead of waiting indefinitely; bool and tuple launch results are accepted across PySide versions.
- **v0.4.1 native KDE live check:** the failed desktop environment was reproduced, plugin isolation restored the OS chooser, the user approved sharing, and live Classic World frames arrived. UI handoffs for tooltip changes retained the same capture helper and sharing session. No game input or game-process access occurred.
- Hover cards follow the OS cursor locally at about 60 Hz, repaint only affected rectangles, and retain the identified item across small cursor movements. Unreadable/unknown candidates, absent pointers, out-of-game positions and stale pointer results do not produce floating prices. Tall tooltips can place the name far above the cursor; the guard uses the reader's 640px search extent, and catalog matching tolerates colon spacing without guessing item identity or scroll percentage. Tests cover Blue Bandana and a Greater scroll with a high name line. The user confirmed smooth motion and no stray labels after the initial cursor/candidate update; the later fades, tall-tooltip and shop refinements also have widget/fixture coverage.
- Inventory and shop labels fade in/out in 110/90ms; shop labels ease between captured positions over 95ms. Animation runs solely in the independent label process, adds no OCR or price requests, and stops repainting when still. Native shop item-details popups temporarily hide row annotations, and covered rows never produce unreadable badges. Tests verify intermediate opacity/position, immediate disable, shop-popup restoration and stable main-panel cards while the cursor moves.
- Automatic area detection defaults on. The fixed bottom status bar is the primary anchor; visible caption/frame pixels establish windowed bounds. Tests prove that moving/hiding the minimap or displaying/removing an FPS-like overlay does not alter the bounds, and that a first windowed detection works with the minimap hidden. Additional tests cover UI scales 0.8–1.5, movement, coverage, ambiguity and real OCR rejection of a readable shop outside the game area. Real reader-IPC tests prove old coordinates are cleared before a moved image is read, and that stationary shop frames skip OCR until a geometry check is due. Fingerprint patches retain their QImage storage until hashing finishes, avoiding allocator-dependent timeouts. The tests use public HUD fragments on generated desktops, never game input. A prior local OS capture also locates correctly with the FPS counter present; no physical minimap drag was automated.
- Minimize-to-tray defaults on, sends one OS notification per minimize transition and provides Show panel, Start/Pause/Resume, labels, Settings and Quit controls. Tests cover restoration, retained reading, preference persistence, unavailable-tray taskbar fallback and shutdown during a pending minimize. A Wayland timing regression checks that a normal-state server acknowledgment cannot erase a pending minimize request; explicit restoration cancels that request. The native KDE check verified our tray registration/menu, panel hiding, notification delivery and a visible notification toast without starting screen sharing. Our own user-only IPC supports minimization; hidden-app upgrade/removal uses the same explicit shutdown path. OS notification visibility depends on desktop preferences.
- The approved classic skill-style icon preserves the original v3 interior pixels with a corrected silver border, checked against a classic skill-list reference and black backgrounds before building. Seven native PNG sizes and all seven Windows ICO frames were compared exactly; the app supplies these sizes to avoid smooth resampling. The same icon appears in the panel, tray, native menu/installers and simplified GitHub README. Technical instructions are in `docs/TECHNICAL.md`; artwork research and prompt are in `docs/ARTWORK.md`.
- First-run UI checks cover friendly display names/diagram selection, explicit Start reading after selection, cancellation with late-result rejection, sharing failure with manual reconnect, hidden-label recovery without another capture request, bounded catalog retry and a marked example preview with no capture or item-price requests. Price-card checks distinguish recognised/no-data items, retain expanded details, remove comparisons immediately at the next UI tick when a price expires even within one age bucket, and reject mismatched world/item/condition/unit references throughout the panel and overlay. The optional hotkey/minimize prompt waits for an actual fresh priced annotation rather than an example or saved screenshot.
- Normal installed/portable launches wait for **Start reading**, even when a display is remembered. The explicit `--capture` option still supports automatic startup with a saved display. Advanced toggles, interval, shortcut and capture diagnostics are under Settings; always-on-top is optional and off by default. Main-panel/setup/price/settings renders use fake data and our own widget capture. These prove layout, not live game reading or native Windows acceptance.
- The unified Start/Pause/Resume button stays disabled without a valid display and while starting capture; sharing setup offers Cancel. A real local-stream test proves Pause/Resume retains one sharing session and skips paused-frame delivery, with capture rate reduced where supported. UI tests verify a pending reading cannot update paused prices or trigger refreshes. Sharing errors do not trigger an automatic picker loop.
- Hotkeys use Windows `RegisterHotKey`, the Wayland GlobalShortcuts portal, or a single X11 passive grab. An isolated Xvfb test registers a combination, sends keys only to that isolated server, observes activation, verifies conflicts and verifies release. Windows-binary checks register/reassign/unregister a chord and decode only our own simulated `WM_HOTKEY` message. Wayland checks cover real app-identity registration, session creation and listing on KDE, plus D-Bus wire shapes and early responses in controlled tests. **Live Wayland shortcut consent/physical activation and native Windows keyboard/capture behavior remain acceptance checks for their respective desktops.** No test sends input to a game.
- The new maple-leaf/magnifier icon is included in the app, Windows installer/shortcuts and Linux menu. Main-panel and hotkey-dialog renders use fake test data and our own widget capture; these are UI fixture evidence, not a new live game-capture test.
- Windows offline self-test passes real OCR, module loading, and independent overlay-helper stdin/stdout and OS-pointer reporting. This is Windows-binary compatibility evidence, **not a live Windows game/capture acceptance test**. The user will try that later.
- Inventory/equipment tooltip pricing is **on by default**, persists as a setting, and can be disabled. Shop-row labels take priority when the pointer is over the store list; tests verify no duplicate inventory label there while allowing inventory tooltips outside the list.
- NX/cash catalog data is loaded separately. Live source lookups succeeded for coupons, pet skills and cosmetics. White Jeans and Sailor Outfit resolve through the provider's unique current catalog entries. Blue Hawkeye's live source response also contains a price; narrow y/v glyph correction handles the Classic font's known OCR confusion without unconstrained fuzzy matching.
- The MesoWatch import button is removed. Known `fm_not_tradeable` HTTP 400 responses become a cached source-coverage result rather than a raw error or a claim about what the game permits. Errors from earlier stores no longer remain on the status line.
- API-count tests run 500 repeated item reads with **one price-summary request**, and only one new request at the cache boundary. Successful empty, unsupported and old-data responses retain the same 15-minute HTTP cache lifetime, independently of whether the market data is fresh enough for a deal rating. Item-ID discovery is separately cached. Network failures use a retry cooldown.
- Streaming capture reuses one OS sharing session across UI handoffs. It crops a shared workspace to the selected monitor; no repeated Spectacle startup/PNG compression in the fast path. Latest-frame delivery uses backpressure, unchanged shop pixels skip OCR, and known shops use a small capture region.
- A live sample after the streaming changes measured about **200 ms median / 276 ms p95 capture-to-reading delay**. A later sample measured about **181 / 200 ms**. These are reading-pipeline timings, not promises for an uncached remote-price request.
- A 15-second sample across the four app processes measured about **7.1% of this 12-logical-CPU machine and 449 MiB proportional RAM**, with three-display workspace capture. Earlier unthrottled capture used more CPU. These are local samples under changing game content, not a controlled cross-machine benchmark. Windows captures the selected monitor and caps capture at 10 FPS where supported.

## Initial live calibration

**Live on Manjaro KDE Wayland:** the game was already running with the user's own Classic World shop open. All observations came from normal OS screenshots. No game input was sent.

- The reader identified Green Bamboo Hat, Weighted Earrings and the truncated Overall Armor LUK Scroll listing. The gold scroll icon uniquely resolved the latter to **Overall Armor LUK Scroll: Greater**.
- It read their prices as 2,000 / 10,000 / 20,000 mesos, quantity one each. The grey sold-out Brown Bamboo Hat was omitted.
- Real NiaMeowDB Classic World requests resolved game IDs to database IDs `790`, `901`, `141`, verified by both item name and `iconKey`. The cached 24h reference medians were 2,500 / 5,555 / 17,999 mesos when checked. These are dated observations, not permanent price recommendations.
- The final rendered OS screenshot shows small item names above the references, with −20% / +80% / +11% and visible cache ages. Equipment uses the user's explicit **unscrolled assumption**, with no stats question mark.
- Labels are drawn by a separate, independent XWayland window. A direct query of **our own test annotation window's** X11 input shape returned **zero input rectangles**. This verifies click transparency without clicking or sending input to the game. Its screen origin was `(1920, 0)` after correcting KDE's initial vertical placement shift.
- The vendor checkout remains unchanged. The runtime bridge links only its headless core. No game-specific OS adapters from upstream run.

**Automated checks:** 18 tests passed, including real OCR fixtures for ore/gem names and prices, scroll tiers and sold-row omission; cache expiry boundaries; failed refreshes; wrong-world and wrong-ID rejection; bundle/set normalization; and unscrolled-equipment comparisons. `cargo check --locked --manifest-path reader/Cargo.toml -j 2` passed.

**Not verified live:** native Windows/macOS game capture, mixed DPI alignment, a live import from MesoWatch, or actual purchases/resales. Windows packaging and the Linux streaming path are now checked as described above. MesoWatch direct requests returned HTTP 403; the working automatic source is NiaMeowDB. No profitability guarantee is inferred from a median reference.

Local, ignored evidence:

- `evidence/classic-shop-overlay-final.png` (local only)
- `evidence/live-shop-reading.json` (local only)
- `evidence/overlay-input-check.json` (local only)

Closing the control panel ends sharing, OCR and the annotation helper. No real Windows capture/playtest has been performed.
