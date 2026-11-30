# Item market detail

The **Where seen** subtab belongs to selected item cards in Prices and Database.
It shows MesoWatch's recently observed seller, channel, FM room or other map,
asking amount, quantity, optional stock and last-seen age. **History** shows
MesoWatch's reported sale prices by day. Both tabs are available for exact catalog
selections before the local database is downloaded. Cash items also show Sources.
Regular item cards show Overview and Sources as well.

These are sightings, not live availability or purchase links. They can be sold
out before the user arrives. Missing channel/location fields remain unknown.
Lupin does not verify equipment stats from these sightings, so these offers are
not certified clean/unscrolled equipment. Sale-based market references remain
independent and keep their existing unscrolled policy.

## Request and cache lifecycle

`PriceService.listings` owns one `ListingService`, shared by both item views.
Either visible, selected market detail tab supplies demand. Opening Overview,
Sources, a search result, an overlay or a watched item does not download item
details. Moving between History and Where seen uses the same cached item response.
Animated tab transitions check explicit subtab/owner selection without
walking Qt's private page containers;
temporarily showing outgoing pages cannot create another request. Hiding or
minimizing the view removes pending demand and its age timer. An already started
request may complete into the cache.

Each subtab builds its presentation only when selected and visible. On returning,
it reads the latest cached snapshot. Previously loaded charts and rows stay in
place during refresh.

One native helper runs at a time for this service. New selections replace pending
demand; they never create a queue of obsolete items. If a full-market refresh is
already busy, sightings wait without blocking the GUI or screen reader. A later
full-market refresh remains independent of an already running sighting request.

The cache lifetime is **15 minutes from the completed attempt**, independently of
the user's full-market refresh interval. Successful empty results and failed
attempts also retain this cooldown. Reopening the tab or restarting the app
does not repeat a fresh saved request. Once expired, an open tab requests another
copy; otherwise the next visit does. Failures retain the previous successful
data with its original check/publication ages and an explicit refresh warning.
Expiry never makes an old sighting newly current. There is no background sweep
of all items, no notification bot and no per-frame or per-hover network request.

**Refresh** beside **Checked** requests a new copy for the selected item before
the automatic cache expires. The button waits for an in-progress check and for
30 seconds after the item's last completed attempt, including empty or failed
responses. A click can wait for the shared helper to become free. Leaving the tab
or changing items drops that pending click. A check that has already started can
still save its result for the item it requested.

Disk loading, parsing and saving use one bounded `LatestJob` worker. The in-memory
cache holds at most 128 items. The shared SQLite entries cache stores validated
sightings and compact sale series under one key and prunes old non-catalog
entries. An older sighting-only record remains readable and receives one normal
item detail lookup the next time either tab is opened.

## Native source and validation

Both native `lupin-market-fetch` implementations accept a validated
`--listing-item basil:NNNNNNNN` or `cash:NNNNNNNN` argument. They use their ordinary
private WebKitGTK/WebView2 view; no personal browser or game access is involved.
The shared `native/market-fetch/listing_script.h` starts exactly one same-origin
request from the market page:

`/data/markets/Classic%20World/item/basil_NNNNNNNN.json`

The page's current bulk row supplies the listing ID, catalog ID, exact item name
and item/set basis, which the standalone detail document does not itself expose.
The raw detail document must independently report its exact ID, Classic World,
version 2, item kind and a valid publication timestamp. Both IDs, the world,
name and units must agree with the selected canonical catalog item. The service
also rejects older publications and invalid or future publication timestamps.
Exact-ID approved gender spelling uses the same policy as price snapshots.

The native request rejects redirects and bounds the decoded network response
to 32 MiB. It projects at most 500 source listing rows and 30 days of compact
history through the existing 8 MiB UTF-8 IPC limit and 20/25-second helper/parent
deadlines. Python validates asking amounts as whole positive mesos and quantities,
bounded plain-text names/locations and last-seen timestamps. Removed/sold-out,
incomplete or invalid rows cannot become offers. Exact duplicate rows are
removed; the newest 100 validated sightings from that returned sample are displayed/persisted, with a
limit notice when necessary. A partial source sample is never called complete
market coverage.

The helper exits after each lookup, and late output is discarded on shutdown.
Listing failures retain only fixed diagnostics in `listing-last-error.json`,
separate from full-market diagnostics. No seller/chat/draft text enters logs.

## Reported sale history

The source provides a UTC date, median price and observed sale count per day.
Lupin displays the source-normalized amount per item or set. In the sampled set
feed, dividing by the listed quantity would divide a set price by the number
of stars in the set. History reflects source observations, which can include
equipment variants. It has no role in the market reference or overlay comparison.

The initial chart covers seven UTC days ending on the source publication day.
The 30-day range is available when it adds reported days. The chart opens on
that range when all available reports are older than the seven-day view. Point
at a day or use the chart's arrow keys to see its price and count. Days without
reports are left blank. Sparse days show individual prices if the source sample
reproduces the reported count and median. The stored projection contains only
dates, counts, medians and up to four anonymous prices per day. An incomplete
history update keeps the prior chart and its original ages even when sightings
update successfully.

The history chart is a single compact painted widget. It uses the existing
subtab slide and a short plot fade on a changed series. A repeated response
with the same data keeps the plot steady. The range and point selection operate
on the loaded data.

## Shop sighting presentation and ages

- **Checked** is the local completed successful download time.
- **Source published** is the detail feed's generation time, available on the
  status tooltip.
- **Seen** is each seller/location sighting time. It is never reset by refreshing.
- The whole-number asking amount is for the stated quantity, not an inferred
  unit price. The GUI's small coin remains the currency indicator.

The list and scroll position stay in place while a check runs. A failure keeps
the saved rows and shows **couldn’t refresh** beside their checked time. A
successful check can return the same sightings with a newer **Checked** time.

Subtabs use the existing slide animation and fit the minimum-width selected
card. `listing_rows.py` paints exposed sightings inside one scrolling widget;
a 100-row response creates lightweight records rather than hundreds of labels
and layouts. The first loaded result fades in from transparent with an
eight-pixel upward settling motion over 220 ms. A result prepared before its
first show waits for visibility; reopening already displayed rows does not
replay the reveal. The scroll content keeps its final height throughout, so
text and surrounding controls do not shift. On a changed nonempty result, new
offers use that same 220 ms fade/lift and retained rows slide to their new
positions without fading unchanged content. Changed data on a retained offer
keeps the 130 ms refresh fade. Matching uses seller/location/channel/room,
asking amount/quantity and set basis, with bounded occurrence keys for duplicate
offers; it supplies presentation continuity only. An interrupted refresh begins
from the current drawn positions/opacities. Unchanged records retain their age
state, and unchanged refreshes do not restart motion. Minute age updates
retain records and visible rolling digits or text fades through shared
160/110 ms clocks. Hidden rows do not acquire independent animations. Hidden
pages perform no age animation or background listing refresh. Reduce motion
uses the existing app policy, including stopping an in-progress reveal. One
shared reveal clock paints only exposed rows; scrolling and pointer locations
account for the temporary painted offset without adding row widgets.

Verification and live-source evidence are recorded in [VERIFICATION](../VERIFICATION.md).
