# Pickup delivery and shop-reader performance

This document records the current implementation work, its evidence and its
remaining acceptance checks. It supplements [ARCHITECTURE.md](../ARCHITECTURE.md)
and [SHOP_RECOGNITION.md](SHOP_RECOGNITION.md); the latter remains authoritative
for shop, inventory and NPC source proofs.

## Inventory grid and bundle field — 2026-12-22

The inventory source uses the measured spacing for each axis. Bright tab
rounding is consistent between the native and Python readers. A fallback
for mismatched hand positions uses a small patch around the pointer and
requires a unique sample in both frames. The narrow-field form check uses
the existing repeated-edge candidates. It adds no whole-display search.
See [the verification log](../VERIFICATION.md) for the captured Add Item
case and the separate generated flash tests.

## Moved shop and Add Item — 2026-12-22

The detector reuses the shop search image for partial-column checks.
It examines up to eight candidates per side before the earlier footer
fallback. Once the form is confirmed, the next frame checks that small
rectangle first. A partial sighting has a 200 ms limit and must still
show native controls and both rails. The canvas follows moving labels
without sending new OCR or price requests. See [shop recognition](SHOP_RECOGNITION.md)
and [verification](../VERIFICATION.md) for coverage and remaining limits.

## Adaptive capture and earlier receipt reads — 2026-12-20

Training keeps full-frame delivery at ten per second. When the desktop
can supply more frames, the pickup region and current identity guards
can reach 15, 30 or 60 observations per second. The helper reduces extra
work when delivery slows down. The adaptive protocol requires a current
capture helper. A compatible older helper can continue the approved share
at its original rate until the user starts a fresh session.

The native reader can independently re-read an unresolved earlier strip.
The ledger requires its exact earlier timestamp, matching slot and a unique
proven arrival. A later match alone cannot add a pickup. Extra observations
no longer postpone confirmation of a changing receipt. The native font
path recognizes initial I, uppercase V, ampersand and comma. Unverified
forms such as Q and lowercase j still rely on ordinary OCR. New 150% and
200% support requires exact pixel replication and full-line validation.

Run the [cadence tests](../tests/test_pickup_cadence.py) in the isolated
[development test environment](DEVELOPING.md#tests). The public tests use
generated messages and pixels. Private map images, cropped recordings and
the local item catalog stay outside distributions. See the [comparison
and limitations](../VERIFICATION.md#adaptive-pickup-tests--december-20-2026).

## Backgrounds and short-lived receipts — 2026-12-20

The native font pass can follow the outline of a white pickup on bright
terrain even when the letters blend into it. It uses the current ending,
ink and diagonal shadows to read whole glyphs. A second read is still
required. Visible map texture alone does not prove a pickup. If only
scenery was detected at startup, the first newly printed stack can now
be recognized from the change in the native ending and ink.

Training also salvages small crops from recent full frames that are
superseded during display throttling. The normal capture rate, worker,
queue length, identity and coverage checks remain unchanged. A brief
unreadable slot can retain its pending receipt between two confirmed
moving neighbours. This helps an item that reappears farther up the log.

See the [background and capture checks](../VERIFICATION.md#pickup-background-and-delivery-tests--december-20-2026).
A location with no recorded footage remains unverified. A message visible
in only one sampled frame cannot be independently confirmed.

## Short receipts and repeated awards — 2026-12-20

Two equal literal reads remain mandatory. For two native samples 40–79 ms
apart, the same glyph signature, a stable horizontal extent and a measurable
fade or a genuine upward slot shift can confirm an already proven arrival.
The ordinary path still requires 80 ms. The worker never counts the same
capture twice. The crop queue and capture rate are unchanged.

Three aligned fading receipts can establish movement beneath a repeated
bottom item. A large independent brightness increase on both personal and
party EXP awards can expose a new receipt just above a repeated EXP pair.
Neither rule supplies an item identity or amount. See the [offline
comparison](../VERIFICATION.md#pickup-and-interface-refinements--december-20-2026).

## Intermediate samples and burst recovery — 2026-12-18

An active watch now has two input paths. Full frames retain the 100 ms
delivery interval. After a successful location and name proof, supported
helpers can also send the pickup region and three small verification tiles
from an intermediate OS frame. The extra packet has its own revision.
The screen selection, source dimensions, session, game guards, mask and
name must still match. A busy reader can skip an extra sample. The
capture helper and the worker stay single-instance. The optional replay
buffer remains separate and off by default.

On Linux, available compositor frames determine actual cadence. On Windows,
the extra grab is limited to an unscaled screen whose geometry still
matches. The existing full-frame reader remains the fallback on scaled
Windows desktops, old helpers and low-cadence sources. At this earlier checkpoint the target was
roughly 20 samples per second. Switching to the updated
helper requires a fresh sharing session if an older one is still running.

The reader recognizes more native strokes including punctuation, digits
inside names and the Equip ending. It retains ordinary OCR for unsupported
characters and scales. A deferred candidate may get one more native pass
on its original crop if no newer work is waiting. That pass cannot supply
a second observation. A short history of row evidence lets the next
observation reveal earlier movement. A matching shifted anchor and two
readings can distinguish a fresh identical drop from an old drop returning
through a gap. A dim upper remnant cannot remove and recreate a lower
receipt merely by outlasting it.

[Verification and limitations](../VERIFICATION.md#responsive-listings-and-intermediate-pickup-samples--2026-12-18)
include simulated frame loss and measurements from recorded pixels.
The tracker still cannot see a pickup that never appeared in a captured
frame or verify a receipt that only appeared once.

## Receipt accuracy and local replay — 2026-12-17

At this checkpoint Training used a single pickup reader, six queued crops, up to ten
distinct frames per second and two agreeing literal reads at least 80 ms
apart. No wallet estimate enters the count.

- A known window clipping a margin leaves the original row geometry intact.
  The reader masks that margin before OCR and rejects text too close to the
  cut. Coverage through the right-hand receipt lane still suspends counting.
  A masked top with no visible lines cannot prove the whole log is empty.
- The normal-size Use and Etc reader can now read a complete supported name
  letter by letter with the visible multiplier, digits and category. The
  general recognizer remains available for other characters and sizes.
- An omitted bottom line no longer moves the baseline up to the last
  readable line. A unique pending receipt can move up by one or several
  rows when newer, brighter receipts appear. Stale party messages cannot
  overrule the fresher evidence. A fading copy above an unreadable tail
  cannot establish movement by itself.

### Reviewing a missed pickup locally

In **Settings → Connection details**, turn on **Keep up to 30 seconds of
pickup images** before the test. Close the dialog and train as usual. After
a suspected miss, open Connection details and choose **Save locally…** while
Training is running. Finish saving promptly. The buffer keeps rolling and
clears on pause, context reset, disabling the option or exit. The switch
starts off on the next launch.

The ZIP contains a manifest and zlib-compressed, tightly packed RGBA crops
in time order. Each frame has a relative time in milliseconds, width and
height. The manifest also includes cumulative pickup counters for that app
run. Counters cover queue losses, masking, delivery, quality, confirmations,
retirements and interruptions. A candidate is a proven arrival awaiting its
second literal read. A retired candidate expired without that confirmation.
A batch can contain several receipts. Counters cannot see an event for
which no evidence reached the reader.

The recorder only accepts crops with matching same-frame character proof.
It omits that proof from the ZIP. Nearby text can appear inside a crop.
The archive stays on the selected device unless the user shares it.
The recorder drops a sample if its single compressor is busy and retains
at most 300 crops or 64 MiB of compressed data. Saving is independent of
the existing session history and the optional numerical diagnostics file.

See [the measured limits](../VERIFICATION.md#shop-positions-and-pickup-replay--2026-12-17)
for the recorded-cadence and simulated loss checks.

## Pickup continuity and interruption counts — 2026-12-12

The initial swamp fix recovered both reference totals but still flagged
individual fades as gaps. The next revision follows native strokes through
changes in the scenery, checks alternative shadow masks and rejects digit
conflicts. A fading shape can keep its place while unreadable. Only new
literal readings authorize amounts and quantities. The ledger distinguishes
upward movement from a briefly hidden row returning to the same slot.

During active Training, the existing shared stream now requests up to ten
frames per second. The normal delivery interval remains 150 ms outside
Training. The six-crop limit, single worker, timeout, two agreeing readings
and display refresh clocks remain in place. Capturing more full frames can
increase transport work during Training. The faster reader reduces time
spent recognizing old messages. In two direct replays the mean processing
times per crop fell from 28.3 to 13.3 ms and from 23.3 to 7.7 ms. These
runs used the same recorded pixels and included cold starts. CPU load and
inference time vary. They do not measure live capture cost.

History records interruptions after established coverage and tracks
unconfirmed readings separately. Old counters included ordinary unmatched
frames. Do not interpret old warnings or new interruptions as a tally of
missed items. See [pickup continuity tests](../VERIFICATION.md#pickup-continuity-and-confirmation--2026-12-12)
for replay counts, stress tests and known limits.

## Murky Swamp and party bursts — 2026-12-12

On moving swamp scenery, the old ink mask admitted vines and parts of the
ground. OCR spent time on scenery and lost real notices as pairs of EXP lines
scrolled through the stack. The full phrase for a single item was also often
read with a lowercase l instead of the digit 1.

The reader now uses the terminating parenthesis and its shadow to estimate
each line's ink before trying scene subtraction. A 14-pixel pitch and a shared
right edge group the native rows. Exact column matching handles full English
currency and EXP lines without a neural call. Item names still come from OCR.
A printed single unit must agree with the multiplier and complete category
ending for the native quantity check. Other formats retain the bounded model
path. This first revision kept the previous capture cadence, six-crop queue and two-observation rule.

The ledger can now follow an omitted interior row and resolve recurring EXP
anchors. It distinguishes an old, fading top line from a fresh lower stack
using the measured contrast of consecutive right edges. Positions or brightness
alone cannot supply any currency amount or item identity.

On the same two sets of submitted crops the mean native processing times went
from 88.7 to 28.3 ms and from 84.1 to 23.3 ms. A single model inference can
still exceed the 50 ms scheduling budget. These are elapsed times for the
reader on this machine. They exclude waiting for screen capture and drawing
the overlay. See the [timed panel replays](../VERIFICATION.md#murky-swamp-pickup-replays--2026-12-12)
for counts and limitations.

## Faint pickups over moving scenery — 2026-12-07

The native pickup worker keeps a bounded background from a textured crop
whose ordinary read found an empty log. It aligns that background to current
scenery before isolating the current white and yellow glyphs. A small margin
keeps already observed scenery available when the camera reverses, including
when the notices are close to the right edge. Clearing or changing capture
context discards the background. Foreground changes that remain unreadable
preserve arrival continuity.

Two controlled replays use the same visible 274 mesos and five item units,
with different notice insets and pan speeds. The earlier reader credited 216
mesos and three item units in one, and 200 mesos and two item units in the
other. The revised reader credited the exact totals in both. The earlier
recorded clips retain their exact totals. Text entirely covered on every
frame remains unavailable to the screen reader.

## Pickup completeness check — 2026-12-07

Bright scenery beside the notices can join separate receipts into one band
even after colour filtering. The reader now checks for multiple separate
closing strokes along a single narrow column inside that band. Each row
needs clear gaps on the text side before it continues through ordinary OCR
and independent confirmation. Across 54 cluttered composite crops, this
retained the earlier candidate counts and added less than 5 ms of mean reader
CPU time per crop in each of the two sampled segments.

The previous reader returned empty for all frames of a controlled crop with
three bright rails beside the notices. The revised reader credited the
visible 29 mesos and one item once each, with zero gain from the rails alone.
Two recorded Tree Dungeon segments matched their visible totals of 274 mesos
and five items, and 258 mesos and ten items. The earlier annotated training
clip matched 419 mesos and 33 item units through the normal pickup queue and
Training panel.

The tracker can still undercount when foreground detail crosses the letters
or when a notice fades before a second readable frame. Compositing recorded
notices over a cluttered scene reproduced that limit. No new live training
sample was available during this check.

## Inset pickup notices on textured maps — 2026-12-07

A 21-second capture of the live swamp map shows readable item and meso notices
ending 24 pixels inside the crop. Map texture joined the main row mask, and the
fallback looked only 4–16 pixels inside the edge. The old reader returned
empty for all 121 crops. It now covers the wider inset and uses a group of
aligned closing strokes to reject scattered scenery candidates. Recovered
white text uses sharper resampling to distinguish small quantity digits.

The original-speed replay delivered all 121 crops and its seed through the
pickup worker and Training panel. It credited 337 mesos and four item units.
Faint or partly covered rows still caused some missed confirmations. The
earlier annotated 180-frame clip still credited 419 mesos and 33 item units.
The live preview loaded the rebuilt pickup worker within its existing sharing
session.

## Fast item bursts and duplicate receipts — 2026-12-07

In the annotated training replay, dropping one frame exposed a false match
between two Squishy Liquid notices. The shorter scroll placed 17 arrows in a
slot occupied by a meso receipt. When two scroll distances match
the same number of rows, the ledger now prefers the one with fewer conflicts
against currently readable slots. At two of eight 200 ms sampling offsets the
old ledger counted 15 of 33 item units. The revised ledger counted all 33 at
every offset. A meso receipt seen only once in the sparser replay remains
unconfirmed. With all 180 frames, both versions counted 33 items and 419 mesos.

Two adjacent notices can now split even inside an ordinary-height contrast
band if their closing strokes align. An item revealed inside a fast burst can
count after two agreeing readings if its position is bracketed by the scrolled
former bottom and a newer proven receipt. Exact and uniquely clipped names
compare using their catalog name, and a changed quantity on a stationary item
alone cannot create a second pickup. The existing capture queue and OCR limits
apply throughout.

## Pickup recognition over textured maps — 2026-12-06

In the subway, scenery registered as high-contrast ink and joined neighbouring
log rows. The ordinary row detector discarded the resulting oversized band.
Recovery now looks within those bands for the right-aligned closing stroke of
actual notifications. Separate foreground masks keep white meso and item
messages readable alongside yellow EXP, and a search for the row's complete
text follows the stroke match. The same capped inference budget, literal
amount checks and independent arrival confirmations apply.

In a 33-second shared-screen sample, the previous reader returned 170 empty
results and 19 unreadable results across 189 frames, with zero recorded
pickups. The revised reader and ledger credited 300 mesos and three item units
from the same frames. Individual obscured or partly faded rows can still be
unreadable. The earlier 180-frame reference sample still credited its
annotated 419 mesos and 33 item units.

## EXP pace scheduling — 2026-12-06

Live EXP reads sometimes arrived 2.7 seconds apart during ordinary training.
With that spacing, one unreadable sample could take the next accepted interval
beyond the five-second pace coverage limit. Leaving the shop rectangle empty
incorrectly reserved priority for a new shop on subsequent frames. A due EXP
read now uses the one-second slot ahead of ordinary no-shop price discovery.
An explicit rescan or new viewport retains the 2.5-second priority window.

The same captured game frame replayed through the native worker produced seven
valid EXP results with a maximum gap of 2.701 seconds before the change, and ten
with a maximum gap of 1.051 seconds afterward. A clocked regression reaches pace
after 32 clear seconds when every other read is unreadable. The coverage and
identity checks continue to apply.

The separate pickup worker replay delivered all 180 crops from the annotated
31.8-second log at a median interval of 150 ms. It recovered all 419 mesos and
33 item units. Sampling those same readings once per second recovered 263–332
mesos and 7–10 item units across ten start offsets.

## EXP recovery and item pickups — 2026-11-30

Slow EXP gains can recover an incorrect total after three distinct consistent
readings. Repeated frames and short OCR dropouts preserve the distinct evidence.
Pause, a character change or loss of verified capture still clears it. A confirmed
level-up keeps its percentage gain when the old raw EXP total is unavailable.

When a blurred bottom pickup row becomes readable, it can be confirmed against
the previous complete log. The tracker requires two agreeing readings before
crediting an amount. Item receipts use the same arrival proof and crop worker.
The Training tab shows a current count, and the details and CSV include
confirmed names and quantities for each saved segment. The live and saved
details load thumbnails for visible rows through the shared item image cache
when the name and category match a unique released item.

**Show item overlay** draws the session total and the latest confirmed item
using those same receipt results. Digits roll at the next confirmation and a
replacement item crossfades within the strip. The detailed strip keeps only
the current icon in its cache demand. The compact version shows the total.

The saved 31.799-second training clip reproduced the annotated total of 419
mesos in an original-speed reader and panel replay. The replay recorded one
ambiguous transition as the log faded. Independent review found 33 visible item
units across seven names, of which both replays credited 28 across five names.
The December 2 repeat reproduced the count with zero reported coverage gaps.
The replay uses fixture-supplied game readiness and character proofs.
EXP totals use the status bar, so the pickup crop cannot validate EXP.
Fresh live training and Windows capture were outside this verification.

## Item receipt recovery — 2026-12-02

Right-edge ink sets the crop threshold used for both OCR and pending receipt
identity. The parser keeps the quantity literal when OCR confuses the `x`
marker with `?`. A single alternate OCR scale can recover an ambiguous digit
when the item label and category agree. The same four-call and 50 ms soft
budgets apply, and quantity still needs two agreeing observations.

Two original-cadence replays of the annotated training clip credited all 33
visible item units and all 419 mesos. The previous reader credited 28 item
units in the same clip. The visible log remains the coverage boundary.

## Pickup checkpoint — 2026-11-17

The latest missing-meso report reproduced two distinct problems: slow receipt
OCR skipped short-lived captures, and initially unknown arrivals could be
consumed before their currency amount was recognized. See the current tracking
section of [ARCHITECTURE.md](../ARCHITECTURE.md) for the complete queue, cache,
recognition-budget and literal-confirmation contracts.

The native reader now looks up all current row masks before inference, keeps
successful masks through failed-scenery churn and bounds new OCR per job.
Learned meso prefixes prioritize work only. At most six immutable pickup crops
are retained in capture order, including their own name proofs; no full-screen
backlog or second pickup worker is added. Queue age is capped at one second and
all existing 1.5-second admission, service and continuity limits remain intact.
Unrecognized arrivals remain pending until two fresh literal amount readings;
Start/Resume seeding, pause/cover holds and the two-second pending limit remain.
Gains/rates still display every two seconds and elapsed clocks every second.

A 31.799-second saved screen sample contains 13 manually verified new pickups
totaling 419. An old-path original-speed replay counted 302; two repaired
worker/admission/panel replays counted all 419. Those replays use fixture game
readiness and character proofs. They are separate from fresh live training and
physical Windows acceptance, both still pending for this change.

| Same 180 saved images, native service only | Before | After |
| --- | ---: | ---: |
| Median | 13.2 ms | 8.0 ms |
| 95th percentile | 1,459 ms | 342 ms |
| Maximum | 2,225 ms | 422 ms |
| Jobs beyond 1.5 seconds | 7 | 0 |
| Total service time | 48.53 s | 15.39 s |

Host load affects these measurements. The 50 ms OCR budget is checked between
calls and cannot interrupt an inference. The queue retains at most 4.4 MiB of
crop pixels at the largest supported capture crop, plus the in-flight image.
Private evidence, the 180 passing Python checks, 81 passing Rust checks and the
anonymized fast-burst regression are recorded in [VERIFICATION.md](../VERIFICATION.md).
The local reader was rebuilt; installers and publication remain unchanged.

## Baseline — 2026-11-02

A 30-second authorized screen observation showed the live meso total unchanged
at +1,581 while new literal pickup messages appeared. EXP and the elapsed clock
continued updating. Replaying all 145 saved frames through the native pickup
reader and an isolated arrival ledger produced readable results throughout,
without continuity gaps. That replay omitted the live admission and identity
checks and had no preceding session ledger: its sum is not an independently
annotated ground-truth total.

Saved shop-page requests took approximately 0.5–1.36 seconds in the native
reader alone. These timings exclude capture, GUI delivery, source validation and
painting. Cache warmth, frame content and other host work affect the numbers.
Market references already come from the shared local full-market snapshot.

## Implementation sequence

1. Add bounded, text-free admission and timing diagnostics. Reproduce pickup
   delivery through capture and the tracking panel, including EXP confirmation.
2. Give pickups a dedicated admission path using current game/character proofs,
   independent of numerical EXP candidates. Distinguish worker deadlines, frame
   age and arrival continuity. Preserve pause, source-change and double-count
   protections and make waiting states describe the actual cause.
3. Reduce duplicate shop OCR and cache independently verified components. Keep
   name/amount proofs separate and invalidate previous-page authority on scroll.
4. Schedule newest shop work promptly without starving EXP. Retain bounded
   workers and overlay-first drawing. Consider progressive native replies only
   if the simpler measured changes do not meet the target.
5. Replay regressions, run isolated integration tests, measure before/after and
   update architecture, verification and changelog documentation. Remove replaced
   paths rather than leaving parallel legacy behavior.

## Acceptance

- Fully observed, annotated pickup arrivals count exactly once, including equal
  amounts in different messages. Existing messages seed Start/Resume safely.
- EXP numerical uncertainty does not suppress independently verified pickups.
- True character/capture changes, pause and covered logs reject unsafe arrivals.
- Real coverage loss retains totals and establishes a fresh safe baseline.
- Gains/rates keep their two-second presentation cadence; clocks tick each second.
- Opening/scrolling a shop rejects old-page replies immediately. Hovering keeps
  loaded current-page labels. Inventory/equipped pricing and NPC exclusion remain
  independent.
- Aim for first clear-shop labels in 300–500 ms and typical completion under one
  second; report cold/warm timings separately rather than claiming this universally.
- Work queues, diagnostics and caches remain bounded; stationary shops do little
  repeated OCR. No individual market-price HTTP calls are introduced.

## Verification log

- Baseline evidence is private under `evidence/meso-observation-20261102-194132`
  and `evidence/meso-price-analysis-20261102`. No captures enter packages or Git.
- Implementation and automated validation are complete; live acceptance remains
  pending. No release package has been built or published for this work.
- First implementation checkpoint: 93 focused Python tests pass, covering the
  tracking panel, visual identity, native-worker transport, capture admission,
  pickup arrival matching and bounded diagnostics. Numerical EXP confirmation
  no longer blocks independently verified pickup jobs. A missing name proof
  holds that job; a positively different proof still holds the session.
- Waiting states now distinguish a covered log, delayed frame, restarting/timed
  out worker and unreadable character proof. A stale reading alone no longer
  claims that the log is hidden. Metrics remain in memory, with at most 64 event
  codes and 240 numeric timing samples shared by capture and the tracking panel.
- Native stage timing isolated two substantial costs: ordinary shop reads can
  repeatedly search a hovered description, and component recovery can recognize
  already-read digits twice more. The next checkpoint measures targeted removal
  of those costs. Scroll-tier picture protection and clipped-title refinement
  retain the optional native hover pass.
- Shop implementation now retains one complete page with byte-exact table,
  icon and rim pixels, keyed by capture generation and viewport epoch. Cache
  hits receive the current timestamp, omit stale hover titles and veto a tier
  beneath the current cursor. Clipped names still take the fresh hover path.
  Cache hits do not bypass Python's independent latest-frame source validation.
- Missing-line recovery can send one opt-in partial shop reply containing
  independently complete ordinary rows before the final result. Only shop-only
  requests use it; inventory requests and complete/cache-hit pages stay atomic.
  Both replies share the same immutable request, epoch and original timeout.
- Added the reported add-item-form regression to this pass. Known forms now
  treat the bounded current cursor footprint as unknown control pixels while
  requiring independent current native structure. Cursor masks cannot establish
  a new form. Only overlapping shop labels fade; live confirmation is pending
  because the user cannot currently reproduce the issue.

## Measured checkpoint

The complete Python suite passes **1,285 tests, three skips, 161.818 s**. All
**69 native image/proof/cache unit tests** pass. Focused real-native delivery,
component recovery and tracking-admission checks pass 32 tests. The form/UI/
annotation run passes 165 tests, including 30 cursor positions over controls at
five scales and the existing overlap-only, interruptible fade and closure tests.

The lossless 145-frame recording now also passes capture-result admission and
the tracking panel while an EXP numerical candidate deliberately remains
unconfirmed. Every job has a matching same-frame name proof; the ledger matches
the direct replay's 281 with zero gaps. This is **not** an annotated claim that
281 is the user's full correct income: the replay starts without the preceding
27-minute ledger and supplies verified game readiness in its harness. The
committed anonymized burst fixture separately establishes an exact known total,
including repeated amounts and duplicate delivery through production admission.

Native-only timing on the saved OBS shop frames, with bounded threads and other
host work present:

| Case | First useful reply | Final reply | Priced rows |
| --- | ---: | ---: | ---: |
| Cold reader/opening | 1,203 ms | 1,203 ms | 6 |
| Known unchanged full frame | 39 ms | 39 ms | 6 |
| Same page with recovery disabled | 21 ms | 21 ms | 6 |
| New page | 582 ms | 582 ms | 6 |
| Same page through a cropped request | 3 ms | 3 ms | 6 |
| Partially covered page | 384 ms | 615 ms | 3 initially; 4 after recovery |

The first measured before/after warm request dropped from 787 ms to 77 ms before
adding the whole-page cache. A new exposed page with component proofs dropped
from 1,495 ms to 755 ms. These individual measurements vary with cache warmth and
host load; they are not end-to-end compositor timings or a percentile benchmark.
Cold first recognition still exceeds the 300–500 ms goal. Current results do not
justify weakening identity/amount guards to force that target.

Remaining acceptance is an uninterrupted live training comparison and the user's
reported add-item case. Physical Windows gameplay/capture has not been retested
in this pass. The native binary was rebuilt locally for fixture testing;
installers, the installed package and publication remain untouched.

The updated **Lupin — tracking and shop preview** is running (PID 1925988).
SIGUSR1 handoff retained helper 846570 and its original start tick 5282269.
Settings were backed up before reload, the preview log is empty, and tracking
starts stopped for an explicit new session. An authorized read-only frame shows
six populated player-shop labels; live diagnostics record cache hits and recent
capture-to-reader delivery around 93–160 ms. This is a smoke check, not live
acceptance of pickup totals or the reported add-item edge case.

## Shop/inventory validation — 2026-11-04 source checkpoint

The audit reproduced complete native prices being withheld by the later
controller, including an avoidable first-container follow-up. Complete rows can
now establish the same submitted/current fixed-rim proof on their first reply.
Name evidence omits unused divider padding; a one-unit near-black quantization
envelope treats such pixels as ink without relaxing numeric proofs or exact
source comparisons. The saved four-price hover case now accepts all four on the
first reply, with no retry. Public native/observation integration checks five
literal listings and amounts, including the initial numeric metadata contract.

Inventory work runs before shop recognition/recovery. An opt-in early reply
requires a positively bound inventory source and keeps the original request,
deadline and pending worker until its final shop reply. Deferred shop data
cannot clear existing routing/observations. No extra OCR worker/model or network
lookup is introduced. Alternate OCR holds at most 32 exact title crops; source
authority is always fresh and competing variants retain their rejection rules.

Proof validation no longer allocates three full-display masks for small rim
queries. It tests the same excluded seven-pixel sampling lanes geometrically
and reuses at most four decisions per immutable proof/image revision/pointer/
mask combination. Pixel edits, new frames or changed pointers/masks require
revalidation. A paired one-frame measurement drops fresh validation from
21.762 to 11.056 ms and repeated checks from 20.938 to 0.014 ms. One cold native
inventory result becomes available at 147.20 ms before shop completion at
394.33 ms. These are isolated samples, not live compositor/CPU guarantees.

All 26 saved inventory cases now traverse the actual scheduler, native IPC,
capture filtering and GUI with a visually annotated oracle and no success
filter. Twenty positive cases and six deliberate rejections match with no
wrong-item annotation commands. The positive median is 185.6 ms, maximum
608.4 ms; three cases exceed 500 ms. Recognition fixtures retain original OBS
compression and painted labels. Fake market/media/annotation sinks keep this
separate from physical capture/overlay acceptance. The full suite passes 1,351
tests with three skips; 73 native tests pass. See [VERIFICATION.md](../VERIFICATION.md)
for evidence paths, remaining live/platform checks and publication status.
