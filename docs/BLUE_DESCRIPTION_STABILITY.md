# Blue-description price stability — 2026-11-13

This is unreleased source work following the
[inventory and Korean follow-up](INVENTORY_AND_KOREAN_FOLLOWUP.md).
It changes independent description prices, not the ownership of player-shop
listing labels. No game hooks, input handling or game-process access are added.

## Crafted equipment and cursor motion — 2026-12-12

A crafted item's signature can put its name about 24 pixels lower than an
ordinary title at 1×. The two panels in a comparison can therefore have
different title rows even when their top edges align. The reader now checks
a weak marker on the hovered pane even if it sees a clear marker on the
equipped pane. A dark warm patch showing through the pane can also trigger
this check. It requires a complete native frame and two agreeing reads of
the visible glyphs. A markerless, independently capped companion pane uses
its own centered gold inscription to choose the lower title lane. The
inscription never supplies the catalog identity.

When the title is read without its marker or blank margin, a short equipment
name such as Zeco can occupy just 32 pixels. Verified inventory titles can
now retry and display down to 20 pixels wide. Below 40 pixels, a unique exact
catalog name, visible title ink, verified cell, tab header and current native
panes are required. Shop, generic and release-evidence checks are unchanged.

A cursor trail through a future title previously vetoed a correct first
reading. The verified inventory path checks the submitted and current hands.
The shop path still uses the 750 ms trail. On 1× inventories a pair of
positively identified hand sprites can expose the pixels in the corners of
the ordinary cursor rectangle. The same interior and gold-rim checks apply.
No pointer location alone establishes the sprite shape or item identity.

Shop labels sometimes hide the middle of a description's side while leaving
its title and corners clear. The reader can check more of the exposed side
beside the title and between the usual sample positions. It still needs
two sides, a closed top and visible title ink. A scenery line extending
past one side can only be trimmed at a separately verified lower rim.
Shop rows stay visible throughout.

The overlay publishes the final occupied rectangles after movement and
retirement. A previous label that has finished fading cannot mask the next
title indefinitely. A blocked inventory read releases its image fingerprint
and can retry on the next captured frame. There is no recurring retry timer.
See the [replay results](../VERIFICATION.md#inventory-prices-and-crafted-items--2026-12-12).

## Current pixels own the reference

Previously, missing inventory metadata could clear a valid description before
the short OCR bridge ran. That bridge also expired after 400 ms. A temporary
recognition failure could therefore remove a price even though the same blue
window, source cell and title remained visible.

`TooltipReference.current` revalidates an already established identity against
the latest owned frame. A modern inventory reference requires its source cell,
header, primary title and native frames, including the comparison where present.
Missing or rejected new OCR metadata alone does not revoke that independently
current reference. A different OCR guess cannot replace its exact item ID while
the existing source and title pixels still match. Holding a reference does not
establish new availability, a new asking price or a new item identity.

Leaving the source cell, changing its contents, changing opaque title strokes,
closing the description or losing its structural proof clears the reference.
The normal capture-freshness and canvas-watchdog limits still apply. There is
no longer a 400 ms expiry for a description with current proof. The legacy
unproved short bridge remains bounded; an explicitly rejected legacy association
cannot restore a comparison item.

Ordinary generic descriptions retain their explicit current title/panel proof
while the pointer remains within the existing eight-pixel tolerance. A clicked
item-link window can retain that proof independently of cursor position, even
when the pointer moves onto another display. Neither case authorizes a changed
title or an absent blue panel. Generic descriptions still reacquire after larger
pointer movements; they do not inherit inventory-cell authority.

## Motion without identity OCR

For modern independently bound inventory proofs, pointer movement within the
same verified cell can propose a translation of the measured native panes.
The bounded candidates are the pointer delta, its two axis projections and
the unchanged position, checked independently for each pane. This handles
one description reaching a screen edge before its comparison. At most four
positions per pane are tested, with shared source/header/cell work; their
current bodies must still overlap vertically and retain the horizontal seam.
Both panes, source/header/cell evidence and the translated title must still pass
the existing current-pixel checks. An out-of-image cap, unknown source or changed
opaque title is rejected. The reference keeps its exact identity and changes
only measured geometry. Legacy unclassified popup guards cannot use this path.

Capture can reuse such a current source-bound proof after pointer movement
instead of treating every within-cell movement as a reason to repeat OCR.
Generic title/fingerprint shortcuts still require a stationary pointer.
Explicit retries and changed shop pixels retain their normal scheduling.

Two independently complete capped frames can establish the inventory-primary
role with different widths or fitted bottom alignment. Incomplete sibling
recovery keeps its tighter top/width constraints. A failed source-bound title
uses its current full measured header. When visible ink continues beyond a
short marker read, Lupin checks the full header within the same request. Two
full-header readings must agree before Lupin caches and prices that name. An
unreadable full header is cached against its current ink so stationary captures
can reuse that decision. A newly verified inventory title can request its own
spelling retry promptly even if the previous item just retried. A visible price
still requires a catalog match and current inventory and title pixels.

The annotation's pointer region is the actual proved inventory cell, transformed
into screen coordinates, rather than the entire game area. Scaled cells retain
their measured extent; generic rows keep the existing 64-pixel motion limit.
Reusing a label explicitly resets that source-bound mode when it becomes generic.

The label avoids the source and both native panes. During capture latency it
protects both their captured and predicted positions, rather than only the
prediction. This prevents Lupin's own card from covering the current title/frame
and creating a disappear/reacquire loop. Geometry-only updates do not rebuild
the Prices card layout or restart the label's identity animation.

## Shop ownership

Hovering a player-shop list continues to use its listing labels only. A source-
bound inventory window in front of a shop remains independent. An unbound
shop description cannot use the retention path to become an inventory price.
NPC-list exclusion, viewport epochs, exact amount checks and add-item-form
fading are unchanged. See [shop recognition](SHOP_RECOGNITION.md).

## Verification

### Wide panes and bright inventory flashes

The 1.0.9 reader could miss a wide description before OCR. It bounded both the
title marker's distance from the pointer and the search for the opposite rail.
The inventory path now measures up to 960 logical pixels between the left edge
and right-rail candidate. A more distant marker has to belong to a current
frame near the hovered cell or to its adjoining description. If the selected
tab is fully obscured, a wide comparison pair can block generic recognition.
The equipped member cannot supply the hovered item's title.

Rust and Python also recognize the residual pink of a nearly white selected
tab. Both validate the same per-pixel brightness limits and preserve letter
shapes across peak or inactive flashes. Resampled outer rows account for the
same stationary paper in both captures. A fully white tab supplies no selection
proof. Faint orange rims across resized inventory cells can be matched when
both phases fit the same bevel shade and an exposed line corroborates the
change. Changed opaque title strokes, controls, exposed icon pixels and
unrelated tints still invalidate the reference. See the current inventory
checks in [VERIFICATION.md](../VERIFICATION.md).

### Non-equipment inventory follow-up

The native source detector previously tried only selected-tab positions 0 and
4, although its header/grid layout and Python validation already supported all
six positions. A single description on the other tabs could be read generically
outside a shop, but could not acquire an inventory binding or its persistent
current-pixel reference. Inside a shop's cached rectangle, `inventory_only`
correctly rejected that unbound title. The exact absent-source cache could then
avoid repeating a search which was incapable of finding that tab.

The detector now tests all six measured tab positions with the same unchanged
caption, controls, inactive-tab, source-cell and native-panel requirements.
Changing tabs reacquires the header and changes the source token; it does not
transfer the preceding item's identity. No cache TTL, confidence threshold or
shop-description eligibility is relaxed.

A pre-fix native regression fails eight cases on the four omitted tab positions,
with and without a shop. Generated single-item fixtures now exercise all six
tabs, native-to-Python proof adoption and the early inventory phase. Separate
checks require current controls on newly supported tabs and cover selected-tab
pulses at five scales. The real offscreen painter checks consumables, a scroll,
a chair and a material, with/without a shop; their cards survive a missing OCR
reply and clear after a source-cell change. The pinned vendor remains unchanged.
The local GNU reader is rebuilt; installer/Windows qualification and live-game
stress acceptance are separate. Final suite totals are in VERIFICATION.

### Initial-read latency and motion

The first inventory reply previously required the native pane to remain at its
submitted coordinates. The later retention path could reanchor an already shown
price, but could not rescue that first reply. A generated regression reproduces
rejection after a two-pixel/three-pixel pane movement in the same source cell.

Capture now checks whether the same source-bound pane can reanchor on the latest
frame before rejecting it. The source context remains attached to the original
immutable request; the current context is separate. The GUI resolves the OCR name
against its submitted pixels and verifies both contexts before changing only
the presentation's area/pointer. New source cells, changed icon/header/title
pixels, unproved frames and comparison-only candidates still reject. Native
availability observations retain byte-exact source/current title comparison at
the respective positions, separately from presentation.

`MarkerTitles` retains at most 16 recognized complete title lanes. The key covers
the measured lane's dimensions and every current bright glyph's RGBA bytes,
using the existing 150-light title-ink policy; only dark native background may
vary. The remembered native name/area is rebased rather than rerun through OCR.
New or changed titles keep the ordinary one-pass marker recognizer. Marker-free
primary titles retain their existing independently agreeing reads. A clipped
ending, unknown title or lost current source cannot be supplied by this cache.
No full-frame images, prices or item-name guesses enter it.

The 30-request controlled comparison keeps all 30 names and bindings correct.
The median native title stage changes from 74.559 ms to 4.810 ms, with 25 cache
hits; maximum title time is 111.543 ms before and 75.144 ms afterward. New-name
reads still perform OCR. These unpaired measurements on a shared host exclude
capture/compositor/network time and are not a guarantee of first-display latency.
The count of avoided recognitions is stronger evidence than a timing ratio.

Fixed numeric diagnostics now distinguish cell, header, frame, title and guard
rejections using the same cached decision, without repeating proof scans or
logging item/chat/player text. Counters also expose first-result reanchoring and
title-cache reuse. The existing sharing session is preserved. Live observation
stopped when the user paused; no game input or forced resume was used.

### Earlier continuity checks

Focused source checks pass 223 tests. Regressions exercise prolonged missing OCR
metadata through 300 simulated seconds, pointer-driven pane motion, changed
source/title pixels, pane closure, wrong fresh OCR guesses, linked-window
pointer departure, scaled source cells and protection of both pane positions.
The native-to-GUI regression verifies a real admitted inventory item survives
missing/rejected metadata without accepting a different item.

The complete source suite passes 1,400 tests with three skips in 177.775 s;
39 release-tool checks also pass. These checks use an isolated desktop and
private user/cache state, leaving the existing host sharing session untouched.

The private saved-image replay runs actual native IPC, frame/source admission,
GUI annotation construction and the real annotation canvas's placement and
painting. Market/media responses remain controlled. Its 26-case oracle includes
20 correct item cases and six deliberate rejections, with no wrong-item labels.
This is stronger than checking only annotation commands, but is not a live
Wayland compositor or physical Windows capture test.

Private logs and replay results remain under
`evidence/performance-2026-11-13/blue-description/`; they are excluded from
packages. Final full-suite results and preview state are recorded in
[VERIFICATION.md](../VERIFICATION.md). No installer or release publication is
part of this follow-up.
