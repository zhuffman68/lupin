# Shop recognition and price ownership

This document describes the current source implementation. It complements
[ARCHITECTURE.md](../ARCHITECTURE.md), the user-facing [README](../README.md),
and the dated evidence in [VERIFICATION.md](../VERIFICATION.md).

Lupin observes ordinary OS-captured pixels. It does not inspect game processes,
memory, game files or packets, register input hooks, or send game input. Nothing
in this flow makes an individual market-price request: accepted exact item IDs
use the existing full-market snapshot.

## Ownership comes before pricing

Player shops and NPC shops share much of their blue list palette. A readable
name, an empty column, a missing asking price, or a market reference cannot
identify which kind of window owns a row.

| Captured source | Pricing behavior |
| --- | --- |
| Verified player-shop listing | Use the listing's exact item identity and independently proved asking amount. |
| Description originating from that player-shop list | Refine an already established listing where allowed; never add a second description overlay. |
| NPC buy list, Buy Back list, or sell list | Exclude rows from market overlays, Prices cards, recent-item observations and watched-item encounters. |
| Description originating from an NPC list | Exclude it from market pricing. |
| Separately proved ordinary inventory/equipment window | Keep hover pricing available, including when its description overlaps an NPC shop. |
| Manual search or a selected Database entry | Use its explicit exact-ID selection, independently of screen recognition. |

The Database's named NPC-shop sources still show independently sourced NPC
purchase costs. Those are reference relationships, not live market overlays,
player asking prices or observed sales.

## Modules

| Module | Responsibility |
| --- | --- |
| `reader/src/shop_panes.rs` | Reject the native three-line Sold Items ledger before player-list selection. |
| `reader/src/shop_names.rs` | Recover complete current name/asking components on a hinted native table; the hint never establishes an item or price. |
| `reader/src/shop_cache.rs` | Reuse one complete page only with the same capture/viewport and byte-exact current table, pictures and rim; omit old hover titles. |
| `reader/src/tooltip_reader.rs` | Bind and read an inventory title before optional shop work; publish an opt-in independent inventory phase. |
| `price_lens/pixel_components.py` | Connect native colour runs in two dimensions with a work limit. Shared by NPC controls and the add-item form. |
| `price_lens/npc_shop.py` | Acquire NPC-window evidence, revalidate its stable controls, and enforce row/description ownership. |
| `price_lens/reader_source_check.py` | Run one immutable reply's control discovery and legacy-description preparation off the GUI thread; preserve phase order, cancellation and its original request deadline. |
| `price_lens/capture.py` | Bind recognition to immutable submitted frames, track current NPC state, filter replies, validate inventory source proofs, and schedule capture/reader work. |
| `price_lens/price_observations.py` | Accept individual current player rows and retain only independently allowed same-page presentation. |
| `price_lens/shop_rows.py` and `shop_browsing.py` | Own table guards, slots, asking-price retention and viewport epochs. |
| `price_lens/ui.py` | Remove conflicting player caches on NPC discovery, render accepted observations and request cached references. |

Shop-only requests can publish complete ordinary rows before missing-line
recovery finishes. The partial and final replies share one immutable submitted
frame, generation, epoch and deadline, and both pass the filters below.

Full-image NPC acquisition runs on a single bounded background worker. It uses
the original `find_npc_shop` pixel algorithm, with owned immutable source pixels
and that request's pointer/annotation masks. It never reads live GUI state.
While discovery is pending, capture can keep delivering frames and Qt can paint,
but the reader retains the same active request and does not submit another.
The exact saved reply is consumed before its buffered final phase; the local
reply buffer is capped at 4 MiB. Inventory-only phases without a shop candidate
still use their existing immediate source-bound path.

Pause, changed capture context, reader recovery and close cancel pending
discovery. Returning work must match the same request object and serialized
reply. Ordinary generation/epoch checks, latest NPC controls, independent
inventory evidence and current row/offer proofs still run before publication.
A worker failure drops the reply rather than masquerading as an empty NPC
result. Close does not wait for the worker and late callbacks cannot read the
closed process. This changes scheduling, not NPC ownership or pricing policy.

The same bounded stage can prepare up to two ordinary legacy-description bounds
when explicit native panel metadata is unavailable. Modern independently bound
inventory descriptions keep their original immediate path. `PreparedBounds`
contains source geometry only: the identical request object, exact source pixels
(including cropped submissions), exact title rectangle and complete annotation
mask tuple must agree before reuse. A prepared `None` is a verified geometry
miss for those inputs, not a new identity or an unprepared result. Different
inputs use ordinary discovery, and `source_verified=True` does not use this
preparation. Current-screen frame/title/source, NPC and offer checks remain on
delivery. Cancelled/failed work cannot publish a reply.

Title masks and dark-body/channel predicates use the original strict thresholds
in signed vector calculations. Batched rail samples preserve each pixel's
True/False/unknown result and the original stopping rules. Legacy colour search
batches only queried RGBA rows/columns, retains the ordinary path for other
formats, and limits divider batches to 90,000 queried points. These temporary
arrays release after each call; they are not full-display exclusion masks or
long-lived identity caches.

Shop-hover cyan-marker eligibility batches at most 256 candidates, 25 columns
and seven sample positions per candidate (44,800 positions). It preserves the
scalar threshold, signed differences, masks/unknowns, edge clipping, sample
phase, candidate order and final framed-bound validation. RGBA search uses a
borrowed source view; other formats keep their conversion path. Shifted channel
arrays are reused only inside one predicate call, never across images/frames.

With `progressive_tooltip`, a positively source-bound `inventory-primary` title
may instead publish a `tooltipPartial` reply before the shop reader runs. Its
`shopDeferred` marker means that the shop has not been read yet; it cannot close,
replace or clear the existing shop. Python validates its submitted/current
inventory evidence and NPC ownership normally. The final result completes the
same request; no second request is enqueued between phases. Ordinary or rejected
shop descriptions cannot use this early inventory path.
Once independently admitted, a modern inventory description remains visible
through transient OCR misses only while its current source/header/cell/title and
native panes still prove the same item. Pointer movement within that cell may
reanchor the panes after revalidating all proofs. This does not authorize a
shop-origin description, a new item or a fresh asking amount. The annotation
avoids both captured and predicted pane positions; see
[the stability record](BLUE_DESCRIPTION_STABILITY.md).
Two separately capped comparison descriptions may differ in width or align at
their fitted bottoms. Partial-frame sibling recovery retains its stricter
top/width constraints. Current-source continuity permits independently clamped
panes within the same cell, checking at most four positions per pane against
their current rails/caps and the unchanged primary title. Source/header/cell
changes still retire the reference; the comparison never supplies its name.
A description flush with the right edge can retain its capped frame when the
outer stroke is cropped and the native middle and inner strokes remain visible.
The submitted and current frames must show those strokes at the game or capture
boundary. An absent rail leaves that geometry unverified.
An unreadable source-bound title retries only its measured header, and an
explicit OCR retry reads that full header at two agreeing resamplings rather
than repeatedly recognizing a clipped first fragment. Exact catalog admission,
shop-hover suppression and NPC ownership stay independent and unchanged.
Inventory acquisition checks all six selected-tab positions. The same measured
source/header/grid/panel proof applies to non-equipment single descriptions;
they do not have to use the generic shop-hover path. A tab change invalidates
the old source token and requires the newly selected header to verify.
Bright selected tabs can be acquired from their remaining pink shape. The
same selection can survive a white pulse on another tab when that tab's
letter shape and the rest of the header agree. A blinking new-item outline can
transition between native gold and its plain cell bevel, with aligned exposed
rim anchors and exact icon-interior pixels. These allowances apply to decor
around an independently verified slot and title.
That proof can reanchor a first reply within the same source cell; its submitted
name/context remain separate from the independently checked current placement.
Native title-cache hits save recognition only, retain the original complete
name/relative area and cannot bypass these source, NPC or shop ownership checks.
Cached native results receive the new capture timestamp but do not establish
current offers by themselves: Python still checks all current source/amount
proofs. See [the performance record](TRACKING_AND_READER_PERFORMANCE.md) for
cache limits, scheduling and numerical diagnostics.

Complete component rows can establish their fixed table-rim proof from the
same submitted image, checked against the latest image, on their first reply.
This does not borrow an earlier page or bypass name, numeric or identity checks.
An unknown, covered or contradicted initial rim cannot establish this path.
The native reader exports name proof bounds without ink-free divider padding;
Python still rejects foreign pixels within the complete name and blank ending.
Ordinary near-black name ink has one additional 8-bit unit of palette
quantization tolerance, only below RGB 24. Those pixels count as ink, never
blank space. Exact current pixels, complete endings and cursor masks remain
required; asking amounts retain the original palette and numeric rules.

Inventory validation keeps at most four decisions per immutable proof, keyed by
Qt image revision, pointer coordinates and the complete exclusion rectangles.
Edited/new captures and changed pointer/masks require a new decision. Native
rim sampling intersects only its queried pixel lanes with exclusions, avoiding
full-display mask allocations. Neither optimization skips current-frame proofs.
Alternate title OCR caches at most 32 exact captured crops, including misses;
these are recognition results only, never cached source or item authority.

Shop name anchors retain at most eight classifications per reference raster
and exact exposed-pixel mask (at most 8 KiB per packed mask). Every captured
comparison still checks all exposed RGB bytes before reusing a classification;
changed letters/colours run the complete native palette/ink checks. A new mask
cannot borrow ink hidden by that mask, and blank bands remain unproven.
Byte-identical rows retain their templates only with the same exact identity,
position and intersecting exclusions. Distant exclusions cannot alter a row's
mask. This avoids repeatedly classifying stationary shop letters on the GUI
thread without caching current offer or viewport authority.

A faint cyan core may propose a panel only when ordinary complete markers fail
to locate one. The source header/slot, complete cap/corners, full-height rails,
dark body and bright title must all remain present. Recognition then uses that
independently framed title lane; a partial marker never authorizes contrast
repair or removal of leading characters. A pointer inside a description cannot
turn a covered inventory cell into its source or reopen generic-title fallback.
Cap discovery checks a bounded set of alternatives when an earlier horizontal
stroke fails the complete-frame checks.

### Inventory next to shops

The reader locates the hovered slot using the tab header, a 36-pixel column
pitch and a 34-pixel row pitch at native size. Both axes exclude the gap.
Near-white tab changes account for rounding. The selected tab, control
pixels, exposed item interior and primary title still have to agree. At 1×,
a captured hand can lag its reported position by a few pixels. Rechecking
the cell with both independently verified hand locations can preserve the
card during that motion. It cannot transfer the price between slots.

### Add Item and moved shops

A shop can move independently of its **To Sell** dialog. Search near the
current shop and its measured label column, including labels shifted left
at the screen edge. Ignore Lupin's paint when checking form structure.
A price label cutting off the start of a pink strip cannot provide its origin.

- With three complete bands, verify the exposed paper, fields and footer.
  When controls are covered, require native caption ink and connected frame
  strokes. Three narrow left fragments also need this independent proof.
- When prices hide the heading and pink column, look for three outlined
  input fields at 20-pixel spacing adjusted for scale. Check the vertical
  ends, dark top edges, light interiors, exposed orange footer and both
  right and bottom rails. At reduced scale the white rail can be lost.
  Only the outlined-field path accepts the remaining paired edge and bevel.
- **Sell in bundle** changes the third entry field between white and
  disabled gray. Wide labels may leave only a few pixels of each field.
  For these narrow strips verify both end corners, the interior and outer
  trim on every field, both footer buttons and both physical rails.
- A partial pink column can also be located from exposed footer controls
  and both rails. First detection through this path requires heading ink,
  all three pink fragments, all three fields and both buttons. An already
  verified form can move using the three fields, a button and both rails.
- If capture omits our labels, a complete native control grid and both
  physical rails can override the reported masks. A wholly hidden dialog
  with no independent cues stays unconfirmed.

Only a previously verified form can ignore cursor pixels. For up to 200 ms
after confirmation, an obstruction at the same location can leave one
pink strip, two fields, a footer button and both frame rails visible.
Missing structure or contradictory controls end this hold immediately.
A fresh shop read is required after closure. Changes in label position
recalculate the fade throughout motion and at rest. Only overlapping shop
labels dim. The original observations, history and other cards are unchanged.

The native reader can recognize text in an NPC list because the palettes are
shared. A name-only reader result is not an exemption from NPC filtering.

## Acquiring an NPC window

`find_npc_shop` operates on the immutable source image used by a reader request.
A native table rectangle may bound the search, but supplies no classification
authority. The search extends on both sides so a hint from the right-hand sell
column still includes the left-hand Buy and Leave controls.

The detector finds orange button components in two dimensions. Vertically
overlapping orange scenery cannot merge unrelated controls into one global
row band. Candidate pairs establish the scale from their horizontal separation.
The native interior is checked within a bounded vertical offset of the measured
button components to accommodate bevel/capture rounding.

Initial acquisition requires the complete, exposed native arrangement:

- The paired orange Buy/Sell controls and green Leave control above Buy.
- The white wallet-field rails, excluding its changing digits.
- The connected red divider and independent bevel samples from both headers.
- Both category strips, accepting their native neutral and pink colours without
  requiring any particular selected tab.

All and Buy Back are both valid left-tab states. Equip, Use, Set-up and Etc. are
all valid right-tab states. Their contents may be empty, populated, scrolled or
selected. Tab highlight, item names, portrait animation, wallet value and list
contents do not enter the reusable control samples.

Lupin-owned annotation rectangles and bounded captured/current cursor footprints
are excluded from evidence. A masked control
is unknown; our own text/background cannot supply native proof. Initial
acquisition does not accept unknown required controls. A completely obscured
NPC header cannot be newly classified from its blue rows alone.

## Revalidation and uncertainty

`NpcShop` records the measured bounds, scale, stable control rectangles and their
captured pixels. Revalidation first compares only those small rectangles. If
they remain byte-identical, no full discovery scan is needed. If they differ,
the same bounded native predicates are checked again in the measured header.
These classify window geometry; they do not relax item-name, icon or amount
proofs elsewhere in the application.

| State | Evidence and behavior |
| --- | --- |
| `present` | Every stable control/frame check is current. Keep both NPC lists excluded. |
| `unknown` | Required pixels are covered without exposed contradictions, or one check is damaged while at least six other checks remain positive. Retain exclusion of the previously proved bounds, without authorizing any item or player-shop context. |
| `absent` | The header is entirely outside the captured image or sufficient exposed controls contradict the old window. Release its bounds and capture-only fingerprint. |

There is no timer that promotes unknown NPC rows into player rows. Uncertainty
can persist while the controls remain covered; exposed contradictions release
it. Closing or moving the window normally contradicts several stable checks.
A moved NPC is acquired afresh from a subsequent submitted frame, rather than
moving an old exclusion based on a guessed drag distance. Resetting the capture
area/source clears the NPC state with the other recognition state.

`PixelReader.observe_shop_frame` revalidates an already known NPC before the
captured image reaches the UI. It does not discover NPCs across the full frame
on every capture. Discovery runs when a submitted price result provides a shop
candidate or a found ordinary description. An inventory-only result does not
trigger a new full NPC search: it must still pass complete source/header/cell/title
validation, and any already known NPC exclusion still applies. `npc_shop_changed` emits only when excluded
bounds enter, leave or change; tab and list changes do not repeatedly advance
shop epochs or rebuild the Prices page.

## Submission, current frame and late replies

A pointer inside the saved shop rectangle does not establish foreground
ownership. With inventory reading enabled, `inventory_only` probing there checks
for an independently source-bound inventory primary before any description may
publish. The request includes its header instead of clipping it to the shop ROI.
Ordinary shop descriptions stay shop-only. An early inventory reply excludes the
shop-partial phase; otherwise ordinary rows may use progressive shop results.

An exact negative cache covers the native source-header search area, pointer and
image dimensions. It skips repeated absent-source work only for unchanged search
pixels. A source waiting for its description is never cached as absent. Header
changes outside the table invalidate it too. This cache supplies no item/offer
proof and is cleared when area context resets.

Each reader request owns its source frame, pointer, crop coordinates, capture
generation, shop epoch, annotation rectangles and deadline. NPC handling checks
the submitted frame and current frame separately:

1. Reuse or acquire NPC proof in the submitted source. Old NPC-owned rows remain
   excluded even if that shop closed while OCR was running.
2. Revalidate the current NPC context against current pixels, accepting a newly
   acquired source context only if the latest header supports it.
3. Filter NPC-owned rows before creating player-shop routing context or emitting
   observations. Current NPC bounds also block old player rows beneath them.
4. Apply the ordinary viewport-epoch rules. A late shop reply cannot revive an
   older page or invalidate independently current inventory proof.
5. Validate any inventory source/header/slot/title against both submitted and
   current pixels, then apply description ownership.

The source pointer is converted using the immutable request crop; the current
pointer uses the same source coordinate system. Price-row exclusion uses native
table bounds. Description exclusion follows its source pointer and independently
validated source proof, rather than where the description happens to be drawn.

A raw `inventory-primary` metadata flag cannot bypass NPC exclusion. Inside NPC
bounds, bypass requires an actual `TooltipAssociation` with a validated ordinary
`InventoryHeader` and the pointer in its bound source slot. Outside NPC bounds,
ordinary description validation continues normally. A legacy association without
the explicit header proof cannot override an overlapping NPC source.

## Cache and UI cleanup

On entry into verified/uncertain NPC bounds, capture clears any overlapping
cached player-shop routing rectangle. The UI retires overlapping player
observations, resets their table/row/offer recovery caches and advances the
viewport epoch once. It paints removal before subsequent card layout. A
same-position NPC cannot inherit an earlier player shop's blue frame proof.

The measured NPC list region may be fingerprinted to avoid unnecessary reader
work. This rectangle is strictly a capture optimization. It is never returned as
player-shop context and never supplies an asking amount or item identity.

After exclusion, NPC rows do not reach native-availability promotion, exact-ID
market demand, watched encounters or recent-item observation. Existing history
is not deleted just because a later NPC sells an item with the same name.
Independent ordinary inventory/equipment observations still use those paths.

## Work limits and regression checks

The detector rejects search regions over four million pixels, examines at most
128 button candidates, and bounds each candidate's vertical refinement to three
scaled pixels. The shared component helper stops after 65,536 colour runs.
Repeated known-window checks use small static samples; no new OCR model,
background scanning thread, API polling loop or individual-price call is added.

Core regression coverage is in `test_npc_shop.py`, `test_pixel_components.py`,
`test_shop_viewport_capture.py`, `test_capture_requests.py` and
`test_shop_ui_identity.py`. It includes all left/right tab combinations,
empty/populated transitions, detection from either column, unrelated orange
scenery, supported raster scales, unknown/recovery/closure, late replies and
independently proved inventory overlapping NPC bounds. Public player-shop
fixtures remain negative NPC-classification checks. Add-item-form tests cover
the shared component helper's other caller.

OBS replay is useful for sequence, visible failures and robustness checks.
Compression changes exact RGB values, so it does not replace lossless source
fixtures or live acceptance. Keep private recordings/screenshots under ignored
`evidence/`; do not package them. Run GUI/native-helper tests with fresh isolated
Xvfb, D-Bus and HOME/XDG state as described in [DEVELOPING.md](DEVELOPING.md).
Record results and physical-platform limitations in [VERIFICATION.md](../VERIFICATION.md).
