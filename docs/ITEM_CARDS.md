# Shared item cards

Prices search, watched/recent selections, automatically read inventory/equipment
or linked-item descriptions, and Database items share the same detailed card.
The image, wrapped name and category share a row with the market reference.
The watch control sits immediately after the name block. The right-aligned
Market caption and 19-pixel bold value use a fixed width for each card size.
Changing digits cannot move the star or rewrap the name. Per-set units sit in the market caption. The last observed
sale and sample count share one 16-pixel line. A listing adds 23 pixels for
the current or last seen price and comparison. A short warning can occupy
the market caption while retaining the sale details. Full text remains
available in a tooltip. Overview, Sources, Where seen and History span the width below it. Player-shop
rows retain a compact browsing form; clicking one opens the detailed card with
its asking price and comparison. Clicking its star only changes the watch list.

On-screen items and Recent items use matching two-line cards. The name
and right-aligned market price occupy the first line. A current shop ask
and its difference from market occupy the second. Differences under 1%
keep their direction. The global Paused status replaces repeated notices.
Paused or retained asks use Last seen price. Recent rows show the sighting
age instead of a live comparison. The star in either section toggles the
same exact item without opening its details.

Set-based values use /set and equipment uses Clean for an unscrolled
reference. Hover a live market value or comparison to see the sale time,
sample count and explanation. An automatically identified standard potion variant
remains distinct from an exact item and cannot trigger a watch alert.

The On-screen items panel groups player-shop rows with the same verified
item ID and unrounded price per item or set. It prefers a current listing
over one held during the two-second grace period. The count reflects the
cards shown. The overlay still draws each physical listing separately.
Unknown identities, unreadable amounts and inventory descriptions stay separate.

Recent items shares the live list’s scroll position. The search field and
watched controls stay above this viewport. An identity with a displayed
card stays out of Recent items, including during the two-second grace
period. On retirement, the row returns with its last valid asking price.
The session limit remains 100 identities. Only visible rows and nearby
paint buffers participate in scrolling.

## Ownership and identity

`item_cards.py` is the common detailed-card factory. It requires a matching exact
catalog ID/name before attaching local database details. Missing entries receive
the same summary/tab layout with explicit unavailable-detail text. An ambiguous
OCR identity remains a neutral compact card and cannot acquire another item's
database entry or listings. Matching same-name consumables, scrolls and Cash
equipment can show a standard variant reference when the catalog and release
evidence agree. Those compact cards label the price and keep the watch control
unavailable until the observed variant is identified. Equipment Overview shows
base database stats independently of the native item's rolled or scrolled values.

Automatic descriptions stay in the existing `ActiveCards`/`CardArea` lifecycle:
the two-second grace and bounded session history remain in place. A new item
can replace the active slot directly. A replacement from another source can
end the grace early. This compares incoming item, page and slot keys with
the retained display keys. A recovered listing keeps its prior display
identity, so the inventory card keeps its original deadline. Hover departure
invalidates reader reuse, so returning can restore the overlay through a fresh
read while the card is held. Explicit search, watch, history and shop
selections retain precedence over automatic readings.
The shared factory constructs the first item view; compatible changes rebind
its retained summary/tabs and reusable fact cells. Quotes, report ages and
counts update retained fields. The selected tab and list scroll positions
survive same-item price updates.

`item_overview.py` projects item facts independently of UI/database ownership.
Its groups/cells grow only to the largest displayed model and clear/hide unused
values. Rebinding requires a matching canonical item ID/name, releases old
market detail demand, clears the old source rows and chart, and replaces every item-specific
field. A different item returns to its default tab; same-ID data changes retain
view state. Cash/non-cash schema changes rebuild the inner pages only. Button
presses belonging to a previous item are cancelled.

After the automatic-card grace ends, Prices may keep one hidden detailed shell
and four hidden compact shop rows for reuse. They stay outside active views,
clear asking-row data and release external demand. These GUI objects cannot
establish identity, current observations, offers or overlays. Item replacement
still uses the existing 180 ms card morph and frozen departing pixels; reuse
does not replace the visual transition with an instant swap.

## Browsing and returning to a card

`price_views.py` owns the Prices content switch. The navigation button sits
above one full-height view: either the selected item or on-screen cards/history.
There is no capped second list beneath an open card. Returning to on-screen
items retains the selected card, its subtab and both outer scroll positions.
The list has no return button: clicking an item or choosing a search result
opens its details, reusing the retained object for the same item. A genuinely new selection
starts at the top. Price updates still reach the retained card without changing
the visible view or initiating an individual price request.

The list remains full-height if the shop closes while it is open.
Clearing/replacing the selection and watch-list collapse retain their existing
navigation behavior. Hidden details release visible source/listing demand; an
on-screen description can supply that demand instead when its card is visible.
The navigation state is GUI-only and cannot validate an offer or an overlay.

Top Movers and regular Prices share a fixed viewport beneath the search field
and market status. Search results, Watched items and the current Prices card
travel together in the 130 ms slide. Fast reversals start at the displayed
position. Leaving a ranked item through Back to Top Movers restores the
ranking, filters and scroll position. Inactive Prices views release item
details and image demand while their departing snapshots are still visible.

List/detail navigation uses a **130 ms horizontal slide** between disjoint
full-view snapshots. It does not morph one expanded card across unrelated list
rows or blend their text. The incoming controls move with their displayed
pixels, so input stays aligned; the layout restores after the slide.
Switching items within the detail view retains the
existing card morph and resizing effects. Incoming price, rolling-number and
thumbnail changes refresh the current destination through one coalesced Qt
callback, without changing the outgoing pixels or restarting the transition.
The existing widget-owned motion invalidation mechanism observes only the
destination subtree during that transition; its weak references and timer are
released at finish, interruption or hide. No idle polling or desktop/input
observer is introduced.

## Layout

`PriceCard` supplies both compact shop rows and the detailed summary. Header,
price and metadata rows have stable dimensions for the selected item/width, so
changing digits or quote ages cannot move the tabs. `ItemDetailTabs` measures
Overview's natural height. The selected, automatic and Database cards bind
to their own outer viewport. Sources and Where seen use spare height up to
640 logical pixels and can shrink to 120 to avoid scrolling the summary
around a second list. History grows to 380 with a shared plot height for
both chart modes. Very small panes keep outer scrolling so controls remain accessible.
The listing count and check age share a fixed line above the toolbar.
Newest or Cheapest and the channel menu use up to 90 and 110 logical
pixels respectively. The refresh icon and MesoWatch link sit at the right.
The controls stay visible while rows scroll. A long error has a tooltip. The room image uses the remaining space up to 216 pixels
and keeps its aspect ratio.
Overview contains a plain widget, with two fact cells per row and inline
requirements. It has no nested scrollbar; unusually long content belongs to the
outer Prices/Database page. Sources uses its list's scrolling rather than a
scroll area around another scrolling list. Cash items show Sources, Where seen
and History.

Sizing is established before inserting a new card and measured again on width
or tab changes. `ItemDetailTabs` eases its height over 220 ms while its pages
remain laid out at the destination size. Growing content is revealed through
the moving viewport rather than squeezed or clipped until the final frame.
Automatic cards pass the exact height delta to their `CardArea`; a second height
animation must not trail the tab's clock. Retargeting starts at the visible
height, including a return before the first tick. Quote updates retain the
current geometry and transition clock.

Detailed summaries are top-aligned so temporary spare card height cannot
recenter the name and price fields. During subtab motion,
`card_summary_motion.py` keeps the header, value, metadata and visible watch
control in small live presentation images above the animated body. Rendering
each part on the opaque card color avoids a second blend on the currency
icon's edge during a slide. It uses the existing surface invalidation observers: quote/digit,
thumbnail and watch-button changes remain live, and shortened text gets a clean
native background. No extra animation clock is added. The surface never receives
mouse input and discards its images and observers at completion, hide or Reduce
motion. These presentation images never establish item identity or price validity.

Opening and closing a selected item in Prices retain the full 130 ms composited
fade/lift transition. The factory initializes the price summary with the actual
selected quote/offer once, avoiding temporary empty-price renders. Do not replace
this motion with an immediate swap or a shortened fade to meet performance
targets. Page slides, watched-section expansion and rolling numbers also retain
their durations; only Reduce motion and hidden surfaces bypass their effects.
Cached thumbnails are populated before the new card is shown, so the full card
reveal includes its image instead of capturing an inner image fade at zero.
For late artwork, the placeholder and sprite crossfade inside the existing
slot. Lists share a short animation clock for visible artwork and repaint only
those slots. Hidden lists and Reduce motion settle the images immediately.

`card_morph.py` interpolates the actual styled frame when replacing cards of
different sizes. Foreground text and images keep their native size and crossfade
with the existing short lift. Both the transition surface and the snapshot
backing use the already styled parent's background. Selecting a different
search result uses that same card morph.
When an inventory card appears, changes items or expires alongside a shop, the
item frame morphs independently. Each retained shop row moves at one shared
position through the same 180 ms animation, keeping its text and border steady.
Clipping follows its outer viewport. An interruption captures the currently
visible composition, avoiding a jump to an obsolete endpoint.

Animation work is bounded independently of its duration. Number rolls reuse
glyph advances, wrapped labels cache a small set of measured heights, and
unchanged capture status cannot repeatedly repolish its style.
Watched expansion settles only the affected owner layouts, stopping before
the main page stack. `AnimatedTabs` owns its tab bar/stack geometry and changes
the native current page after the slide, so Qt cannot prematurely hide the
departing page or end its child animations. Adjacent slides keep unrelated
pages hidden; a longer slide shows every page in its travel range.
`slide_surface.py` temporarily composites opaque page images to avoid painting
the complete widget tree each frame. The departing page retains its exact
captured appearance through the slide; background data, child fades and layout
changes cannot dissolve its cards while it moves away. Intermediate pages are
also static. Capture departure pixels before disabling stack painting, otherwise
Qt can return a blank child image despite its visible state. Incoming own-widget
text, rolling digits, models, images, control
state and geometry changes invalidate affected regions. Reversing a slide
promotes its new destination to the latest live state. Nested motion propagates
into a live containing surface. The real widgets keep focus and
input; there is no application-wide or desktop input filter. Completion/hide
disconnects observers and releases pictures, with no resting animation timer.
Database count/date summaries refresh on database updates rather than each
navigation/status tick.

## Scrolling

`smooth_scroll.py` eases ordinary wheel input over 125 ms in Lupin's own lists
and scroll areas. Repeated notches retarget one bounded animation; there is no
queue of delayed scrolling. Lists use pixel scrolling. Trackpad pixel/gesture
input, modified wheel events and scrollbar dragging retain Qt's direct behavior.
External position changes take over immediately; hiding a viewport cancels
motion. Reduce motion makes wheel movement immediate. Event filters belong
only to the app's own viewports and scrollbars, never to the desktop or game.
Reference-image demand is coalesced during wheel animation, with a final demand
update when movement settles and the existing nearby-image prefetch retained.

## Asking prices and refreshes

An expanded shop card retains the asking quantity/amount alongside the shared
market reference. The current page/slot/item must still match to call that offer
current. Closing/scrolling/pausing or losing that offer changes its caption to
**Last seen price**. It remains historical context and cannot establish a live
deal or an overlay offer. Search/history may show a last-seen asking price from
the bounded session record; inventory sightings alone never invent one.

Screen recognition, current-offer validation and annotation construction remain
independent of card enrichment. Card layout runs after annotation delivery. All
reference values still come from the local full-market snapshot.

## Background demand

Stats and cached sources come from the local database. External item-source
requests begin only for a visible Sources view. An automatic cash card showing
its default Sources tab uses cached data until the user activates that tab.
Where seen and the Reported sales view share a 15-minute positive/empty/failure
cache. The default Daily reference chart reads the shared archive and today's
local reference. Only the selected visible detail requests item-specific data.
Widgets build when selected and retain their last display on return.
`listing_rows.py` uses a single painted viewport for the returned sightings.
The parser rejects tables above 8,192 rows. Newest and Cheapest are local
sorts shared across item views. The channel filter resets on item changes.
One expandable map or status fits under the selected offer. The lookup
checks the reported seller and location without collecting the other stock.
See [shop positions](MARKET_LISTINGS.md#seller-reports-and-room-maps).
Only exposed rows paint. Minute age
changes retain visible rolling digits/fades using shared clocks rather than one
animation per row; unchanged refreshes do not restart them.
A new automatic item starts on its default
tab. Visibility uses explicit owner/subtab state, never parent walks through
Qt's private stacked widgets. Shared image demand includes the visible automatic
card, with late media/report results updating its retained rows.

See [the market-listing contract](MARKET_LISTINGS.md),
[the recognition contract](SHOP_RECOGNITION.md) and
[verification](../VERIFICATION.md) for validation and platform limits.
