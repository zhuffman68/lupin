# Lupin architecture

Lupin compares market prices, tracks EXP, mesos and item pickups, and includes a searchable database for MapleStory Classic World.

## Update schedules

The 1.0.13 desktop app runs three independent data checks. Current market
references refresh on launch and every 30 minutes. Historical prices use
the shared daily archive. The local Classic World database checks its own
manifest on launch and every six hours. None of these installs a desktop
release. The separate [application updater](docs/UPDATES.md) uses signed
package metadata and asks before installing. After this upgrade, starting
screen reading opens the new helper with adaptive pickup sampling.

## Observation boundary

Game observations come only from ordinary OS-shared screen pixels. No game-process discovery, handles, memory, files, packets, rendering/input hooks or game input are used. The annotation canvas is an independent input-transparent window. OS cursor coordinates position inventory cards. Windows shortcuts use RegisterHotKey; Wayland uses the GlobalShortcuts portal and X11 uses passive grabs for the chosen chords.

Screenshots remain local. Market downloads contain public market data. Image downloads use exact catalog IDs.

## Processes and data flow

```mermaid
flowchart LR
    OS[OS display capture] --> Stream[Persistent capture helper]
    Stream --> Reader[Frame scheduler and Rust OCR]
    Reader --> Identity[Visible name, category and exact-ID artwork]
    Identity --> UI[Prices and independent overlays]
    Snapshot[Full-market download] --> Cache[(Local snapshot)]
    Cache --> UI
    Search[Search and watched items] --> Cache
    Images[Exact-ID item images] --> Search
    Reader --> Tracking[EXP and pickup ledger]
    Stream --> Pickups[Crop-only pickup reader]
    Pickups --> Tracking
    Tracking --> UI
```

The main Qt process owns settings, layouts, market state and session accounting. Capture and annotations use separate helpers. The Rust reader accepts only local RGBA/PNG input through its own JSON stdin/stdout. All portal callbacks enter the Qt GUI thread through signals.

Detailed item views rebind exact-ID data into a retained summary/tab shell.
`item_overview.py` separates pure fact projection from reusable, lazily allocated
fact cells. Prices keeps at most one retired detailed shell and four compact
shop rows, hidden outside the active view with asking rows cleared and external
demand released. These objects are a GUI allocation pool, never a source of
current identity, observations, offers or overlay authority. Rebinding replaces
item-specific rows/state and releases the previous item's listing interest;
animation snapshots retain the departing card's pixels and normal durations.

`background_job.py` owns cancellation-guarded jobs: at most one running and one
latest pending job. `SnapshotGeneration` and `JobResult` carry owned results back
to Qt. Snapshot validation/persistence has an independent bounded worker, so a
slow catalog network request cannot delay a completed market refresh. Qt adopts
a complete generation without exposing partial rows. Market availability
uses its own bounded job and a single name projection, then checks the current
manifest during confirmation. Drop navigation projects relevant identities and
release evidence in one read transaction. Workers do not mutate live snapshot
dictionaries.

`inventory_probe.py` stores only a bounded exact negative source-header discovery
for a particular pointer/image geometry. It permits cheap unchanged-shop reuse
without letting a shop rectangle suppress a foreground inventory. Candidate
inventory sources still need fresh primary/header/cell/title proofs; ordinary
shop descriptions cannot use this path.
Source acquisition checks every one of the six measured selected-tab positions,
so consumables, scrolls, setup items and materials use the same current inventory
binding as equipment. Header/control proof, rather than an item name/category or
market coverage, establishes the source. A tab change reacquires those controls
and changes the source token.

`reader_process.py` owns lazy startup, three bounded recovery retries, and
three-minute idle release after capture is paused. Loss revokes the submitted
request/generation before restarting only our reader. `process_lifecycle.py`
retires explicitly owned processes in parallel without GUI-thread waits. The
same shared timer retains frame directories until every native, screenshot and
pickup writer has exited, including already-retiring pickup processes. A
transient filesystem lock is retried during the final drain/exit; it cannot
raise through GUI shutdown or leave a permanent polling timer. The
entry point drains them with a shared final budget and joins cancelled background
workers before releasing installer IPC. Screen-sharing handoff remains separate.

## Capture and recognition

Identical overlay states are coalesced, while repeated GUI authorization sends
an at-most-once-per-second heartbeat on an idle helper pipe. The canvas refreshes
its five-second watchdog without rebuilding rows or restarting motion. No
independent sender timer keeps obsolete labels alive when GUI updates stop.
Fresh empty state stays hidden; a valid repeated state may restore rows after a
temporary watchdog expiry. Heartbeats never advance paint presentation IDs.

`TooltipReference.current` retains an established description price only while
its latest title/native-panel proof remains valid. Modern inventory references
also require their source header/cell and both native panes. Missing OCR metadata
cannot discard that independent current proof, and a conflicting fresh OCR guess
cannot replace its exact ID. Within-cell movement may translate pane geometry
only after all those checks pass again; it does not supply new identity evidence.
The canvas protects both captured and predicted pane positions and uses the
proved source cell as its pointer region. Generic descriptions retain their
existing pointer tolerance, while clicked item-link windows remain pointer-
independent with a current title proof. Shop-list descriptions never create
another price label. See [blue-description stability](docs/BLUE_DESCRIPTION_STABILITY.md).

First inventory replies use the same bounded current-pane reanchoring as retained
references. Capture preserves the submitted context for name resolution and
availability, while the GUI adopts a separately verified current context for
placement. First-result reanchoring never changes the source item/cell. The
native `MarkerTitles` cache stores at most 16 complete framed title lanes, with
exact bright-ink RGBA and dimensions and an original relative result rectangle.
Every hit still requires current source/panel admission. Cold/changed titles use
the ordinary marker reader; marker-free titles keep their existing double-read
policy. The bounded proof-decision cache also stores fixed rejection stages so
numeric diagnostics do not repeat current-pixel scans.

Linux retains its approved PipeWire/portal sharing session. SIGUSR1 hands the capture helper to a replacement UI without another chooser. Normal Quit ends sharing. The explicit KDE screenshot fallback remains available for troubleshooting.

On Wayland the requested rectangle in a stream packet identifies the
subscription. A portal can supply a different monitor at the same resolution.
The helper reports `workspace_cropped` alongside each Linux image. The client
keeps that flag paired with the newest packet through throttling and clears
it on reselection and disconnect. Older helpers leave the flag unknown.

For a passed-through single display, `SharedDisplayCheck` can reconcile the
local overlay origin when the visible Lupin panel occupies another output.
The panel's reported screen must match the frame size. The current wordmark,
Hotkeys button and display selector must all match the same panel location
in two fresh frames at least 400 ms apart. Unknown metadata, cropped workspaces,
overlapping screen geometries, hidden panels, manual crops and running or
paused Training sessions skip this correction. Unsuccessful searches back off
to one per minute. The check uses only the existing share and Lupin's own UI.

On confirmation, the UI saves the corrected display, clears the old pointer
and label sources and starts a new reader generation on the existing
subscription. Blocking the dropdown signal avoids the ordinary manual
selection path that ends the share. No display is inferred from cursor
location alone. The previous helper remains usable until an ordinary restart.

Windows captures the selected OS display with `QScreen.grabWindow(0)`, using desktop GDI rather than Direct3D desktop duplication. It never obtains a game window handle. The dropdown contains real displays; geometry changes update the selected display. Full-frame capture runs at most ten times per second. Supported unscaled Windows desktops can supply one extra bounded pickup sample between full frames. Capture pauses without demand and skips work while its local output is busy.

Frame dimensions and local buffers are bounded. The client drains packets and
retains one newest owned raw packet, constructing an owned QImage at delivery.
New clients advertise their consumer frame rate (normally 6.67 Hz); a new helper
uses the highest active demand up to 10 Hz. Old helpers remain compatible.
Superseded frames are discarded. Pause/display changes clear pending delivery.
Linux retains its portal session at a reduced capture limit; Windows also stops
its grab timer. Actual backend power savings require physical measurement.

`SubmittedRequest` in `reader_request.py` captures each job's mode, implicitly
shared source image, pointer, crop/analysis coordinates, generation, relevant
shop or tracking epoch and timeout deadline. Result handling uses that submitted
context rather than mutable current-frame flags. EXP-only work does not consume
an unread shop sequence. `PixelReader.request_rescan()` requests newest-frame
work without changing the deadline of an already running request.

Price requests can carry an app-owned cancellation marker path. Positive viewport
changes mark obsolete shop work; native recognition checks between stages and
component rows. Its explicit cancellation response schedules newest pixels and
never supplies replacement identity/offer evidence. Ordinary pointer movement
does not cancel in-flight OCR. Native tooltip association borrows the original
frame and owns only its analysis panel. The pinned vendor is unchanged; its
fallback reader initializes only when used.

New shop/viewport work receives the next primary-reader slot while the previous
EXP submission was less than 2.5 seconds ago. Ordinary work on an open shop
yields after 1.6 seconds. During training outside shops, due EXP reads keep
their one-second interval ahead of ordinary price discovery and its throttle.
These are scheduling bounds between jobs. Only the newest pending image is
retained. The primary reader limits Rayon/OMP to two
threads and RTEN to one; the pickup worker remains independently single-threaded.

`reader/src/shop_cache.rs` holds at most one complete page, bounded to one million
pixels plus row/component metadata. Capture generation, viewport epoch and the
explicit current table hint must agree; all table, picture and four-pixel rim
pixels must match exactly. Full-frame and cropped requests can reuse the same
absolute table. Current cursor coverage can veto a cached tier, old hover titles
are removed, and clipped names use fresh recognition. This saves OCR, not source
validation: Python still verifies every returned row against the latest pixels.
`shop_area` carries known geometry even when `shop_recovery` disables unnecessary
component work. Missing generations/epochs or incomplete pages cannot hit the
cache. Changing a name, price, icon, rim, source or viewport forces recognition.

Opt-in `progressive_shop` requests may receive one `shopPartial` JSON reply with
complete ordinary rows before missing-line recovery finishes. Complete/cache-hit
pages and inventory requests remain single replies. Both phases retain the same
`SubmittedRequest`, epoch and original deadline; neither advances old-page
authority or opens a second request. Late phases go through the same current
source/NPC/viewport checks as ordinary results. Native `readerStages` reports
numeric shop/component/tooltip timings separately from capture-to-result latency.

`ReaderSourceCheck` pairs one background pixel job with that exact request and
serialized reply. It prepares NPC controls and, when ordinary native descriptions
lack explicit panel metadata, at most two source-only legacy bounds. It retains
the original deadline and phase ordering. `PreparedBounds` can be consumed only
with the same request object, exact source pixels, title rectangle and full
annotation-mask tuple; a prepared miss avoids repeating that search. Changed
inputs use ordinary discovery. The UI still checks latest pixels, source/title,
NPC ownership, viewport and current offers, and the stronger source-verified
geometry path does not use this preparation. Cancellation/close releases demand
without waiting for the worker. No idle scan or persistent geometry cache is added.

The visible bottom status bar and static frame evidence locate Classic World. FPS and movable minimap placement are not anchors. Shop/tooltip pixel fingerprints avoid repeated OCR and preserve proven identities through modest movement and occlusion. Equipment names include gender/stat/tier evidence; ambiguous IDs remain unresolved.

Only a missing, uncovered shop price triggers the price-resampling retry. A cropped shop passes through the unchanged strict upstream reader at two resamplings. Recovery requires agreement on exact name, row position, quantity and the complete meso amount. Existing prices are never overwritten. An eight-patch pixel cache also remembers failures. Ordinary list reading skips the optional description search unless the pointer's clipped/hidden title needs refinement or a scroll picture needs occlusion protection. The pinned Minerva revision and OCR model are unchanged.

`reader/src/shop_names.rs` recovers independently readable native lines across
unread slots on a verified table, including neighbors touched by a description.
The request supplies only known table geometry; fresh compatible row positions
establish its grid. Broad native slot dividers refine each exposed row's top
independently, so horizontal table-crop rounding does not accumulate into a
vertical error at the bottom of the list. The thinner name/asking separator
cannot establish a slot. An unrelated palette-compatible window, such as Sold Items,
cannot veto independently proven current components on that table or supply its
grid, rows or hover identity. Native blue/orange text needs visible ink and a complete
ending before a cursor/pane interruption, with agreement at two resamplings.
An explicit native ellipsis may use its smaller natural margin only after both
reads agree on the literal marker and the current pixels contain all three small
aligned dots. Exact catalog-prefix rules still decide identity; arbitrary cut
prefixes do not gain a match. Ordinary asking-line margins and number guards are unchanged.
Complete current ordinary rows reuse their strict full-currency/font-width read
to construct numeric text, then export independently checked current numeric
shape/ending proofs. They do not run two redundant digit OCR passes. Missing
amounts still require two agreeing independent reads. The 96-line component
cache evicts one oldest entry at a time rather than clearing all current lines.
Each recovered name has `nameArea`; an independently readable asking line has
`priceArea` and must pass strict quantity, grouping and measured-width checks.
Otherwise the row is `nameOnly`, with a null price and no inferred tier. The
fallback neither reads description text nor guesses a hidden name or number.
The glyph cache holds at most 96 successes/misses and work is limited to 24 slots;
it adds no weights or runtime dependencies.

Name proof rectangles omit only the ink-free outer divider padding retained by
OCR. Complete first-reply components may establish their own fixed table-rim
proof from submitted and latest pixels; they do not need another recognition
pass merely to populate the table guard cache. Changed or wholly hidden rims,
incomplete names/numbers and ambiguous exact identities still fail.
Near-black ordinary-name pixels below RGB 24 allow one extra quantization unit
at the native palette boundary and are counted as ink. This cannot hide changed
source pixels or shorten the blank ending. Numeric/asking proofs stay strict.

Asking recovery reads the complete quantity, "for" and canonical grouped amount;
the currency word supplies no authority. Both OCR resamplings must agree.
`priceArea` and `priceValueArea` cover the same numeric glyphs and an independently
visible native termination boundary; `priceText` is only `Q for N`. A final group
of three digits requires a blank next-comma footprint, including its descender;
short amounts require a whole next-digit advance. Measured font advances, digit
shape and full core width prevent a clipped continuation or skinny last digit
from masquerading as a complete amount. Joined zeroes retain their separate
measured cells instead of requiring one disconnected ink run per character.
Python independently validates those
rectangles, grammar, text/value equality, native pixels and exact submitted/latest
components. Every mask over numeric ink rejects the amount. This check runs even
when a broader masked row proof matches; page changes discard all prior amounts.
Later visible slots can establish the bounded native row-grid phase when the top
slots are sold out. Current complete ordinary-reader results are not downgraded
merely because optional component recovery cannot reproduce them.

Cursor exclusions match the native inventory proof's 32 by 37 pixel footprint,
six pixels left and seven above the hotspot, scaled with the native UI. Actual foreign pixels remain
invalid outside that envelope. Container checks sample the fixed inner bevel,
not the external shadow or scenery; a character animating behind a shop cannot
make its complete page repeatedly disappear.

Orange-selected component recovery uses the native selection's antialiasing
range and coloured name/price separator. Only bounded outer scanlines may accept
a separately measured native bevel: a broad, uninterrupted prefix must match its
known background palette. Real dark text and unknown popup pixels are retained,
not erased. The Python component check uses the same normalization and the
reader's rounded 8-bit `<160` ink cutoff, so a faint antialias fringe cannot add
a spurious glyph column beyond an exported complete-line proof. A selected row
can therefore be read on a fresh scrolled page without borrowing its old price.

Cached snapshot deliveries for a newly read page are batched into one control
panel update. The annotation helper receives complete references before the
heavier card/history layout. No per-item network call is added. Positive market
values below one display as `<1`, retaining their original numeric comparison.
Single-item inventory/equipped annotations protect their independently verified
native panel (or at least the current title when no panel proof exists), as well
as honoring the game bounds. They cannot follow the pointer across their own
next-read frame/title evidence. Paired inventory cards retain their additional
source-cell, header and comparison guards.
During a brief OCR bridge, independently present retained panel geometry stays
protected even when no new title proof is produced. This is placement evidence
only; it never supplies or changes an item identity.

`PriceObservations` checks component rectangles against their row and submitted
read extent. Native ink, a natural ending, exact submitted/latest pixels and no
mask over semantic glyphs establish component authority. A masked blank tail
cannot invalidate an otherwise complete line; blocked titles or number prefixes
remain unknown. A broad native separator at the top edge may account for OCR's
one-pixel ascent offset; its pixels still match the newest frame exactly, and
isolated white caption/description pixels are not separators.
Independent shop guards and exact catalog resolution remain
mandatory. A covered icon or old popup cannot resolve an ambiguous rescued row.
Loaded identity-only rows survive later misses without acquiring a current offer.
An earlier same-page/slot/exact-item asking amount is retained separately for
presentation; restoring name-only pixels cannot promote it to a fresh offer.
Scrolling clears this amount with the old page. A complete asking read replaces
the name-only row in place.

The UI requests recovery for a pending page, any unknown row or a name-only row
whose asking line remains unread. A verified description touching the table also
keeps this bounded path available: a known subset is not proof that the ordinary
detector returned every occupied slot. Complete pages without a pane skip it.
Unchanged stationary shops no longer repeat description OCR on a 200 ms timer;
pixel changes, pointer changes, explicit rescans and periodic game-location checks
still schedule work. Description geometry uses bounded batched stroke checks
equivalent to the scalar predicate. An unchanged recognized name rectangle may
reuse its panel only while its existing description proof matches both the
submitted and latest images; moved/changed/unverified descriptions are searched
normally. Market references still come exclusively from the shared snapshot.

`tooltip_source.py` gives native item titles their own bounded pixel proof.
Inside an independently present description panel, bright white/colored glyph
positions and colors stay exact while its dark translucent background may vary.
Changed letters, new bright occluders, lost panels and insufficient exposed ink
invalidate the proof. Without panel evidence, matching remains byte-exact.
This does not relax shop-row, item-icon or asking-price source checks. Inventory
associations reuse this title proof, retaining exact source-cell and interior
header/frame guards, with the bounded native decoration rules below.
For that independently bound path only, byte-exact opaque glyph cores anchor a
bounded antialiased fringe whose blended edge colour can follow scenery behind
the panel. Added/moved/recoloured opaque strokes, foreign bright pixels and
erased edges still reject the title, including inside annotation/cursor masks.
The GUI reuses the same immutable association title. It checks the captured
and current hands and the applicable annotation masks. Historical shop cursor
positions cannot obscure a newly verified inventory title. A blocked first
read drops its stationary fingerprint so that the next fresh frame can retry.
The annotation process reports its settled rectangles after the last retiring
label fades or the last position animation ends. This releases invisible masks
even when later updates consist only of heartbeats. Generic and shop titles
retain exact bright ink and the normal shop cursor history.
Rust measures inventory slots relative to the verified inventory header.
The first cell starts at (7, 48). Five columns advance by 36 logical pixels
and six rows by 34. Each 32 × 32 cell uses rounded absolute endpoints.
The four-pixel horizontal gaps and two-pixel vertical gaps remain outside
the slot. This keeps the orange highlight at the boundary on lower rows.

`inventory_pixels.py` and `reader/src/inventory_pixels.rs` agree on the native
selected-tab white pulse. Version-three exports include an explicit `sourceTab`;
only that verified path uses an immutable `InventoryHeader` rather than a raw
header hash. A per-pixel distance-from-white fit allows an eightfold change,
or up to fourteenfold when the brighter pixel is within 30 RGB levels of
white. A near-white nonzero distance gets half a quantization level of
rounding tolerance before multiplication. Pure white stays strict.
Inactive tabs and peak flashes also need coherent brightness along
each scanline so letter shapes survive. At the raster edge that test can remove
a shared contribution from the stationary inventory paper. Cold discovery can
fit the same tab sprite from the small residual red and blue differences of
near-white pink. Enough visible pink must remain to identify one selected tab.
Caption, buttons and surrounding header pixels stay exact outside the rounded corners
and one physical pixel of tab raster fringe. Missing or changed selections,
erased letters and unrelated paint reject the source. Older metadata
retains its strict guards. The cell interior remains byte-exact outside the
cursor; changed outer rim pixels may remain native gold in both frames. An
inset native gold scanline can additionally prove the adjoining blended edge,
including a weapon tip crossing it. Dim rim phases can supply anchors when
both colours fit the same resampled bevel and enough aligned, exposed pixels
change in the same direction toward or away from gold. Changes stay within
two scaled edge pixels and a separately supported physical fringe at resized
scales. At least 16 scaled interior pixels must be exposed and match exactly.
At 75% scale the top row alone can fit a quarter-strength bevel against
stationary paper when at least eight aligned exposed pixels change together.
At 1×, a full vertical line of gold can replace up to four black quantity
pixels in the lower half of the left edge when the other exposed pixels
match the native bevel and supply at least eight anchors and 80% coverage.

Tooltip corners require two current strokes in a three-sample lane at each end,
plus a terminating cap and both complete side rails. A single background pixel
can no longer erase a corner; a short inventory divider through the header
cannot replace a full rail. Failed candidate rails continue the bounded search.
When stacked shop labels leave fewer than four samples below the name,
the inventory detector can propose a rail from exposed strokes at title height.
This path requires a terminating cap and independent proof of both rails. If
a sparse side check has fewer than four exposed samples and no contradicting
pixels, Rust and Python sample the exposed side at half the usual spacing.
The denser check needs at least four samples and every exposed sample must
match. If a scenery edge leads past the actual bottom of a masked panel,
the reader can retry a shorter height only at a second closed horizontal
rim with both corners, both incoming sides and a visible break below.
It then repeats the entire side check. Fully covered rails remain unknown.

Known Lupin annotation rectangles travel with the immutable submitted request
in source-image coordinates. The reader clips them to its analysis origin and
treats those rim samples as unknown, requiring independently exposed samples
on both sides and both corners. It masks that paint out of OCR so Lupin's own
item names cannot become game titles. Python validates the submitted frame with
its submitted rectangles and each latest frame with the current rectangles;
fully hidden rims/corners and changed native title/source/header evidence still
fail. These geometry masks do not excuse source-cell or header pixel changes.
Stationary tooltips reuse the proof instead of repeating OCR for scenery changes.
Repeated validation of that immutable proof uses a four-entry decision cache
keyed by image revision, pointer and exclusions. A new/edited capture or changed
mask/source position cannot reuse an earlier decision. Frame sampling tests
exclusion intersections at the requested rim lanes rather than creating masks
for the full display on each check.
An ordinary unbound popup must also stay near the submitted pointer's source;
far-away clicked/pinned descriptions retain their separately verified path.

`reader/src/tooltip_reader.rs` runs inventory recognition before shop work.
Opt-in `progressive_tooltip` requests may publish one independently proved
inventory result (`tooltipPartial`, `shopDeferred`) before their final shop
result. Capture preserves the same immutable request and deadline; the early
phase cannot replace shop routing or observations. UI admission skips shop
mutation for this phase while checking inventory/NPC ownership normally. Shop
and inventory partial modes are mutually exclusive. Alternate title readings
retain their ambiguity/role checks and a 32-entry exact-crop recognition cache.
The current title lane can span up to 2,048 physical pixels, with a separate
81,920-pixel work limit. The marker cache stores a bit mask and the exact
bright glyph values. Full-lane OCR still requires two agreeing readings.
A small cyan core or dark warm background beside a bullet can propose
a framed title for the inventory pane lacking a clear marker, including
when its neighbour already has a complete marker. The second pane must fit
the comparison layout. These proposals require a complete cap, both rails,
dark body, visible text and the source checks. Two reads of the pane's own
glyphs must agree. A short 20–39 pixel crop requires a semantic title, current
inventory header and slot and one exact catalog entry. The 40-pixel minimum
remains for ordinary popups and permanent availability evidence. A pointer inside the native description
cannot fall back to pricing the inventory cell beneath it. Cap discovery can
continue past an incomplete earlier candidate, with at most eight caps per rail
hypothesis and the existing rail/corner/body checks.

Shop viewport epochs authorize shop rows, independently of current inventory
proofs. Capture discards stale shop/hover fields, preserves newer shop caches and
queues a bounded rescan, then validates an independent tooltip normally. An old
shop-only miss cannot clear a newer inventory card, and removing a stale shop
hover cannot turn its description into an inventory reference. Shop-row retries
do not prevent independent inventory processing. A lost container clears cached
shop routing before reacquisition so its old rectangle cannot block inventory.
Replies are accepted per row: a late or inconsistent slot cannot discard
independently current neighbours. A partial ROI reply publishes complete rows
while scheduling its full-frame retry. An independently complete component can
survive a changed nonsemantic tail, but changed name or numeric ink still fails.

`reader/src/shop_panes.rs` keeps the separate sold-items ledger out of listing
selection. Rejection requires its native three-line purchase/summary grid and
following cell geometry, rather than a heading or item-name blacklist. Purchases
remain recognizable when the totals are outside the viewport. It masks only
the proven ledger in a copied shop-selection frame, with at most two retries;
the original pixels remain available to inventory and generic descriptions.

`npc_shop.py` classifies the complete NPC window from either column, using paired
native controls, wallet rails, both header bevels, the divider and tab-strip
structure. All/Buy Back and every right-hand tab may be empty or populated.
`pixel_components.py` provides the bounded two-dimensional control detector
shared with the add-item form. Reusable samples omit active tabs, portrait
animation, item rows and wallet digits. Known contexts distinguish present,
unknown and absent: uncertainty preserves exclusion, never player-list authority.

Capture revalidates known bounds before publishing frames, filters submitted and
current NPC-owned rows before player routing, and emits `npc_shop_changed` only
for geometry/ownership changes. The UI immediately resets overlapping player
recovery caches and repaints. NPC-owned descriptions are excluded after ordinary
inventory proof validation; an overlapping independent inventory needs its actual
source/header/slot/title proof, not a metadata flag. Capture-only NPC fingerprints
never supply player context, market demand, history or watched encounters.
The complete pipeline, state transitions, work limits and regression cases are
documented in [Shop recognition and price ownership](docs/SHOP_RECOGNITION.md).
Closing the reader marks it paused before draining its process, so a queued scan
cannot access deleted Qt children.

## One full-market cache

`PriceService` loads the Classic World regular/cash catalog and manages a single `SnapshotStore`/`SnapshotUpdater` for all market-reference prices. The separately cached Where seen and History subtabs provide context for the selected item.

Catalog expiry requests refresh without deleting the offline fallback. Snapshot
preparation and SQLite replacement run off the GUI thread; only the accepted
current job adopts its owned generation. Failed/older publications preserve the
original ages of previous references. `CatalogSearch` caches normalized names per
catalog object, preserving exact IDs and explicit duplicate-name ambiguity.

Item identification precedes market lookup. `item_identity.py` keeps an exact ID
local to the currently observed row or inventory source; market presence cannot
choose between distinct same-name items or create a global name preference.
Catalog entries retain equipment subcategories and gender. A bounded comparison
of cached exact-ID candidate images may resolve a shop icon only when every
competitor is available and clearly excluded. Shared, covered, missing or weak
artwork remains ambiguous. At most eight candidates and eight million sampled
pixel comparisons are considered; the GUI keeps a bounded image-signature cache.
Thumbnail demand uses the existing image queue and never adds a price request.

Live shop and tooltip identity use the full client catalog. Prices search,
Database and pickup thumbnails use the release-evidenced catalog. The full
catalog can therefore leave a title ambiguous in live readings when search
shows one item. Red Potion and Blue Potion each have a second client ID with
the same displayed name, description and artwork. If every exact-title
candidate has identical catalog fields and there is a single released item
with evidence independent of the market and screen, the overlay and compact
card can show its cached price as a standard variant reference. For matching
Cash equipment this also requires identical cached sprites. A different
effect, time limit, or second released ID excludes the fallback. The reference
is neutral and carries no observed item ID, deal comparison, watch alert,
history entry or release proof. The regular exact-identity path takes precedence.

Bounded row-pixel proofs validate the submitted name, asking price and icon
against the newest captured frame. Cursor and recognized overlay/description
pixels cannot establish native changes. Lost containers or contradictory source
pixels retire live offers and request a new reading; they do not by themselves
establish scrolling. Recovery of a covered asking price also requires the full
source proof, so an unchanged name band cannot restore a different same-name
item's offer. Recovery caches remain separate from current offers.

Hypothetical native scroll colors narrow actual scroll candidates only. Narrow
quote typography/spacing normalization retains item words and variant roles.
Exact-ID gender suffixes may corroborate known equipment metadata; a combined
variant label such as “Blue or Red” does not establish either individual variant.
`SnapshotStore.lookup` distinguishes priced, no-sales, missing, variant-mismatch
and unit-mismatch states. The shared cards and overlays preserve those reasons
instead of representing every rejection as absent sales or indefinite work.
`market_lookup.py` shares the quote/reason result across the service and views.
An explicit unique search result, including a numeric item ID, is selected from
the catalog independently of snapshot coverage or age. Shared names remain
local ambiguity; the former provider-selection signals, cache and resolver are
removed. The catalog ID index serves direct selection and contextual ID checks.

Saved prices load immediately. `SnapshotUpdater` starts one full-market
MesoWatch check at launch and schedules the next one 30 minutes from
each direct request. **Refresh market** is available after a two-minute
cooldown and resets that timer. Overlays, searches and watches share the
latest accepted local generation. Looking at an item never starts a market
refresh.

A separate timer checks the shared archive at launch and at 00:30 UTC.
When a timer fires during the other operation, one pending check runs
after success or failure. Disabling updates cancels both timers and pending
work. Each source retains its own failure status until its next attempt.
Direct requests update today's reference. Only archive imports populate
historical dates and Top Movers.

Prices displays **Checked** from the active generation’s `checked_at`
and **Published** from its `published_at`. An accepted direct check of
the same publication resets only the first age. A failed check or an
archive import that leaves the active generation intact preserves both. The cache stores the
latest accepted check time and publication time, without a per-check
history or trigger. See the [live refresh check](VERIFICATION.md#live-automatic-market-refresh--2026-12-19).

The overlay's **Last sale** age is the current time minus the accepted
list's `lastSold` field (`Quote.observed_at`). It can keep increasing while
MesoWatch publishes newer sales. Checking the same daily archive again,
opening **Where seen**, or reading **Reported sales** leaves this value
unchanged. The daily publisher can finish after the client's scheduled
check. Direct checks can still update current prices independently.

A short-lived native `lupin-market-fetch` helper reads the ordinary public market page using system web views: WebKitGTK on Linux and the shared production WebView2 runtime on Windows. It uses an offscreen/invisible window owned by the helper, never a game window. Linux uses an ephemeral context; Windows uses an app-owned data directory and disables OS-account single sign-on. Website permission requests and new windows are denied. No personal browser, installed browser discovery, DevTools socket or resident service is involved. Well-formed source rows with different listing/catalog IDs are excluded as unverified aliases; they never map prices to either ID. Malformed identities, duplicates, wrong worlds and empty exact generations still reject the update.

`SnapshotFetcher` bounds UTF-8 stdout to 8 MiB, retains only bounded diagnostic stderr, accepts one JSON object after a successful helper exit and enforces a deadline. Stop/cancellation discards pending results; refreshes coalesce while a previous helper shuts down. Only the subprocess created by Lupin is terminated. The Windows helper's private job controls its own descendants so cancellation cannot leave its renderer running. Full generation validation still occurs in `SnapshotStore` before replacement.

A complete generation is validated before an atomic SQLite replacement. Checks require Classic World, live list schema, exact IDs/names, clean equipment and item/set units. An archive import can advance history while retaining a newer direct reference. Failures preserve last-good data and the original timestamps. `market-last-error.json` retains fixed diagnostic stages and codes from the direct market helper. A failed shared check waits for the daily deadline. The backup asset covers a missing current asset while GitHub replaces it.

Check time, publication time and latest observed-sale time are distinct. The current reference expires 25 hours from its source publication, allowing one hour of grace for the daily schedule. The deadline is derived on load so older installed clients can still read the saved quote rows. The 24-hour last-sale limit and the existing sample, identity and unit checks still govern deal colors. Recent downloads never extend a publication's timestamp or a sale's age. Missing items stay unpriced. Fresh-generation signals update existing rows without waiting for another OCR frame or a pointer move.

A failed check keeps saved references visible. A newer valid publication clears the age warning.

For the Prices panel, `ActiveCards.distinct_offers` groups verified
shop rows by exact item ID and unrounded comparison price after per-slot
retention. A live slot replaces an equivalent retained slot. The displayed
count follows this projection. Slot identities, overlay rows, receipt of
market updates and the independent inventory description remain intact.

Overlay annotations show the source's latest observed-sale age rather than repeating the snapshot check age. Stale/refresh warnings remain explicit. The larger item panel shows the source's latest observed-sale time. The full list does not supply a verified individual transaction amount; the market median is never presented as the latest sale price.

### Top Movers

`collect_market_archive.py` builds the shared gzip file from one full-market
publication per UTC date. It keeps up to 30 UTC dates, preserves gaps, and
publishes only quote fields and compact daily medians. The default-branch
workflow collects at 23:40 UTC with the native Linux helper on Xvfb. The
`market-data` prerelease serves the current and previous assets independently
of the stable installer feed. The publisher skips a date already archived.
Clients validate the bounded file and atomically replace `market_daily_days`.
Automatic and manual MesoWatch checks affect only the current reference.

The Daily and Weekly views compare the newest shared date with the exact UTC
dates one and seven days earlier.
Both prices are reported 24-hour medians, rounded to whole mesos. Each needs
at least 15 reported sales, a recent observed sale and a clean reference. The
current release catalog verifies names and units at both points. Report the
number of eligible comparisons, then rank moves of at least 5,000 mesos in
either direction by percentage change, with absolute change breaking ties.
Show up to ten per direction, with both medians and sale counts on the rows and
actual comparison times above the list. The same thresholds apply to Daily and
Weekly. Sparse samples remain available for Item History. Empty or missing
history stays explicit, including the initial collection week.

Prices slides the complete regular content and Top Movers through a fixed
viewport below the search and market controls. Both directions retain their
scroll position and a rapid reversal continues from the visible offset.
The report reads local checkpoints on one replaceable background job while
the view is active. Changing a ranking filter animates the results inside the
same space for rows, pending data and unavailable dates. Archive refreshes
retain item identities and the visible anchor. Selecting a ranked item opens
the normal detail card with a return action. The list uses the shared
thumbnail cache and reads only the local archive.

### Selected-item market detail

`market_listings.py` validates exact Classic World listing identities, units,
publication times and the displayed asking amounts. `sale_history.py` validates
the corresponding bounded daily sale series. `ListingService` owns a shared
15-minute positive/empty/failure cache, one bounded disk worker, an
item helper and a separate on-demand position helper. A visible Where seen tab or Reported sales view requests the same exact-item
response. The common WebKitGTK and WebView2 helper opens the selected public item
page in its isolated web view. It validates the Classic World item document
and reads the default **Where to buy** table after the page loads its shop
reports. Native polls advance local Show more batches and check
the marker on shop pages. A reusable view polls every 100 ms while
working. It stops evaluating JavaScript while idle. The Linux helper skips offscreen body layout
while preserving DOM reads. The parent allows ten seconds between initial
stages and up to 15 seconds after each increase in verified rows. Both
native helpers and the parent cap each item lookup at 60 seconds. Room
positions still have their own 20-second limit. Relative
time labels share one clock across the preview and complete list.
The projection follows
the site's order and preserves copies, reported availability and channel
uncertainty. Promotional rows and raw sales never enter the table.

The shared native table reader checks the tab badge against the [pagination
counts](docs/MARKET_LISTINGS.md). Two growing prefixes under one badge
can establish a smaller total from the remaining count. A completed table
must have exactly that many offers, with no unexplained row types. A
persistent mismatch after a preview fails as incomplete. Local expansion
and validation do not fetch a second copy of the item.

`market_listings.py` accepts the ordered page only when its count matches
and each row passes validation. The ordered form is versioned separately
from the item document. A successful table replaces previous rows, including
when it is explicitly empty. An incomplete or unrecognized table retains
the previous list with its original time. Reported sales can still update
independently from the validated item document. Older caches retain their
previous format until a successful lookup.

The shared native reader normally requires a positive whole asking amount. When
the structured unit price of a multi-item bundle is fractional, the reader
checks the printed amount in that row's price cell. It accepts the displayed
whole value only if it differs by at most half a meso. A single item or a
per-set listing cannot use this exception. A separate case covers a decimal
unit price explicitly printed on a multi-item bundle. The helper passes
the printed text and numeric amount together. Python verifies their
agreement on receipt and reload. This exception is confined to Where seen.
Price comparisons, in-game labels and sale history remain independent.

A failed table can carry a fixed reason for an unverified price, an invalid
row or an incomplete list. The listing service retains that reason across
cache reloads and distinguishes it from a timeout, transport or storage
failure. Earlier failure records show a generic message. A successful
response clears the warning. See the [Silver Ore checks](VERIFICATION.md#silver-ore-bundle-prices--2026-12-15).

`ItemDetailTabs` binds to the outer Prices or Database viewport. The stable
summary, tab bar and margins determine spare height. Where seen and Sources
use up to 640 logical pixels and History up to 380. Overview keeps its natural
height. A resize during a transition defers remeasurement until the slide and
height animation finish. Where seen pins its toolbar outside the list viewport.
The filters have 90- and 110-pixel width caps and shrink on smaller panes.
The count, check age and action slots keep the list anchored through a refresh.

`refresh_ui.py` owns display feedback for the market, listings, individual
positions, price history, app and database checks and workbook operations.
The existing service and worker states supply demand. Starting an operation
arms a 150 ms delay on a visible surface. A short operation cancels the delay
without flashing a result. A longer operation rotates a gold arrow every
900 ms or sweeps a light behind the chart. Button icons briefly show a
check or warning for 1.2 seconds after completion. Indicators reuse fixed
geometry, invalidate only their host and any active slide image, and never
start network, capture or OCR work. Hidden and minimized surfaces stop
animation and timers. Reduce motion keeps static feedback. A rebound item
or a collapsed position releases previous feedback.
Full-width offers use a two-line row when location and price fit together.
One selected map scales to the available width and height.

Prices and Database show one scrollable list, FM room before channel, with
no Lupin seller preference, 30-minute filter or 100-offer cutoff. The visible
age timer updates labels without network activity. Both views defer demand
while hidden and share the 15-minute cache and manual Refresh action. These
are public sightings, so current in-game availability remains unverified.

The item helper's `--preview-rows` mode sends a sequence of growing
table snapshots. `listing_fetcher.py` separates progress lines from the
final document and bounds both individual messages and total transfer.
`ListingService` verifies the exact item, publication, unit and rows
of each batch. The latest valid prefix can stay on screen as incomplete
after a timeout, with an explicit retry after the normal cooldown.
An existing complete snapshot has priority throughout the lookup.
Only complete, validated lists enter SQLite. Partials stay in the bounded
in-memory cache and cannot affect history or reference prices.
Prices and Database share the
`whereSeenOrder` preference. Newest is the default, Cheapest is the other
option, and ties preserve the returned order. Channel filtering is local
to the current item.

A click on an eligible preview row can start a position lookup before
the complete table arrives. At most one item and one position request run
concurrently in this service, using independent IPC and web-view profiles.
Only the latest pending click survives. The map stays open only for an
unchanged listing. A full-market web view defers new requests until its
state change signal. A daily archive download never blocks them.
An obsolete selection gets a 200 ms grace period for tab transitions,
then Lupin stops only the obsolete helper. Already accepted storage work
can finish. Cancellation never starts an error cooldown. Item and position
failures have separate local diagnostics with elapsed stage times and row
counts. The service keeps up to 16 seller reports for 15 minutes each.

The public seller query no longer opens the shop reliably. Both native
helpers open the exact item page, select its buying table and expand
local batches to find the requested seller. The displayed seller, row
metadata seller and exact provider item ID must agree before opening
the active row itself. The helper never clicks a report or menu button.
The resulting shop card must expose one seller name. The current card
uses the name span in its hero heading. Older cards use the seller tag.
A missing, ambiguous or conflicting name in a new heading cannot fall
back to another label on the card. The helper verifies the seller, FM room
and channel again before using the marker and reads the shop's relative age.

For Where seen, `--keep-item` allows an idle view to service another
explicit seller selection for that same item. Each complete JSON line
ends one response and passes through the standard validators. Follow-ups
accept only a validated seller and 20 room flags over the child's stdin.
They clear prior dialog state and read a new marker. No pending or
partial lookup can be reused. The client releases the view after 45
seconds idle or on losing item demand. The helper has a 55-second idle
deadline. A cached table alone has no live page, so the first click
may still need to open one. There is no automatic seller prefetch.

The session also caches one decoded background image per FM room (1–20).
The shared native reader accepts only the exact MesoWatch small WebP
or legacy JPEG path for the verified room. The response supplies one
typed image or a cache reference. The decoder checks the corresponding
signature, size limits and single-frame WebP format. A fixed-width room
mask lets a subsequent lookup skip image retrieval only
after verifying the exact map URL and reading the current marker. Cached
images supply no location or seller evidence.
`shop_detail.py` validates the market, seller, matched channel and room,
position report age, listing status and map image. Missing or uncertain
locations and inactive offers skip the lookup. The item sighting can be
older than the 15-minute cache or have approximate timing. A matched shop
report must still be less than two hours old. Older positions carry the
shop age. An explicit Refresh can invalidate the expanded position after
30 seconds. Both helpers wait up to four seconds for the public marker. The shared native helper reads the position from the selected shop
without extracting merchandise. `listing_rows.py` animates one clipped
position view under the selected listing. Missing and conflicting reports
have separate messages and no pin.
`shop_panel.py` places the marker within the actual aspect-fitted source
image. Reported position and price are always separate from current in-game
observations. A changed item or offer cannot inherit another seller's pin.
See [shop position safeguards](docs/MARKET_LISTINGS.md#seller-reports-and-room-maps).

Item History opens on `DailyReferencePanel`. The selected item's archived dates
load on one cancellable worker. Prior dates use the shared series. Today's dot
uses the latest comparable local publication on today's UTC date and shows its
actual source time. A live refresh replaces that dot without adding a saved date.
`PriceHistoryPanel` derives its reported-sale range choices from the accepted sale rows and
the item's source publication date in UTC. It offers 7d and All available only
when each view has data and the wider view adds earlier rows. The chart uses the
first and last dates in the selected view for its axis, keeps gaps between
nonconsecutive dates, and centers the points when only one date is available.
Range changes use the cached series locally. Daily reference and Reported
sales share a chart height within the available item viewport. Each view requests data only while
selected. A failed archive read retains any accepted series and can retry when
the view is reopened.
See [the complete lifecycle and limits](docs/MARKET_LISTINGS.md).

## Prices and watched items

Connected and paused sessions share one compact control row. The display
picker shortens only its closed face. Its model, selected index, popup and
tooltip retain the full screen identity and resolution. Initial sharing and
reconnection keep the expanded controls. A pending resume exposes Cancel.
Settings identifies a source preview separately from the installed version.

The on-screen heading counts displayed cards after offer grouping. Its
height participates in the active card animation and collapses at retirement.
Compact listings and recent entries share the geometry, colours and price
formatting in `price_row.py`. The item name and rolling market price share
the top line. The second line pairs the asking price with a signed difference
or reason. History pairs the last observed ask with the sighting age. Pause
changes the ask caption and suppresses the live comparison. Reference age
and evidence stay in the value tooltip and expanded details. The layout
distinguishes sets, unscrolled equipment and prior asks. `price_status.listing_text` labels
a retained comparison without granting a current offer. Only the existing
screen proof paths decide whether that comparison is admissible.

`PriceObservations` in `price_observations.py` owns accepted shop rows, bounded
recovery caches, identity proofs and shop-description transitions. It has no
widgets, market requests or capture scheduling. `LensWindow` renders its state
and asks the reader for work through the rescan API. Tooltip associations are
constructed once by capture and revalidated in the UI; direct/legacy result
paths retain their bounded decoder. One row source proof supports exact and
verified-selection checks, while the separate icon-result cache retains its
own image signature.

`ShopBrowsing` detects verified native viewport changes using exposed scrollbar
thumb movement, two changed exposed native name bands before OCR, or changed
exact row identities and name ink. Name-band checks normalize ink against the
measured blue/orange background and reject description-tinted/covered pixels.
The frame check is vectorized and retains at most 24 row proofs. Its epoch rejects
late results; its pending state blocks old-page labels until fresh rows arrive.
There is no hover-priority expiry timer. Cursor footprints join tooltip and
annotation exclusions in both frame and row comparisons; a partly hidden thumb
cannot establish a shortened baseline. A single changed source does not prove a scroll.
The native thumb's balanced blue palette is required; a purple description tint
cannot turn two pixels of apparent edge movement into a viewport change.
Name-only frame invalidation requires no unchanged same-slot name anchors and
no unchanged, exposed native scrollbar. Confirmed thumb movement still wins.
Each cached template records whether genuine native name ink was initially
visible; uniform background cannot prove an unchanged item/page. A later masked
read of the same item cannot erase its earlier usable title template.
Advancing the viewport clears every old row, asking price and row-pixel cache,
while retaining the independent fixed-rim container proof. A partly hidden new
page can therefore keep its full scan geometry without inheriting an old item.

Row rejection and loss of the independently verified table are distinct outcomes.
Rejecting an exposed changed item clears that listing and its recovery proof;
the table remains a shop for scan geometry and hover routing. When unchanged
native names at their saved positions support the same loaded page, a blocked
row retains only its last-seen reference/asking-price presentation. Its current
offer is revoked (`price=None`, `reference_only=True`); the original source proof
is not replaced by tooltip pixels. This also covers incomplete description
geometry. Repeated held frames do not repeatedly request OCR or restart widgets.
A changed exposed title or positive viewport invalidation cannot inherit this
presentation. A late OCR
reply validates the accepted rows against the newest frame and returns for a
retry, without clearing surviving rows a second time. Only actual container-proof
loss retires shop context. The same table context is used for both scan hints
and description routing, including pending/unread pages.
Both the observation controller and browsing templates canonicalize OCR-rounded
rectangles before caching. The browsing cache keeps one template per physical
list slot, even after the UI's previous row has been rejected. This prevents
shifted copies of the same name from counting as two changed native rows.

Shop labels stay fully opaque and remain attached to their rows. Native shop
descriptions provide geometry and conservative exact identity evidence only;
they never create an annotation or take over the Prices list. Inventory-primary
source proofs preserve separate inventory/equipped cards while a shop is open.
Removed shop annotations are disposed immediately, without a retirement fade
that could show the prior item's deal colour over a newly scrolled row. Retained
labels preserve their opacity/animation objects. Inventory cards
retain their normal fades.
A clipped visible listing can use its verified full description title when the
same row's catalog candidates agree. No hidden unknown row gains a guessed ID.

`annotation_geometry.py` calculates description and protected-region placement
and drawing bounds. The independent annotation process retains replacement,
opacity, animation and painting. Current tracking annotations use the shared
`tracking` kind; retired `experience` drawing branches are removed.

Selected shop bands can have a different brightness from normal rows. Inside an independently detected shop, the reader measures the blue and orange palettes, validates a single broad selected band, and adjusts only its background pixels in a copy. It reuses the primary strict OCR engine and merges only complete, noncontradicting reads from that band. An eight-entry cache includes current list pixels and coordinates, so price changes and occluders cannot inherit prior amounts. The original frame still drives tooltips and occlusion.

The locator can retain a proven footer span while an item description covers its white rim, provided the independent LV template and OS caption still verify the same coordinates. Cold acquisition additionally permits one independently framed, dark native description with a cyan title marker across the rim, requiring repeated real rim endpoints and a separately verified caption. Arbitrary fragmented rims remain invalid. Losing those anchors still removes the game area. Title retries keep the public description bounds but omit the verified leading marker from the glyph crop; decorative pixels must not become OCR punctuation. Exact catalog rules remain unchanged and no nearest-name fallback is used. Shop selection/unreadable names retain references under verified page guards, without an assumed current listing amount. A listing returns without another OCR pass only when the entire previously read row pixels and page guards match exactly. Description rectangles exclude covered pixels from recognition; late OCR replies cannot restore a description absent from the latest frame. Ordinary item descriptions never dim shop labels. Labels use page/item/list-local slot identities, independent of raw OCR row order or absolute shop position. A verified covered row may preserve its last-confirmed display amount for the lifetime of the verified page, separately from the current-offer field. That presentation is bound to the same verified page/slot/item; current fresh exact-ID quotes may update the comparison in place. Guard exceptions cover only the actual native tooltip pixels and require remaining visible proof. Shop description geometry never changes label opacity.

Paired frame strokes alone do not establish a description: bright shop panes have similar borders. Description geometry also requires a dark native interior, excluding Lupin's own annotation rectangles from both body evidence and name anchors. The same proof validates retained rectangles against current frames. A bounded cyan-marker and paired-frame probe can find a native panel before OCR when the current shop source becomes disrupted. This supplies only an exclusion rectangle. Our own dark labels cannot manufacture evidence for a native pane.

The shop's fixed top and left rims establish its container; its changing scroll
thumb belongs to the separate viewport proof. Ordinary pointer positions can
arrive independently of captured cursor pixels, so at most eight previous
positions remain masked for 750 ms. Native-pane movement has a separate
three-rectangle, 350 ms trail. Duplicate exclusions are merged before the bounded
row proofs. A tooltip mask includes its scaled frame/shadow margin.
When annotations hide the far edge, the native left edge and visible top or
bottom cap can prove just the exposed portion of an occlusion. Search work stops
at that mask instead of borrowing a border from another pane. Cyan scenery cannot
exhaust the bounded header probe: candidates are distributed over spatial cells
and screened for adjacent native frame strokes before detailed validation.
Body validation measures exposed dark pixels densely, avoiding sampling-grid
flicker; the first native bottom cap plus an ending left edge prevents a partial
pane from following a shop border below it. Pointer coordinates never erase a
potential native title marker; source comparisons still mask cursor footprints.
None of these geometry proofs supplies an item
identity or an asking price.

Partial OCR crops cannot replace a still-verified full shop rectangle. Row slots
are normalized before merging missing observations, and exact unchanged pixels
can restore an omitted row. Fully occluded previously verified rows retain only
their presentation, while a complete strict native row is not discarded merely
because a pane touches its edge. Covered unknown placeholders never capture a
description as their item source. A rejected OCR submission cannot retire accepted
rows that independently pass validation against the latest frame; a proven
viewport change still invalidates them immediately. Current offers and held asking-price presentation
remain separate. A shop-origin description cannot become an independent item
card just because the pointer leaves the list; accepted generic titles must
still match the newest captured name pixels. The Sold Items filter checks all
bounded visible rows and does not require the totals header to be visible.
If visible row pixels change before a usable OCR/scrollbar result, their cached
IDs and amounts are removed before container-only recovery. A verified empty
recovery cache retains scan geometry, never resurrects retired items and does not
cycle the shop back through source rejection on every frame.
When the container remains verified, a changed row is retired independently of
other unchanged listings. Only a lost container or changes to all current row
sources retire the entire current observation.

The accepted open shop supplies a full-table geometry hint to the reader's crop
and scrollbar observer, separately from native row/offer authority. A shortened
OCR result cannot shrink later scans permanently to its one exposed row. A queued
rescan actually bypasses ROI cropping; scroll transitions and description closure
therefore reacquire the full frame while preserving the active request deadline.

Clicked item-link descriptions may be located beyond the pointer's usual search area. The Rust reader reuses its existing name/bullet recognizer over bounded analysis regions without changing the real cursor or sending input. The GUI requires a catalog match and a visible anchored native description panel before accepting those results. A structurally verified pair of native frame edges permits a local header-only contrast adjustment when chat shows through the translucent fill or upgraded equipment has colored title ink. The cyan marker and its antialiased fringe stay intact, bright foreign occluders are preserved, and the original frame still drives all shop readings and geometry. The same paired-edge proof keeps adjacent comparison panels separate even when their purple hue is lost. A unique equipment name may drop its visible upgrade count for the existing unscrolled reference; exact catalog names retain priority. Cash descriptions with no cyan marker use a separate bounded header reader. It requires paired vertical frame edges and the horizontal top rim, then reads only centered title lines. Complete descenders are retained; up to eight exact header masks cache successful/failed reads. It never searches arbitrary scene text or substitutes a guessed catalog name. Such cards remain beside the description. Small-font I/l and g/q variants and ellipsis punctuation are accepted only for unique catalog candidates; shorter shared Ink-and-Wash prefixes remain ambiguous.

Search controls sit above one shared content area. Selected-item and on-screen/ready views use the same origin. A missing on-screen item gets a 2 second GUI grace period before its card retires to history; this does not extend an overlay's lifetime or verify an old offer. A replacement item can take over the active area without a ready/history detour. Active-card changes and recent-row movement have independent transitions, so history is not faded through a blank frame with the active card. Empty status rows are hidden. New market generations synchronize retained price cards even while capture is paused. Search is part of Prices and takes space priority while active. Clearing it animates shop cards back into view. Shop cards retain their widget instances and layout positions during quote/age updates. Adding a hovered item does not change shop-card identities. Search, shop and inventory cards share an exact-ID watch star and thumbnails. The removed Details expander has no runtime path.

`market_status_ui.py` retains separate rolling labels for the market-status
lines beneath search. Age ticks update digit runs without fading the static
captions or reapplying their stylesheet. Long diagnostics retain normal wrapping;
hidden/minimized widgets and Reduce motion stop animation work. This presentation
does not change publication/check ages, expiry or refresh scheduling.

Watched items start collapsed. Expanding shows a compact list with thumbnails and cached references, capped at three visible rows. Its contents stay at a stable full height while a clipping viewport slides, avoiding repeated list reflow. Header/empty-space clicks toggle the panel; items, stars and the scrollbar retain their actions. Rounded selection covers the full row.

Only an item click opens its larger card and takes space priority. Expanding alone retains the normal item/ready view. Deselecting clears that card while retaining the watched view. Collapsing clears the selection and returns to shop cards. Watching/unwatching changes saved exact IDs, not market demand. In-game watched labels shimmer twice inside a steady border and retain a star. Reduced motion uses a steady marker.

Thumbnail downloads share a two-request queue, bounded memory/disk caches and negative caching. Cached images are used immediately without waiting for a network signal. No fetched thumbnails ship.

## Tracking

Tracking starts stopped. Start enables EXP sampling from the status bar,
normally once a second outside shops. Start also captures the bounded
bottom-right pickup log from fresh shared frames for mesos and items.
During a connected, unpaused watch with pickup reading enabled, the stream
client delivers full frames at a 100 ms interval. Otherwise it uses its
usual 150 ms interval. A rate change reuses the selected source. Once
the game is located, the client also requests intermediate pickup samples.
The client starts quiet at about 15 observations per second, requests
30 on new EXP activity, and requests up to 60 during pickup bursts.
`pickup_cadence.py` watches the bottom key and contrast. Renewed activity
holds the active rate for 2.5 seconds. New item or meso lines and rapidly
changing awards request an 800 ms burst. A queue of two waiting crops or
120 ms of delivery age requests quiet sampling for 600 ms, with early
release after two consecutive empty-queue deliveries under 40 ms.
Requests carry the existing pickup region revision and never select an
OS display. They carry no text. The helper accepts only the three target
rates. Older helpers ignore the command. Actual delivery depends on the
source, display scale, socket pressure and OCR load. The panel admits
every sample and limits ordinary pickup-driven repaints to ten per second.
Context holds and issue changes still repaint immediately. The [frame-loss analysis](VERIFICATION.md#pickup-background-and-delivery-tests--december-20-2026)
uses older capture timestamps. Measure distinct accepted timestamps during
Training to evaluate actual cadence. A retry of one crop is one observation.

`pickup_transport.py` validates a revision and four bounded rectangles for
the log, character strip and two HUD guards. The helper packs only those
RGBA tiles from one OS image. On Linux, extra samples use frames between
ordinary deliveries, with the workspace offset applied before cropping.
For CPU-backed packed RGB frames with no orientation changes, the Linux
helper reads four rectangles directly from a read-only Qt frame mapping.
Only owned bytes leave the mapping. Other surfaces use Qt conversion.
The capture backend may still produce a full image internally. A pending
full frame can keep one following pickup packet until delivery. A newer
frame supersedes the display update. During Training, the client can first
copy just the four tiles from the displaced frame and offer the intermediate
packet in timestamp order. This needs the same region plan, dimensions and
workspace crop flag, and the displaced frame must be under 150 ms old.
The borrowed display pixels never escape the call. These tiles pass through
the ordinary intermediate checks and cannot locate the game, start a session
or change the active character. No additional display queue is allocated.
A congested socket skips the extra packet before copying pixels. On Windows,
an unscaled matching display can supply intermediate bounding desktop
grabs using desktop ID zero. The precise timer has at most one, two or five
opportunities in each full-frame period. Quiet sampling admits the middle
grab every other period. Pause cancels the timer. Other Windows scales keep
ordinary delivery. Older helpers ignore the extra request. Reconnection,
source selection and pause revoke stale requests. The GUI checks the
capture generation, epoch, crop dimensions, mask, age, both guards and
same-frame identity. Busy queues favor full-frame arrivals. Extra samples
never renew game detection or enter the shop or EXP paths.
EXP scheduling and presentation clocks remain independent of this request.
Pickup OCR uses a separate invocation of the same native binary, restricted to one
thread and one in-flight crop. `PickupFrames` keeps at most six immutable crops
in capture order while that worker is busy, separately from shop OCR. At the
maximum 640 × 300 crop size this retains at most 4.4 MiB of image data, plus the
in-flight crop. Submission drops queued crops already one second old or belonging
to a different generation/epoch or a covered interval. The original same-frame
name proof accompanies each crop. A completed job dispatches the next crop
without waiting for the ordinary scan timer. Pause, Stop, context holds, source
reset, known obstruction and close clear the queue. Stop releases that worker
even when display reading is paused. Timed-out, superseded, covered and
wrong-generation replies are discarded.

`pickup_visibility.py` protects the log from known window rectangles. A
margin mask must leave at least 301 clear pixels at the right and the lower
two thirds of the crop clear in that lane. Deeper coverage holds the log
and reseeds on return. The mask blacks out full top or left strips without
changing row coordinates. Mask changes revoke queued and in-flight work and
invalidate learned scenery. Rows within 15 columns or three rows of a cut
cannot supply a literal. Losing rows to the mask or seeing no rows below
a masked top produces a partial read.

Pickup-only results enter `ExperiencePanel.feed_pickups` independently of EXP
numeric candidates. The existing same-frame visual name proof binds them to the
established character. A missing proof holds just that job and preserves bounded
arrival continuity; positively different pixels trigger the existing context
hold and captured-character reconfirmation. Pickup jobs cannot teach a new identity or
release a recognition hold. Legacy combined EXP/pickup fixtures retain explicit
same-character checking. Capture's 1.5-second result-age bound, the worker's
1.5-second service deadline and the ledger's 1.5-second observation continuity
are separately enforced against their appropriate clocks; no limit was simply
lengthened to accept unsafe history. Status text distinguishes actual known
coverage from delayed/failed reads.

`reader_metrics.py` shares bounded numeric counters and timings between capture
and tracking: at most 64 event codes and 240 samples, with no names, OCR strings
or screenshots. Normal runs do no diagnostics file I/O. The optional developer
`LUPIN_READER_DIAGNOSTICS` path enables an atomic private JSON snapshot every two
seconds. See [tracking and reader performance](docs/TRACKING_AND_READER_PERFORMANCE.md)
for the implementation record and acceptance limits. Counters separate crop
admission, queue overflow and rejection, masking, submission, delivery, log
quality, interruptions and item versus meso candidates, confirmations and
retirements.

The optional `pickup_replay.py` buffer is separate from diagnostics and
session history. The Connection details checkbox starts off each launch.
Only masked or clear pickup crops with matching character proof enter one
background compressor. Compression can skip frames independently of OCR.
The in-memory limit is 30 seconds, 300 crops or 64 MiB of compressed data,
whichever fills first. A timer prunes the buffer even with no fresh crops.
Pause, context reset, disabling the option and shutdown clear the buffer.
Explicit Save locally writes a ZIP with raw RGBA crops compressed with zlib,
relative times, dimensions and numeric pickup counters. Other text visible
within that rectangle can be present in the images. No name proof or OCR text
field accompanies them. The app never uploads these files.

The pickup reader supplies per-line geometry, kind and normalized visual evidence.
EXP and party-bonus log messages serve only as scrolling anchors. Item receipts
also anchor scrolling and carry the displayed name, category and quantity from
the existing OCR pass. Only complete literal meso messages supply currency.

The native reader first checks the available log crop for the 11-pixel
closing parenthesis and its diagonal shadow. `pickups/notice.rs` samples each
ending separately and uses its color and contrast to isolate the line. Rows
in one stack share a right edge and a 14-pixel pitch. White and yellow can
alternate and fade at different rates. The measured contrast travels with
the row, including a still-unreadable row. The median difference between
the ending and its shadow estimates opacity. Up to eight masks separate
the letters from terrain using color, palette and diagonal shadow evidence.
The native pass inspects endings 3–48 pixels from the right edge of the
crop. Beyond 32 pixels or when bright scenery obscures negative space
in the closing stroke, only native decoding can admit a row on this path.

The minimum cap brightness and maximum paired shadow brightness bound
the blend. An additional exact pass in `pickups/silhouette.rs` compares
the visible offset shadows to the printed font. A diagonal joint can cover
a shadow only where the next column contains that ink. Every predicted
foreground point must also be bright, and the full number or name,
quantity and category must decode. Unsupported or ambiguous spellings
fall out of that path. A bounded backward search stops at 32 pending
paths or 512 iterations. No fuzzy names, map-specific templates or stored
item guesses enter this pass. The general reader still handles other scales.

`pickups/lettering.rs` recognizes the fixed English messages from their
column strokes. A full-width phrase can tolerate up to six changed pixels
in the fixed words. The sign, every numeral and the closing mark must still
match. A recognized but damaged numeric field stays unresolved unless
another mask gives a complete reading. Two conflicting complete readings
are rejected. On Use, Etc and Equip receipts, a recognized multiplier and
category constrain cached and new OCR results. An incomplete digit in a
recognized quantity field cannot be shortened into a smaller quantity.
For supported native suffixes, `pickups/item_letters.rs` reads supported
native letter strokes and spacing from this frame. A complete name,
category and quantity can bypass neural inference. Unsupported names and
formats continue through bounded OCR. Conflicting exact masks stay unknown.

`pickups/scaled.rs` handles lossless 3:2 and 2:1 pixel replication.
It checks the enlarged closing stroke before allocating an alternate image.
The whole row, including blank areas and shadows, must reproduce the input
pixels on the same grid. `rect` keeps the logical pitch for motion matching.
`screenRect` preserves physical crop coordinates for known obstruction checks.
Other sizes and filtered text continue through general OCR.

`pickups/retrospect.rs` holds at most 12 unresolved native white strips.
Each stores two threshold bytes per pixel, a maximum of 158,400 bytes of
sample data in memory. No more than three earlier candidates are revisited
per observation. The 40–250 ms window, crop dimensions, tracking context,
measured width, slot and visual signature limit candidates. Re-reading
the complete earlier silhouette must independently produce the same key.
Only a pending, proven unknown from that exact admitted timestamp can use
the result. Movement needs another matched line, and competing copies
or conflicting assignments prevent credit. Unknowns without a successful
earlier literal decode cannot confirm a receipt. No history goes to disk
or the network through this feature. The optional replay recorder remains
separate. `pickups/trail.rs` keeps the previous native stack in memory. A weak row
can inherit an earlier visual key only after two matching reads at least
80 ms apart, compatible ink, position and width, and strong current shadow
agreement (at least 50 checks and 96% alignment). A moved row needs a separate
unambiguous anchor. Context, dimensions, invalid timing, loss of the native
stack or over 1.2 seconds since the last clear read invalidate this support.
The row remains unknown. A visual continuation supplies no name, amount or
second literal reading.

When no native stack is isolated the general reader handles other
scales, faint ink and scenery. White glyphs fading over
colored scenery use local blue-channel contrast. Yellow EXP text is handled
separately. When scenery joins the ordinary mask, the reader isolates the two
ink colours and searches 4–32 pixels in from the crop's right edge. This
includes notices inset by a visible viewport gutter. The shape of the final
parenthesis supplies each recovered row's bounds. A majority of recovered rows
with aligned endings can discard isolated scenery candidates. If bright scenery
joins several rows into a band taller than one receipt, the reader seeks at
least two separate closing strokes in the same narrow column, with clear gaps
on the text side. A band within the ordinary height limit also needs two
aligned closing strokes to split. This covers adjacent notices joined by a
short scenery edge.
The reader then examines the full row, omitting an exposed vertical rail
separated from the text. Recovered rows share the regular OCR budget and
literal admission rules. White candidates take priority over recovered yellow
EXP anchors when neither has a learned meso prefix.

On textured maps the pickup worker can keep an exposed no-notice crop in
memory with a 64-pixel margin. It compares distinctive scenery samples before
aligning that background with the current crop. This isolates faint glyphs
from matching scenery even as the camera pans. The worker learns newly exposed
pixels when the overlapping log area stays quiet. The margins retain previous
scenery during a change of direction. An unmatched scene goes through the
ordinary reader, and changed foreground with no resolved rows is unreadable.
Changing the source, tracking epoch or coverage revision, or encountering a
capture gap, clears the background. The prepared image supplies current glyph
pixels to the same literal parser and arrival ledger.

The row's right-aligned tail supplies the ink threshold for finding candidate
starts. Pending rows use the same narrow candidate favored by OCR,
which preserves the visual key when weak scenery changes. Up to 256 normalized
patterns are cached, with failed masks evicted first. Exact cache lookup spans
every candidate row before OCR.
Each native pass permits at most four new OCR calls and a soft 50 ms work
budget checked between calls. A single inference cannot be preempted.
A deferred white receipt can get one retry on the same worker-owned crop
when no newer crop is queued, the first pass took under 120 ms and the
capture age is under 250 ms. The original deadline, timestamp and identity
remain in force. Only one result reaches the ledger. Newest rows get first
ordinary work. Up to four prefixes learned from complete literal meso messages
prioritize new candidate amounts ahead of noisy receipts. These exact pixel
prefixes are scheduling hints only: they supply no amount, message, identity or
arrival proof. The complete strict literal parser and independent observations
still authorize every counted amount. Unreadable or deferred right-aligned rows
retain unknown visual evidence, distinct from a proven empty log.

The item receipt parser accepts a misread `?` in the `x` marker slot, including
when OCR joins the marker to the name. The quantity and `earned. (Category)`
suffix still need literal readings. Focused white-ink masks use sharper
resampling, and the cache distinguishes that path from ordinary OCR. When OCR
confuses a single unit with the letter l, the reader checks every column of
the multiplier, numeral 1 and full Use or Etc ending in that same image. If
that check fails, one alternate scale may retry within the existing budget.
Both checks require the same item name, category and literal quantity. Every
result still needs two agreeing observations of the same arrival before credit.

At the start of a watch or after a reset, `OpeningStack` records only the
timing and region of consecutive observations with no native closing
stroke. The native check runs before slower general OCR. Its absence flag
cannot mark an unreadable log empty. After two such samples spanning at
least 40 ms, a complete, newly bright stack can establish first arrivals.
Each step must be within 200 ms in the same capture, tracking epoch,
mask revision and dimensions. All new lines must be aligned, with contrast
at least 235. A prior visible ending, a recognized row or an incompatible
sample closes this opportunity. The new literals still require independent
confirmation. Ordinary first-sample seeding remains the fallback.

A bounded arrival ledger follows individual lines through upward scrolling and
distinguishes repeated receipts. When equally many rows match two displacements,
prefer the one with fewer conflicts between recently visible lines and the
currently readable slots. A full log can scroll while its row count stays
constant. A repeated EXP sequence cannot hold the log in place across a
conflicting new receipt when the old suffix moved up intact. A fresh pending
receipt with identical visible strokes takes priority over older EXP matches.
A new receipt above two stale EXP matches needs a recent intact EXP-only
baseline covering those slots and no intervening receipt.

`pickup_motion.py` compares recent native-size lines at each position.
A dimming bottom receipt can rule out an apparent scroll caused by a
reappearing older row. A unique displacement can override that stationary
match when three consecutive fading receipts of mixed kinds move together
above a bright contiguous tail with a changed slot kind. Separately, a new
receipt can precede an apparently stationary EXP and party EXP pair. That
case needs both recent matching award slots to brighten by at least 70
contrast units, an aligned bright suffix and no matching old receipt at or
below the candidate position. These rules propose arrivals only. A common upward shift and a bright contiguous tail
can separate consecutive equal receipts. A pending bottom can move above
one or several new lines in one frame. A single new line must be distinct
and brighter by at least 12 contrast units. Older slots predating the
pending observation cannot veto its movement. A second plausible recent
copy still vetoes the shortcut. A lone dim line above an unknown fading
bottom cannot move the entire stack by matching a more recent duplicate. When a partial view hid the anchors, a bright replacement tail
requires a recent intact baseline, at least two changed slots and a new
literal. A quantity change alone is insufficient. The general matcher
remains available when native contrast or geometry is missing.

A brief occlusion between independently moving neighbours can keep one
exact projected track, including a pending receipt. Matching its visual
key and horizontal bounds cannot confirm its value. A lone faded line can
retain its previously confirmed neighbour above for a short displacement
check. A dim stationary award vetoes a speculative scroll when the only
bottom evidence is a fading unknown. A newly bright pair replacing two
different slot kinds can disambiguate a repeat after a gap.

A returning pair can reattach a pending receipt between its independently
matched predecessor and a fixed new bottom. For a bright burst that hides
the prior stack, the ledger can retain one proposal for the next observation
within 450 ms. Confirming it requires a returning, dimmer anchor at the
exact projected displacement and two literal readings in the new slots.
Two distinct dimming observations of an established bottom or a pair
of aligned dim endings can establish the old ending before a complete fresh burst.

The ledger retains the last intact scroll reference across an omitted
interior or bottom slot. A missing bottom no longer moves the physical
baseline upward or renews its timestamp. A bright native item-to-meso
or meso-to-item change can establish replacement at contrast 230 or higher
with a rise of at least 25. A same-kind solitary receipt still requires
a rise of 40, and a changed item quantity alone cannot prove arrival. A fading log sometimes leaves just a
high line. Two aligned dim closing
strokes can establish the earlier bottom for at most 1.5 seconds. A subsequent
complete bright stack below the remnant must end at that same position with
contiguous rows and no matching old lines to establish replacement. Only
two agreeing readings can credit any candidate. Pausing, lost coverage and
restarting clear the evidence.

A newly verified bottom that fades and moves exactly one slot also
outranks stale anchors from a prior scroll when a different bright literal
replaces it. An isolated dim upper row preserves a recent lower receipt
at its measured position until its return or expiry. Two different
receipt kinds first seen together can corroborate movement if both
rise together and the adjacent one has its own confirmation.

An initially unknown bottom row can gain arrival proof if it resolves
to a new literal receipt at the same bottom slot with a recent complete baseline.
An omitted row inside a burst can recover when the unique former bottom is
still visibly shifted upward and a newer matched row already proves an arrival
below it. Rows revealed above that boundary remain unproven. A line whose glyph
mask remains unchanged retains its identity through a changed OCR result. A
different quantity on an otherwise stationary item needs separate scroll proof
to count as another pickup. Existing lines are seeded on
Start/Resume, after coverage loss and after known obstruction. There are at
most 96 active records and 301 recent-rate buckets. The ledger counts visible,
confirmed pickups and records coverage gaps. Legacy saved runs retain their
wallet basis. Frames and chat stay out of session storage.

New Training history marks `pickup_gap_basis` as `interruptions`.
The `pickup_gaps` count increases once per loss of established coverage
through a known obstruction, lost game or character context, worker timeout
or a returning observation after more than 1.5 seconds without usable log
evidence. It rearms only after renewed coverage. Manual pauses, unmatched
EXP and ordinary fading do not create interruptions. During a brief fade
the panel stays quiet. Sustained unreadable replies can show a retry notice
after 1.5 seconds. Unknown rows can preserve a position without proving
coverage has recovered.

`pickup_unconfirmed` counts proven arrivals that retired with a literal
reading but without confirmation. A map checkpoint leaves pending arrivals
alive. Ending the watch retires them and saves confirmed pickups even if
the second EXP reading has not arrived. Neither counter estimates missing
income. The history tooltip and CSV distinguish them. Older pickup runs
display **Legacy pickup warnings** and export `legacy_warnings` because
individual unmatched views used to increment the counter. Existing rows
remain unchanged. Neither log pixels nor individual causes are stored.

Unknown arrivals remain pending for up to two seconds. A meso amount or item
name, category and quantity require two agreeing literal observations.
The tracker keeps the first literal evidence with a pending arrival so a
faster intermediate frame cannot keep restarting its confirmation window.
Ordinary confirmation requires at least 80 ms. At 40–79 ms a proven arrival
can also confirm with the same native glyph key and horizontal extent when
a second sample shows measurable fading or upward row-pitch movement without
brightening. Identical stationary pixels, worker retries and out-of-order
packets cannot use this shorter path. Visual-only observations preserve continuity. A row seeded at
Start/Resume remains seeded after its contents become readable. These rules can
leave visible drops uncounted when receipt text stays unresolved or arrival proof
is lost. Bright or overlapping scene details can still obscure the glyphs.
The pickup count covers confirmed visible receipts. See the
[pickup replay results](VERIFICATION.md#pickup-continuity-and-confirmation--2026-12-12).

Item totals stay in the same session and map segments as meso pickups. Each
breakdown groups receipts by normalized name and inventory category. The
local released-item catalog expands an explicitly clipped name only when one
same-category match exists. Normalize the resolved name before comparing
observations, so its exact and uniquely clipped forms can confirm the same
quantity. Otherwise the tracker retains the displayed name.
The Training session header puts the rolling timer beside the tracking controls.
Character, level, Map label and Notes share the row below. The map field
takes three quarters of the flexible space. The panel applies bundled Inter
directly so its timer and map label retain the same metrics when displayed
outside the main window. EXP and MESO use the same
three columns, with larger session totals. Both mode places each raw EXP value
below its corresponding percentage. A reserved notice row shows the active
pause, warmup or coverage message. Additional current details are in its
tooltip. The notice can change without moving the metric cards or controls.
Overlay visibility is controlled per metric in Settings. The page fits the default window and the 460-pixel minimum width
at the default height.

All three cards align their heading, caption and value rows. The Items card
places its rolling total with the EXP and meso gains and keeps View pickups in
its heading. The latest receipt spans the two rate columns and gives its
thumbnail, two-line name and quantity a shared value row. The thumbnail and
name fade together on an item change. View pickups
opens an alphabetical list of item, category and quantity. The Items card and
both lists resolve art through the released catalog's unique same-category
match. The shared image cache supplies the visible latest item and visible dialog rows.
Unresolved names keep their counts and leave the thumbnail space blank.
Lookup uses the already confirmed receipt and adds no screen-reader work.
The live session breakdown and each saved map segment can list up to 512
distinct name/category pairs. Totals include
units beyond that list limit. Local history keeps the 500 latest saved segments,
loads their summaries first and reads the selected item list on demand. Each
CSV segment row has the unit count and its aggregated item list in the
`items_picked_up` JSON cell. Pickup receipts give what was received and how many.
Item value and monster source are outside the saved receipt data.

The optional 26-pixel pickup strip stacks above the EXP and meso overlays and
uses the same verified game bounds and pause state. It rolls the cumulative unit
total and the quantity for repeat pickups of the same item. A new name and icon
crossfade in place, preserving the visible mix if another arrival interrupts.
Reduce motion applies the latest values immediately. A narrow HUD corner shows
the total alone. The latest confirmed receipt is session state and follows the
same pause, map and restart rules as the total. Only the visible detailed strip
requests its latest unique item image. The shared cache supplies one 18-pixel
tile to the annotation process in the current drawing command.

One recognition gate applies to automatic and manual capture regions, job submission and result acceptance. Losing verified game bounds creates an automatic hold separate from manual Pause. The active clock is capped at the last verified frame, so a stopped stream does not accrue time while a timeout is detected. Capture-generation and tracking-epoch checks discard late work. Fresh same-frame name proofs also bind pickup-only jobs to an established character without additional OCR. Two fresh matching readings confirm the original character before an automatic return; another client cannot reset the held run. Hidden activity is excluded by rebaselining EXP and seeding the returned pickup log. Numerical EXP failures alone do not remove valid game recognition, and map-history changes preserve totals and pace.

For an established visual character key, automatic recovery accepts two fresh
matching name proofs from EXP/context observations even if their EXP digits are
unreadable. This releases pickup coverage only for the original captured name;
it learns no new template or identity. EXP retains its own numerical validation
and first-readable baseline, preserving held gains/rates without counting hidden
activity. Legacy readings keep their existing numerical/context checks. Missing,
different, duplicate-timestamp and old-epoch proofs cannot release the hold.
A positively different visual key also disables manual Resume when its numbers
are unreadable. Visibility holds, explicit screen-reading pause and manual
tracking pause have separate status text. Completing the pace warmup performs
no pause, stop, save or session reset.

EXP pace needs 30 seconds of accepted readings. Pickup rates need ten seconds.
Covered or rejected intervals can extend the EXP warmup beyond wall-clock time.
A four-reading numerical recovery buffer keeps distinct compatible EXP values
for the same character and level. Fresh duplicates maintain continuity without
displacing evidence. Brief numeric OCR failures can be bridged within the normal
five-second limit. Reanchoring requires three distinct increasing EXP values,
two percentages, compatible inferred totals and a span of at least two seconds.
Pause, capture loss and identity or level changes clear the evidence. Confirmed
percentage gain survives a level-up whose old raw EXP total is unavailable.
Raw rates use only intervals with a usable amount, and History marks the missing
raw intervals. The UI distinguishes unreadable pixels, unreadable identity,
inconsistent values and unconfirmed changes.

Captured name proofs keep OCR spelling changes from creating character switches. The Python reader derives the name region from the native reader's EXP-figure geometry in the same submitted frame, normalizes contrast, and supplies a bounded word mask plus glyph masks. Matching pixels retain a stable identity key even when OCR alternates Z/2 or misses the name. New raster-scale templates additionally require the same recognized name and corroborating glyph shapes; variants are bounded. Missing evidence holds a known identity, while genuinely changed name pixels require fresh confirmation before the existing switch logic accepts them. No game-window handle or process identity is used, and no name images are persisted during normal operation.

The display spelling can refine within that stable identity from fresh, numerically accepted observations. At least six corroborating votes, 80 percent of the last eight and four consecutive recent votes over two seconds are required. Cached, stale, duplicate, paused and rejected readings cannot vote. The correction updates the baseline, current run and same-key saved JSON records without restarting accounting or changing the two-second numerical snapshot. Legacy records without a matching visual key remain unchanged; opaque keys are excluded from CSV. Consistently incorrect OCR cannot correct itself without new evidence.

Percent is the default EXP unit, with raw and Both modes available. EXP and
meso cards narrow from 316 down to 200 logical pixels to fit the independently
verified empty corner left of the HUD. Narrower gaps use the above-HUD fallback.
Each card is 56 pixels tall, totaling 114 with the gap. Placement scales
capture guards into logical coordinates on both axes and keeps those pixels
clear. Each bold heading aligns with its small rate lines. The clock has its
own header space. The EXP footer places raw EXP per hour on the left in Percent
and Both modes and ETA under the large gain on the right. Raw mode puts its
hourly figure in the ordinary rate row. Both mode puts the raw session gain
beside the heading. Large gains share a fixed unit column and scale to fit.
The meso coin aligns with the percent symbol. The meso footer shows the last
confirmed pickup. Paused appears immediately, and Log covered appears after
one second of continuous obstruction. The Training tab shows ongoing
pickup status and keeps interruption counts in History. The Training page explains the five-minute
rate basis on the Recent heading and retains the level beside its ETA. Positive
meso figures include a plus sign, and GUI figures use the same green. Shop
price-change chips share the name row, with more vertical space before the
market/last-sale line.

One numeric snapshot supplies panel and overlay gains/rates/ETA every two seconds, with immediate state changes. Elapsed clocks read the same active watch clock every second independently of that snapshot. Both pace windows cover up to five active minutes. EXP's event clock survives map-history segments and pauses; its denominator contains accepted observation intervals. Meso uses at most one aggregate bucket per second, trims buckets outside the recent 300-second interval and projects per-minute/per-hour rates from that window. Session gain, the last pickup and history checkpoints remain independent of the rolling buckets. Its ten-second rate minimum is separate from EXP's thirty-second warmup.

Pause copies the displayed rates/ETA and preserves both windows. Resume rebaselines EXP and reseeds visible pickups; retained pace is shown while readings resume. Meso can resume independently of EXP when the captured identity remains confirmed. A map change saves the old history segment and starts the next without clearing pace or cumulative watch totals. Stop and save ends the run; a new explicit Start resets both rate histories, totals and clock. The level badge disables native automatic indentation so its background fits the custom text renderer. Separate visibility settings synchronize between the tracking page and Settings. Reading Pause holds the watch clock; the Prices shortcut remains independent. History/CSV stay local.

User Pause freezes the current reading, run, map, rate snapshot, watch totals and pickup tracker. Incoming frames can confirm visible identity but cannot finish/switch the run, reset pickups or change its label. Loss of the game area invalidates a paused identity binding. Two fresh matching character readings restore it; another character hides the tracking cards and disables Resume while prices remain independent. Resuming rebaselines EXP and seeds old pickup messages, excluding gains made while paused. No OS game-window identity or process access is used.

The detected-map header omits a redundant street prefix and shortens overflowing names at the right edge, with the full value in its hover text. Session data and the Map Label field retain the full detected name; manual labels are not rewritten.

`owned_capture.py` excludes Lupin's control panel from pickup OCR only
where two separated, opaque paint anchors match the current shared frame.
The wordmark and Hotkeys button supply the anchors. Qt coordinates are hints
because a movable Wayland window may report `(0, 0)`. Failed searches are paced,
and cached locations require current verification. Pixel snapshots stay in
memory. The lookup uses the shared image and Lupin's own widget paint.

## Presentation, persistence and packaging

Overlay producers skip identical states and retain one latest pending state
under pipe backpressure. A first useful label is sent before control-panel card
layout; the same reading does not construct it twice. The helper invalidates
changed label rectangles while its existing numeric/watch/fade motion continues.
With developer diagnostics enabled, a numeric presentation ID and monotonic
capture/send/paint-callback times measure delivery; they do not measure physical
compositor/display latency and contain no item names or chat.

Hidden Prices pages retain their observation/history models but defer widget
layout and age refresh until displayed. Tracking controls change with context;
elapsed clocks remain one-second and numeric snapshots two-second. Saved position
and display fractions are restored/clamped by `window_size.py`, without a later
move to a different display.

`CardArea` uses `card_list_motion.ListingFrame` for incremental listing changes
with retained same-size cards in the same relative order. Existing cards keep
one aligned image position while their neighbors enter/leave; only changed
positions interpolate. This avoids crossfading two vertically offset copies of
every existing row when adding an item to a store. The existing 180 ms canvas
clock also controls height; no per-row timers or bitmap copies are added.
Rows clip shared before/after QPixmaps in logical coordinates, retaining DPI.
An interrupted transition captures its currently painted row positions, and
quote deliveries refresh its destination without restarting it. Description
replacements, changed card sizes and complete page swaps retain the ordinary
card morph. Reduce motion remains immediate. All snapshots are presentation
only; current observations alone authorize overlays, prices and shop actions.

`ReferenceMedia` is the shared network/disk/decoded-image service. `ThumbnailCache`
adapts exact item IDs to it; Prices and Database keep independent demand scopes.
One bounded disk worker reads/decodes/persists images and coalesces maintenance.
Visible/nearby demand orders downloads and queued reads. Negative caches and
decoded/disk budgets remain bounded. QImages cross back to Qt; QPixmaps and
widget updates remain on the GUI thread. Animated sprites still pause offscreen.
Release requirements match the pinned Qt runtime. Linux staging archives and
strips non-loaded ELF debug sections; the transformation report and separate
symbols preserve diagnostic/reproducibility evidence without shipping them.

Inter is bundled for consistent interface/price typography. The GUI uses a small coin for currency words except the MESO heading on Training. Market-price overlays remain plain; the tracking gain uses the same coin asset. Tracking unit coins appear only alongside available numbers. The larger, left-aligned rolling tracking timer shares a borderless row with the tracking controls above both metric panels. The timer adds hours while retaining seconds; its reserved width prevents the adjacent buttons from shifting. Digit-place animation keeps surrounding text/columns steady. Page slides and section transitions are interruptible and respect Reduce motion.

A shared, brighter semibold footer keeps the applicable shortcut in the same
position across all three pages. Prices and Training use their configured global
shortcuts. Database shows its local Ctrl+F search shortcut.

Maximization and control-panel pinning are disabled. Fresh geometry uses 27.0833% of logical display width (520 at 1920) and the available work area height less a 32-pixel frame allowance. The minimum width is 460 where space permits. Settings → General → Reset window size applies the default on the current monitor, retaining the side. A saved height that fits the work area follows the next available height. The former default proportions migrate to the taller layout. Other manual resizes retain screen-relative fractions and remain bounded by the work area. OS scaling applies once. Desktop-sized geometry cannot overwrite the normal size. Long item/history lists can scroll independently. Tabs use plain labels, warm selected text and a filled active background.

Programs install to `/opt/lupin` or `%LOCALAPPDATA%\\Programs\\Lupin`; launchers/readers use Lupin names. Windows upgrades move the old program directory, preserve additional files, remove obsolete shipped modules, models and inference libraries from the program folder, and support rollback before commit. Shutdown sends Quit through Lupin's own local pipe and waits for that specific server process to finish unloading; synchronization-only access comes from the pipe's server PID, with no process enumeration or termination. Stable settings/socket/portal IDs preserve data and approved sharing. The WebView2 SDK, loader and official setup bootstrapper have pinned download hashes. Windows setup checks/prepares the shared runtime before closing an existing installation; Linux package dependencies provide WebKitGTK. The browser engine is not bundled. Both platform runtime manifests are pinned; install roots stay read-only in normal use. Private evidence, credentials, screenshots and caches are excluded. See [packaging](packaging/README.md) and [verification](VERIFICATION.md).

## Local reference database

Database is the third tab, with Items / Monsters / Skills / Maps / Quests and local prefix search. Items start with category tiles, then subcategories and weapon types. Skills start with illustrated job families and job lists. Search stays available at each depth; Back restores category, query, scroll position and the selected entry's subpage/rank. Main and subnavigation tabs are centered and use the shared selected/hover colors. For category and drop grids, `ReferenceList.populate` finishes the Qt icon
layout after assigning all tile sizes when the ordered list changes.
This keeps the last tile in its column before any scroll restoration,
thumbnail requests or slide snapshots. Image-only updates reuse the
existing geometry.

`reference_widgets.py` provides fixed-geometry list/tile rows, nearby-image demand and interruptible forward/back slides. Search uses the same content fade as Prices.

The [database publisher](docs/DATABASE_UPDATES.md) runs every six hours
on GitHub Actions, on demand and when publisher inputs change on main.
`scripts/collect_database.py` reads the OSMS manifest, reuses unchanged
catalog files, and evaluates independent secondary sources. It keeps
known identity bindings when an index is unavailable. Newly reported
sales can confirm circulation via the existing public market archive.
Measurements can advance only for unambiguous reviewed monster/item
pairs with valid sample counts. Missing identities and conflicting
observations go to the review report.

Database HTTP requests are limited to reviewed HTTPS paths in
`source_policy.py`, including redirect destinations. The collector
serializes requests with a two-second gap per provider. A 403 or 429
pauses the provider across requests and subsequent scheduled runs.
The desktop JSON transport persists its own pauses in the cache.
Image requests are OSMS-only, reject cross-origin redirects and stop
pending work on a denial. These controls cover reference data traffic.
The native market web view, installer and usage counter are separate.
See [source controls](docs/DATABASE_UPDATES.md#source-controls).

The publisher creates a new temporary database with the client validator
before advancing the dedicated `database-data` branch. A single Git commit
publishes content-addressed files, manifest and health report. A check
can advance its timestamp without incrementing the data revision. The
read-only PR review cannot publish.

`database_feed.py` reads a bounded manifest on launch, every six hours
and on demand. The client verifies the hashes of its local payloads
and downloads only changed or missing files from a fixed HTTPS origin.
The accepted build, lookup index, reviewed relationships, shared
observations, release evidence, maps and progress metadata commit
together in the reference store. A stale, invalid, cancelled or
unavailable download preserves saved data. Retries back off from
15 minutes to six hours. A fresh installation can bootstrap directly
from the OSMS manifest and bundled pack if GitHub is unavailable.
Saved local reports, personal notes and training records remain separate.

The older community parsers are inactive. Existing local records retain source credit. Confirmed
availability requires exact identity, excludes test content and respects
scheduled event gates. Catalog presence alone does not grant availability.
[Source health audit](VERIFICATION.md#database-update-audit--december-20-2026).

The bundled drop pack also carries dated release confirmations for exact item,
monster, map and quest records. `ReferenceStore` stores those claims with the
pack digest and joins them against the current catalog after each generation
change. A post-release catalog is required. A client upgrading from a version
that already cached the same pack can import the release claims in place. A
newer bundled pack stays active while the shared copy is an older revision.

`reference_recipes.py` verifies the optional recipe payload against that same manifest and derives only exact, reachable scroll/catalyst outcomes, using the documented crafting cap and already-released ingredients/base/catalyst. User-confirmed sightings have separate provenance. Fresh native item observations can add `screen` evidence only after exact raw identity and current game/panel pixel checks; aliases, presentation retention and manual searches do not qualify. The raw OCR catalog remains separate from the released search catalog. Already-known observations avoid writes and new identities coalesce catalog refreshes. Neither source creates a market price.

Earlier Wiki Cargo observations and saved community records remain
available locally. Selecting a monster or item reads cached relationships.
No automated requests to NiaMeowDB, the retired wiki or GMS Hub are
enabled, including when the primary database is unavailable.

`reference_drop_pack.py` decodes the bundled, size-bounded Classic World feed.
The publisher validates the pack and the reference worker checks its digest in the shared manifest. SQLite replaces the revision, direct drops, reward-box
rows, acquisition notices and release corrections in one transaction. Lookups check canonical
identities and release evidence. Cash notices also check the item's Cash flag
and retain the date and source of each rotation. Official and firsthand reports
can establish a historical release, and bad or older generations preserve the
saved pack. Cached provider reports with measured rates retain those
observations. Client manifest dates do not establish drop-table freshness.
Patch-era drop links come from independent dated reports, remain visible from
both the item and the monster, and carry an unknown rate unless measured.
Acquisition rows stay separate from direct monster drops. An
exact unavailable-item correction masks only the release-index proof in a
SQLite view. Other positive release evidence continues to qualify the item.
`reference_relations.py` exposes quest-start grants and completion reward pools
from the canonical quest record. A separately downloaded workbook can populate
a bounded per-user supplement. The offline importer validates against the local
catalog and never executes workbook formulas.

Pack r7 includes optional per-item samples bound to the enclosing exact monster,
item, date and build. The decoder computes percentages from positive counts
and rejects malformed, future, duplicate or unmatched samples. A one-time
metadata check restores samples ignored by older clients on the same revision.
`drop_evidence.py` keeps one visible row per pair and retains the other citations.
The latest measured observation supplies the rate. Equivalent wiki samples
keep their intervals. Votes and mirrors cannot establish a second independent
measurement. Historical event, disputed, observed, official and reported
states use text, color and hover details.

`workbook_ui.py` accepts a user-selected local file and requires
explicit review. Old download preferences are ignored. The worker
checks the file fingerprint and replaces only the user's workbook.

The private workbook, notes and pickup journal are outside the shared pack.
`scripts/review_drop_sources.py` compares the public catalog, reviewed
baseline, wiki observations and optional previous revision without publishing.

`drop_journal.py` derives a searchable, sortable model on demand from the
existing saved training history. It reads only confirmed item receipts from
pickup sessions. It requires an exact unique category/name and map identity
before suggesting a single listed monster. A mixed map can show a list of
already reported sources. Edited labels, party loot and ground items make
these leads uncertain. The journal never creates evidence or changes the
release index, rates or network payloads.
[Database sources](docs/DATABASE_SOURCES.md#lupin-drop-pack)

`reference_details.py` owns one complete entry widget. Navigating away disposes that widget and all nested controls, fixing the orphaned skill slider. Background drop results update retained list rows without reconstructing the header, rank control, sprite or subpage. Identical core data does not rebuild the view. Actual changed core records preserve rank/subpage/scroll state. Initial stats start populated; subsequent numeric changes roll. Monster Overview / Locations / Drops have separate scroll areas; ordinary item Sources are separate from Overview. Cash cards omit irrelevant drop/NPC-price scaffolding and repeated name-only descriptions.

`reference_skills.py` preserves raw records while presenting the documented Arrow Bomb explosion and reconciling identified stale rank descriptions with cross-checked numeric data. Exact ID/name/rank/value guards prevent interpolated progressions. [Database sources](docs/DATABASE_SOURCES.md) records the evidence and limitations.

`reference_media.py` retains original decoded pixels in an eight-MiB/128-image LRU. `reference_widgets.py` renders directly at the requested size/device scale: integer enlargement for pixel art, quality downsampling when needed. At most four image requests run; visible rows precede nearby prefetch and obsolete requests yield without creating false negative-cache entries. Up to twelve static landing-page icons can warm while the main window is visible. Disk caching remains 64 MiB/1,024 files, with 30-day freshness and six-hour misses. PNG/WebP byte/dimension/frame limits bound decoding; disk cleanup avoids rescanning on every thumbnail. One selected monster movie uses source timing without a frame cache and pauses when hidden/minimized or under Reduce motion. Downloads remain outside installers/source.

`ReferenceStore.catalog` builds the same released-item identity collection for both manual searches, preserving exact matching domain objects where available. The raw OCR catalog remains separate for recognition. `item_cards.py` supplies the common detailed view to search/selections and automatic inventory/equipment/linked-item descriptions. `EntryDetails` embeds a full-width `PriceCard` summary with the image, name, market value and watch button on one row, a fixed sale line and optional offer row above sliding Overview, Sources, Where seen and History tabs. Overview uses natural-height, two-column facts and inline requirements. Bounded source and listing views own their scrolling, and History paints a compact interactive chart. Compact player-shop cards open the detailed view when clicked, retaining current or explicitly last-seen asking-price context. Quote updates retain the header, watch control, tabs and stat widgets; changed core records preserve same-item subpage/scroll state. External source and market detail requests follow the selected visible subtab, while Database coordinates shared image demand for the visible manual or automatic card. [ITEM_CARDS.md](docs/ITEM_CARDS.md) defines layout, ownership, demand and offer-context rules.

Database keeps bounded browsing state independently for Items, Monsters, Skills,
Maps and Quests: query, category, sort, selection, subpage/rank, scroll and a
32-entry Back stack. No hidden entry widget or animation is retained for this
memory. `reference_navigation.py` provides a labelled Back action, an immediate
root breadcrumb and a compact ancestor menu whose full path remains accessible
when elided. Scoped search names its current category; Search all keeps the
query and is reversible with Back. Count and sorting share the navigation row.
Quest categories group towns, job advancement and systems/events without
removing Citizenship or crafting quests. Category images use a released entry
with actual artwork when one exists; a reference-book placeholder handles
missing images. Release predicates and canonical links still apply to every
group and result.

Reference headers, category tiles and linked source/drop/reward rows share
spacing and hover states. Combat rows use a flat grid; main monster/skill values
have stronger hierarchy. Quest objectives and rewards retain explicit right-side
quantities alongside their original source metadata. Minimap previews crop only
transparent margins for display. Verified spawn coordinates still refer to the
full source image and are remapped into that displayed crop; cropping never
establishes a projection proof or enables unverified markers.

Database update checks live in Settings and use the manifest/hash comparison, without a forced full refresh. Equipment sorts by class/name/required level; other categories expose relevant type/value/rate orders, monsters level/name, and skills job order without crafting. Monster drops use fixed two-column tiles and preserve subpage/list position across item navigation. `SearchField` supplies the same field geometry and contrasting 28-pixel clear control on both pages.

Market cards read the existing shared snapshot and watch controls, with updates through normal signals. Database browsing never starts individual price requests. Reference, release, drop and market refresh ages stay separate. Raw map placement counts mean spawn points, not server respawn timing; community samples are not official server probabilities.

## Session history and expanded references

`experience_widgets.py` and `training_views.py` share a single Training
viewport. Session gains, session hourly rates and recent hourly rates use
one two-second snapshot. Raw EXP uses raw measured seconds, percentage
progress uses measured EXP time and mesos use the pickup clock. The graph
remains in the main layout. The display setting determines percentage, raw
or both. Settings separately controls the EXP, meso and item overlays.
The in-game rate selector retains per-minute and per-hour display for a
single basis. Both mode uses one line for each hourly rate and an arrow
for deviations beyond two percent of a positive average.

`training_inline.py` animates the three disclosures, reveals their contents
inside the existing outer scroll area and bounds table height with paging.
The graph sizes against the collapsed dashboard and available viewport
height. Training history and Compare maps share the same inline list.
A selected session has its own embedded graph and loot breakdown.
The Drop journal and pickup rows also use that viewport. The user can
page through five sessions or six pickups at a time. The main graph
uses its own metric and time range and stays independent of saved runs. Only an explicit
CSV export opens a system file chooser.

`training_stats.py` samples existing confirmed totals about every ten
active seconds and at segment boundaries. Samples store cumulative EXP,
percentage points, meso and item totals, separate clocks, interruption
bits, level and sparse item deltas keyed to a segment-local name index.
At 2,160 samples the segment halves its sample count by merging pairs,
preserving cumulative values, interruption flags and item deltas. New runs
share a random local session ID across map segments. Start, reset and a
confirmed character change allocate a new ID. SessionHistory writes the
segment and its compressed JSON timeline to SQLite in one transaction.
The training_series table follows the existing 500-segment retention.
Session list reads and CSV export exclude timeline blobs. Older records
without IDs remain separate and never acquire synthetic points.

`training_chart.py` paints time series and the run history graph locally.
Measured deltas provide the rolling rate and best sustained five minutes.
Unknown intervals break the line. Session averages use exact ledger totals
rather than an average of displayed rates. When idle, the dashboard uses up to ten recent runs. Training history opens
on the session list with Trends as an optional graph. The chart supports elapsed
ranges, keyboard or pointer inspection, markers and Reduce motion. Item
targets use exact receipt names. Loot valuation reads existing local
references and catalog sale prices, excludes unverified prices and never
adds a price request. Reopening a run uses current prices. Market and NPC
estimates are alternatives. Neither affects direct meso pickups.

Training → Compare maps uses `training_comparison.py` on saved
segments grouped by character, level and map. A named map requires five
measured minutes, one level and at least 90% measured time for the selected
EXP unit. A legacy record without a session clock must have no relevant
gaps. Each eligible run has equal weight in the map median. Only pickup
records with five measured minutes contribute to map meso rates. Select
a map to inspect its qualifying sessions and pickups. Period summaries
use duration-weighted rates, independently of the map median. Drill-down,
CSV and the Drop journal read the same local records.

`recent_items.py` keeps at most 100 exact-item sightings in memory, replacing
repeated reads and never retaining frames. Live observations and history share
one identity; history uses native painted rows rather than per-row widget trees.
The history delegate paints a framed thumbnail and a 32-pixel star
target. Both press and release must hit the same target on the same
item ID. Structural changes cancel a pending press. Watchlist changes
invalidate the affected row cache. Other clicks open the selected item.
Simultaneous sightings keep their top-to-bottom order in history.
An active identity stays in the history model but leaves the displayed
history until its last live or grace-period card retires. A renewed sighting
updates the saved price without creating a second row. The Prices viewport
owns scrolling for both compact cards and history. RecentRows fills its
natural height, routes wheel events to that viewport and maps its visible
region back to row coordinates. Scrolling down into history anchors the
first surviving visible row across insertions and changes in card height.
New rows slide in while older visible rows move down; height changes and rapid
updates are interruptible, respect Reduce motion and preserve the scroll anchor.
Unchanged visible rows reuse their painted content while the active cards or
history geometry move. Each exact item has an independent visual cache, bounded
to viewport neighbors; quote, thumbnail, hover and style changes invalidate only
the affected row. Interrupted insertions retain their current position and opacity.
Price animations advance only changed identities and finish their old glyph
layers; another row's update cannot rewind a settled price. Only visible history
thumbnails enter image demand. Market references are
local snapshot reads, with large rolling prices and muted expired values. History
is cleared on application exit and has no persistent file.

Quest titles, rewards and requirements come from the current catalog.
The reviewed quest registry and UTC gates work offline. The publisher
reports new and renamed IDs for review without scraping quest indexes.

The optional `quest_index` in the GitHub data pack populates
`reviewed_quests`. Titles must match the current catalog ID and exact
name. The pack digest and lookup index change in the same transaction.
An older installation can adopt this section from a previously downloaded
revision. FTS includes the title, region, native chain and reviewed alias.
The store rebuilds quest search rows on schema migration, pack update and
catalog replacement. Aliases add search terms only.

The default quest sort orders matching entries by explicit prerequisites
before pagination. The order uses completed quest requirements and direct
next-quest IDs. Cycles fall back to level order. Quest overview links the
current entry to released predecessors and follow-ups in both directions,
including branches, with up to three rows per list before inner scrolling.
A shared chain title never establishes a link.

The `release_evidence` view gates scheduled events by UTC date, including
early claims from other sources. A separate local Qt timer refreshes
open pages at release without a network request. Released events remain
searchable after they end. Automatic companion records have no separate
entry. See [quest sources](docs/DATABASE_SOURCES.md#quests-maps-and-images).

NPC and quest bulk files join the existing validated reference generation. A
cached old manifest that lacks these files triggers only the missing downloads.
`reference_indexes.py` validates map/quest release indexes; developer and known
future content remain unavailable. `reference_relations.py` builds canonical
quest requirements/reward links and reverse item sources, keeping choice/class
pools distinct. Returning from a source restores the previous tab, entry and
subpage. Quests use NPC portraits; Maps use published symbols and minimaps.

`ReferenceStore.quest_followups` combines explicit next-step IDs with reverse
completed-quest requirements across released entries. It excludes active/unstarted
requirements, self-links and unavailable records, deduplicating direct/reverse
matches. Chain names are presentation labels, not ordering evidence. Quest cards
retain their existing follow-up list and refresh that section when the reference
graph changes, without rebuilding an otherwise unchanged selected card.

`reference_geometry.py` has one cancellable worker for the selected map and
positive/negative caches. Its daily portal index is paired with the current map
render manifest. Direct portal identities must match the exported name, type and
destination fields; coordinates come from that viewer index and its matching,
content-addressed WebP. Scripted, ambiguous or changed destinations are omitted.
Monster positions separately require multiple consistent alignment anchors.
A palette/terrain projection check rejects incompatible minimap crops. When
needed, a bounded thumbnail of the verified render supplies the preview instead.
No full render remains on disk; unscaled decoding is capped at eight million
pixels for projection checks and sixteen million for preview creation. Preview
files are at most 512 pixels per edge / 1 MiB each, limited to 64 files / 16 MiB.

`reference_maps.py` paints only visible markers and supports pointer-centered
wheel zoom, Fit / + / −, bounded drag panning and separate portal/spawn layers.
Numbered pins follow the map's long axis. The Find portal menu and destination
label use the same verified entrance identity, including its position and
destination portal. Overlapping numbers reduce to dots, with the selected
entrance drawn on top. A same-map arrival is highlighted only when exactly one
other verified portal matches the named arrival. A single bounded label follows
the selected or hovered entrance and stays within the preview. Selecting an
offscreen entrance pans it into view at the current zoom. Click and Enter use
ordinary Database navigation for released destinations. Back restores the zoom,
pan, layers, selection and subpage. Maps without verified positions retain
the Connections list. Map controls handle only Lupin widget events. An API
spawn count remains a count of exported placements.

Reader title contrast now shares colored-ink handling across marker and centered
headers. Exact upgrade-suffix validation also applies to independent second reads;
colored title pixels participate in their cache fingerprint. Frame structure and
exact catalog identity remain required. No hooks, process access or game input
are introduced.

`reader/src/tooltip_frame.rs` fits complete native description frames from raw
capture pixels, before title contrast preparation. Left/right hypotheses require
repeated side strokes and a horizontal cap terminating at its corners. An interior
inventory rail visible through the translucent body cannot supply that boundary.
A crafted item's title can sit below the owner. A partial marker uses its
own measured height and position. If the marker disappears on one side of
a comparison, a fully capped pane checks its own centered gold inscription
to distinguish the ordinary title from the lower item line. Neither the
inscription nor the neighbouring pane supplies the name. A separately
framed comparison can complete a
partly visible neighbour or split an enclosing common-rim union, without borrowing
its title. `tooltip_association.rs` binds these frames to inventory sources.
The inventory need not touch the capture edge, and the comparison's right edge
need not align with the inventory. Native tabs, controls, the hovered grid cell,
top cap and two adjacent horizontal frames establish the primary-left layout
before OCR. Two independently capped descriptions may have different widths
and align at either their tops or fitted bottoms. Incomplete sibling recovery
keeps the narrower top-aligned, similar-width family; arbitrary separated or
offset panels cannot establish a positive role. Unsupported or ambiguous layouts are rejected rather
than choosing the closest title. Verified standalone inventory descriptions carry
the same cell/header binding. Given a verified cursor slot, the reader can search
for a rail up to 960 logical pixels from the pane's left edge. A title marker
outside the standard pointer radius needs a measured frame near the source cell
or a frame immediately adjoining that pane. Without a verified source, the
wider geometry can reject a comparison pair when two title markers are visible.
Ordinary unbound descriptions use the standard 740-logical-pixel search and
carry explicit `tooltipPanel` geometry when a complete frame is available.
Marker-free primary headers require the independent frame proof.

At the right boundary of the detected game area or capture, a capped inventory
pane can retain its frame proof when up to one scaled width of the outer stroke
is clipped. The reader measures the exposed middle and inner strokes along the
rail and both visible top corners. Optional `frameRightTrims` metadata carries
the measured clip per pane. Python checks the boundary and the remaining strokes
in the submitted and current frames, accounting for Lupin's own paint. Title,
hovered cell and comparison ownership still require their independent proof.

One proven pair also retains its panel-body geometry independently of its title
markers. Repeated loss of a primary marker or the primary frame cannot restore
an unchanged surviving comparison through legacy selection. A bounded comparison
title-ink proof preserves that rejection, independent of the changing translucent
background. Removing the comparison or establishing fresh independent source
evidence releases ordinary selection. Source searches reject out-of-frame
pointers before calculating crop bounds.

Cold-start ambiguity also uses independently adjoining native frames, without
requiring both title markers to survive. Missing source/header/cap evidence
cannot authorize the nearest equipped comparison. With a proven primary role
and complete current title ink, `PrimaryTitles` reads only that bounded header
at two agreeing resamplings, caching at most 16 results. It never borrows a
comparison title, previous item name or hidden text. Unprovable paired roles
remain rejected; ordinary single/equipped/linked descriptions retain their path.
Source-bound marker OCR failures also use that complete measured header rather
than searching another title. An explicit retry can replace a truncated first
fragment with the two-read complete header. The marker cache replaces its prior
fragment for those same current pixels instead of returning the earlier entry.

`tooltip_association.py` validates this native metadata in the same pixel space
as the recognized name. Version-three metadata carries separate primary/comparison
rectangles (or a single-panel layout), source kind, hovered cell, cursor footprint,
source-header guards and cap flags. Inventory scale comes from its own controls,
with the HUD estimate used only for a bounded search. Source/header guards stay
exact; frame rails are revalidated structurally using Rust's same scaled
middle/outer-stroke sampling, including odd-width antialiasing at 125%. Animated
scenery cannot invalidate a frame merely by changing its translucent colours.
Versions one/two remain readable for compatibility.
Source-cell validation masks old/new cursor footprints only when sufficient
visible evidence remains; pointer motion alone does not invalidate a proven
item. At 1× a failed comparison can retry using a unique captured hand
in each frame within eight pixels of the OS point. Each hand needs its
own outline and palm samples, in-slot hotspot and clear annotation masks.
The two measured hand footprints replace the two estimates. All other
cell, title and frame checks remain active. Changing the visible cell,
name, guard, origin or token clears both the
retained card and brief OCR bridge. Python geometry preserves separate native
panels instead of joining their translucent backgrounds. Annotation placement
avoids the complete source and both native panels; when no safe placement fits, it withholds the
card. These are screen-image proofs with no game-window identity or fuzzy names.
Within the same source cell, retained panels can clamp independently along the
pointer's movement axes. At most four candidate positions per pane are checked,
with shared source/header validation and the complete current primary title.
Both native frames must remain present and horizontally adjoining with overlapping
bodies. This continuity path preserves an established identity only; it cannot
select a new item, swap primary/comparison roles or supply a new shop offer.
Inventory annotation commands name the verified primary `description_box` and
optional `comparison_box` separately from protected inventory geometry. Placement
prefers an eight-pixel gap directly above the primary, shifting horizontally to
avoid the inventory and comparison. Adjacent sides, then below, precede the
general safe-space fallback. Cursor motion projects the description family
without moving inventory protection. Fresh geometry resets its pointer offset;
omitted anchors/comparisons clear reused row state. This prevents a wider card
from jumping above the whole inventory when a safe above-description lane exists.

`shop_dialog.py` locates the To Sell form beside a verified player shop.
The search covers the list and the actual label column, including labels
clamped to the left by the screen edge. A label rectangle only extends
the search and marks pixels to exclude. Detection uses current native UI
structure. The main path checks the magenta labels, paper and exposed
controls. With covered controls, all three labels, caption ink and connected
left and bottom edges are required. If only a strip of the form is exposed,
the detector can measure either side independently. The right side needs
three outlined white fields with consistent spacing, an orange button and
right and bottom frame strokes. The bottom bundle field also has a disabled
gray state. When only the ends of the fields remain exposed, they need
both black caps, fill, right stroke and trim on each field, both footer
buttons and both frame rails. The left side needs three aligned pink
strips, native heading and frame. These searches have fixed candidate limits.
See [shop recognition](docs/SHOP_RECOGNITION.md) for the fallback rules.

`ShopPriceEntry.peek` shares the current capture's geometry between capture
and GUI without consuming a visibility change. Only an existing form can
use the bounded cursor mask. After a full match, a partial read at the
same position can bridge up to 200 ms with independent current controls
and rails. Partial reads cannot extend that deadline. A blank frame or
contradictory controls end the match immediately. Following closure,
source and offer changes still require a new verified shop read. Old
replies cannot change held prices, rows or history. The shop rim check
continues throughout and removes labels when its container disappears.

The GUI passes a scaled, crop-adjusted form rectangle only while it is
visible. The independent canvas checks each measured price at its drawn
position, including during and at the end of a 95 ms move. A change in
overlap animates to 35% opacity or back to full opacity over 110 ms.
Unchanged targets keep their animation. Reduced motion snaps to the target.
Inventory cards and ordinary descriptions stay opaque. The form never
triggers a market request or a scroll.

Shop container guards sample the solid outer frame strokes, excluding the
innermost bevel pixel that blends with sold-out/selected listing backgrounds.
Scrolling invalidates listing authority without invalidating that fixed frame.
The bounded description-cap search shares a single native-pixel grid across
candidate widths, using prefix sums instead of repeated frame scans.
When an initial component read establishes new container guards before it can
accept every row, `ShopRead.retry` queues the immediate follow-up through the
existing immutable-request scheduler. Unchanged shop fingerprints cannot defer
that transition until the periodic locator; a known container does not loop.

Removed Prices cards and outgoing animation snapshots use
`widget_lifetime.retire_widget`. It keeps the widget and
its child wrappers alive through Qt's complete deferred child destruction;
the `destroyed` signal queues release for the following event-loop turn, since
that signal itself precedes child teardown. The queue drains after deletion,
and is not a cache of former cards.

Inventory source-cell comparisons exclude the measured animated hand footprint,
including its top outline seven native pixels above the hotspot. Rust metadata
and Python source/title masks round the same 32-pixel width and extended top
outward, retaining the previous bottom/right boundaries. At 1× the 32 × 37
rectangle can hide most of a 32 × 32 cell. Only when it leaves fewer than
16 shared interior pixels may two verified native hands refine the exposed
region. Both frames must match one of the measured palm and outline patterns
at their respective hotspots, with no Lupin paint crossing either cell.
The tighter mask still needs 16 matching interior pixels. Other scales,
unverified hands, shop rows and titles keep the conservative rectangles.
All remaining cell pixels and title/header/frame proofs remain current.
A narrow exposed strip can
remain authoritative with at least 16 exactly matching native pixels (scaled
with source size), alongside the independent title/header/frame proofs. The
minimum is checked before the exact-byte fast path so a wholly hidden cell
cannot alternate between accepted and unknown as the cursor animates. No grace
delay or guessed item identity is used to hide cursor animation.

## Named item sources

The publisher matches open Classic Maple Wiki shop reports to
unambiguous OSMS NPCs and items, requiring a matching shop location.
A reported shop has no inferred price. Existing local shop prices remain
separate from market prices. Launch and saved prices are labelled as such.
The Settings view separates local check, publication and source check dates.
The publisher audits visible item links and measured rates in the clean
staging database and flags sparse monster tables for review. It excludes
invulnerable monsters and never promotes an inferred relationship.
No live stock or box scraping runs.

Sources uses a per-generation index of the verified local recipe payload. Visible
crafting rows batch exact, released ingredient and output lookups and share the
Arcforge outcome check with the release ledger. Reverse drop rows use released
map and monster records for location context. The community report cache retains
one observation per lookup direction within each item–monster pair. Refreshing
one direction replaces only its own observation. Claims keep their source URLs
and the UI combines the pair into one row.

`reference_drop_notes.py` loads a bounded optional note file from the reference
database's directory at startup. The two in-memory indexes feed the same
released-ID and exact-name checks as saved report lookups. Local notes fill
missing pairs and retain source links plus the review date. The file stays in
per-user data and requires no network request.

## Application updates

`settings_ui.py` owns the reusable, modeless preferences dialog. General, Prices,
Tracking and Updates use the same cards and `AnimatedTabs` as the
main pages. Each page has an independent bounded viewport for short displays;
the normal 520 × 660 dialog also fits at 460 pixels wide without scrolling.
Preferences apply through the existing main-window callbacks.
Market-refresh timing and application-update timing remain separate. Opening
capture tools hides the dialog first; no new capture or background work starts
merely by opening preferences.

`update_service.py` owns one background release/check/download job and the launch/Settings timer. `updates.py` validates exact GitHub assets, pinned OpenSSL Ed25519 signatures, sizes and hashes. `update_delta.py` reconstructs native artifacts with bounded 8 MiB prefix chunks. `update_ui.py` and the tray expose update controls without reflowing Prices. Native installation runs only after a verified download and explicit user action; Linux additionally authenticates through the fixed root-owned helper and re-verifies the payload before the GUI closes. Windows uses its per-user installer; old portable swap code remains compatibility-only. Capture compatibility is an explicit signed field; tracking starts stopped after restart. See [update architecture and release preparation](docs/UPDATES.md).

The two update views can close independently of their shared job. The main
window and tray Quit show one nonblocking confirmation during download and
preparation. Keep updating is the default. Confirming a quit cancels the job
and releases an uncommitted helper. Installer IPC and OS session exits use the
normal shutdown path. If the helper becomes ready while the prompt is open,
commit dismisses it and Lupin closes itself. The helper waits for the app pipe
to close, then owns installation and relaunch.

`update_attention.py` owns the Settings button's repeating watched-item-style
pulse and internal shimmer while an update offer exists. Animation invalidates
only that button, preserves its loop across unchanged status refreshes, and
stops while hidden/minimized or with Reduce motion. The update caption and gold
rim remain as a static indication with reduced motion.

`desktop_environment.py` owns a shared, narrow relaunch allowlist and same-session recovery of missing desktop authentication/schema fields. Only the unprivileged GUI/relaunch uses these values. `update_startup.py` is a Qt-free, bounded regular-file receipt protocol tied to the launched child's PID, exact release version and per-job token. `update_startup_ui.py` publishes readiness only from the GUI event loop after the versioned annotation handshake. Native helpers wait at most twenty seconds and report success only for a live, acknowledged child; the main GUI polls its matching result briefly without polling the network. `overlay.py` limits automatic recovery to two retries, preserves annotation state, revokes writer state on disconnect, exposes manual recovery and stores only fixed-code diagnostics.

Prices search count/results/spacing occupy one clipped `CardArea`, so clearing the field does not wait for a second debounce or layout-gap removal. Interrupted transitions retain outgoing pixels and current item-card identity. Database sorting is a fixed-size popup control in the existing breadcrumb row, preserving navigation and sort state without adding a row.

Ordinary wheel input uses `smooth_scroll.SmoothWheel`, attached only to Lupin's
own scroll areas, lists and scrollbars. One 125 ms animation accumulates/retargets
wheel motion; native pixel/gesture scrolling and scrollbar/programmatic changes
stay direct. Hide cancels motion and Reduce motion bypasses easing. Reference
lists coalesce image-demand work during movement while retaining nearby-image
prefetch. `ThumbnailReveals` crossfades newly delivered artwork in its existing
slot over 120 ms. It shares one short-lived clock per list viewport and repaints
only visible image rectangles. Cached images, hidden views and Reduce motion
settle without a fade. Prices item opening and clearing retain the full 130 ms composited
fade/lift transition. The common factory initializes its actual quote/offer once.
Number rolls cache glyph advances and wrapped labels retain up to eight measured
heights, invalidated by text, font/style and geometry inputs. Resting labels do
not walk ancestors on every paint. Watched expansion settles the affected owner
layouts without invalidating the main window/page stack. Owned tab bars defer
the native stack selection until the slide completes, preventing an early hide
from finishing child animations. Temporary opaque surfaces composite the moving
pages. Departing and intermediate pictures remain fixed for the slide; only the
destination receives own-widget/model/image/number invalidation for live updates.
This prevents card fades, cleanup or new data from changing a page as it leaves.
Reversing direction recaptures the new destination's latest state.
Only pages in the travel range participate. Pictures, observers and event filters
are released on completion/hide; no desktop filter or idle frame timer exists.
Item-detail height follows a 220 ms curve with fixed destination layout, and
automatic card canvases follow that same clock. Card replacement interpolates a
native styled border around unscaled, crossfading foreground pixels. Interrupted
motion starts from its current rendered state. Database count/date summaries refresh
when its updated signal invalidates them; pending/error text stays live. Hidden
Where seen and History build their bodies when selected. Bounded sighting
records use one virtual painted viewport with shared age-roll/fade clocks and
visible-row painting. History paints the loaded date range in one widget.
`card_summary_motion.py` reuses the existing owned-surface observers for the
name, value, metadata and visible watch button during detail-tab movement.
The watch button follows the wrapped title and the market caption and
rolling value align to the right. Each changed part renders directly onto
the card background, preserving antialiased edges on the meso icon. The name/price sections
stay at the top while the body retains its slide and height clocks; unchanged
summary widgets need not repaint on every resize. Quote/digit, thumbnail and
button changes update the corresponding section, including shortened text.
The surface is mouse-transparent and releases its images/observers when motion
finishes, is interrupted, or becomes hidden/reduced-motion. It creates no timer
and supplies no observation, offer or market-price authority.
Refreshes match offer presentation keys: new rows fade/lift over 220 ms while
retained rows move at full opacity. Changed retained content keeps its 130 ms
fade. Interrupted updates reuse current positions/opacities, unchanged data
retains its records/clock, and hidden/finished views release the row motion map.
Performance changes must retain animation effects and durations; Reduce motion
and hidden surfaces remain the explicit exceptions.

`price_views.PriceViews` owns one full-height Prices content view and its return
button, replacing the capped list below an open detail card. It retains the
selected card/subtab and two scroll positions, without duplicating widgets or
item data. Explicit new selections start at the top. Changing market data updates
retained fields without switching views. Only visible details supply external
source/listing demand; on-screen descriptions can take that role while the manual
card is hidden. This navigation has no capture or offer-verification authority.

The Prices scroll area reserves a narrow constant gutter so scrollbar visibility
cannot change card width or end a transition. A brief unknown name in the same
proven shop slot inherits only the prior GUI presentation for two seconds. Its
raw observation remains unknown. Masked shop-title identity can use only its
exact captured list slot plus independent exposed shop guards and a native
description body. Descriptions from shop rows never create a separate price
reference. Matching verified card keys retain their widgets through hover changes.

Cursor and pane geometry update the game overlay. The Prices card key uses the
displayed item and quote, so movement within a verified item starts no card
replacement. Clearing the displayed hover also invalidates the reader's
description rectangle and its reuse proofs. A pointer return makes the latest
frame eligible for the normal read schedule, even when its pixels match the
previous capture. The control panel keeps the card independently during
its two-second grace. `ActiveCards` compares incoming item, page and slot keys
against the retained cards when deciding whether a new source can end that
grace. A recovered listing on the same page leaves the deadline in place.

`CardArea` uses a temporary painted surface for structural changes. Both
the surface and `CardMorph` use the background from the already styled
parent. That same colour fills erased card rectangles and the backing for
interrupted snapshots, including when the selected search result changes.
The temporary widget's initial Qt palette can still be light before it is
shown. See the [Prices redraw and search checks](VERIFICATION.md#white-flash-when-switching-search-results--2026-12-03).

## Weekly usage count

`weekly_usage.py` uses the control window's one-second tick and the existing
fresh Classic World recognition guard. The app samples the guard only while
live reading is active. The **Share weekly usage count** setting defaults on
and applies immediately. A saved choice takes precedence over that default.
The visible description explains the weekly usage signal. Its tooltip and
accessible description name both fields in the report.
A single background HTTPS request per successful
report sends the UTC week and a per-week code derived from a local random seed.
The seed stays in per-user settings. Retry scheduling and successful week
records also stay local. An unsuccessful request backs off for 24 hours.
Test sessions in the private QA environment skip the production transport.

`services/usage` contains the separate Cloudflare Worker and its D1 schema.
The Worker accepts only the current week and a fixed-length code. A unique
database key deduplicates retries and a trigger increments the aggregate in
the same transaction. The public route returns just a status. Observability
is disabled. A daily UTC job removes codes for closed weeks. The owning account
can query the remaining aggregates. See [privacy, retention and operations](docs/USAGE_COUNT.md).
