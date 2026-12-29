# Item market detail

The **Where seen** subtab belongs to selected item cards in Prices and Database.
It shows MesoWatch's recently observed seller, channel, FM room or other map,
asking amount, quantity, optional stock and last-seen age. **History** opens on
the shared daily reference chart. Its **Reported sales** view shows MesoWatch's
sale prices by day. Both tabs are available for exact catalog
selections before the local database is downloaded. Cash items also show Sources.
Regular item cards show Overview and Sources as well.

Both tabs show the complete public list supplied by MesoWatch, including
repeated sellers and incomplete locations. **Newest** sorts by observation
time, newest first. **Cheapest** sorts by increasing asking price. Ties
preserve the source order. The first visit uses Newest and both tabs share
the saved choice across launches. The local channel filter includes Unknown
when applicable and resets when switching items. Neither control makes a
network request. Browser-specific filters and preferences do not apply.
Two checks at different times may show different listings.

Locations put the FM room before the channel. A question mark preserves
the site's uncertainty about a channel. Rows can show grouped copies,
manual listings and reports that an offer may be gone. Shops can close,
move or sell stock after a sighting. Equipment stats remain unverified.
Market references retain their independent unscrolled pricing policy.

## Seller reports and room maps

Select a listing to expand a single compact position view below the offer.
The original listing stays visible above the map and its orange marker.
Select it again or press Escape to close. A missing or unverifiable position
shows **Position unavailable**. A channel or room mismatch shows **Conflicting
location reports**. Neither can change the original sighting.

An eligible selection opens the chosen shop from the public item's
Where to buy table in a temporary private web view. The row and structured
listing must agree on the seller and the structured item key must match.
Only that row can be opened. The helper verifies the seller on the resulting
shop card and reads the room, channel, relative age and pin. It does not collect the merchandise list. A change in stock or
quantity therefore cannot veto an otherwise verified marker. A public seller
name must consist of one to twenty ASCII letters or digits. Placeholder names,
missing room or channel, uncertain channels and removal warnings skip
the lookup. The service keeps at most 16 reports in memory for 15 minutes,
including failed attempts. New selections replace queued demand. A late reply
can populate its own cache entry. Only the currently expanded matching shop
can display it.

Opening an older listing still asks for its shop position. A pin requires
a matching Classic World seller, room and channel, an active offer without
warnings and a shop report less than two hours old. The panel labels the
last known position with its shop age when either report is 15 minutes old,
the listing time is approximate or the reports differ by over five minutes.
The original item time stays visible. Neither timestamp proves the item is
still available. The page waits up to four seconds for the marker.
Refresh can recheck the expanded position after the 30-second cooldown.
A changed selection cannot inherit that pin. A missing marker, stale report,
unconfirmed room or channel, conflicting location and failed check have
distinct messages.

MesoWatch positions its marker relative to its own FM room image. The helper
uses that room number and image for rooms 1–20. Only an HTTPS same-origin
room image is eligible, without credentials or redirects, within 512 KiB
and two seconds. The helper checks the exact room number in the current
small WebP path or the older JPEG path. WebP images must have a single
frame. The current shop header must identify a single matching seller.
Coordinates must be finite fractions inside the map.
The decoder caps source pixels at eight million and scales large images
to fit 768 × 448. Missing or rejected images leave the listing visible without a pin.
The service holds one decoded image per room in memory for the session.
A 20-bit availability mask lets a new shop report reuse the exact background
after checking the source URL, room and new point. It never shares a pin
between sellers. Closing Lupin clears the room cache.

## Request and cache lifecycle

`PriceService.listings` owns one `ListingService`, shared by both item views.
Only Where seen and the explicitly selected Reported sales view supply market
detail demand. Both use the same cached item response. Daily references, the
default History view, are read locally from the shared archive.
Animated tab transitions check explicit subtab/owner selection without
walking Qt's private page containers;
temporarily showing outgoing pages cannot create another request. Hiding or
minimizing a view stops its age timer. After 200 ms Lupin cancels obsolete
item and seller requests unless another visible view still needs them.
Cancellation leaves saved data intact without recording a failed attempt.
Already validated results can finish saving.

Each subtab builds its presentation only when selected and visible. On returning,
it reads the latest cached snapshot. Previously loaded charts and rows stay in
place during refresh.

One short-lived helper retrieves the selected item. When the user
selects a shop, Lupin reuses that loaded page for the same item if it is
available. A cached list may require one cold page load. A second seller
on that page can reuse it, with a fresh identity and pin check. A retained
view is released after 45 seconds idle or when the selected item loses
demand. There is no background queue of seller lookups. An explicit click can
start a second, independent helper for the selected position as soon as a
validated preview contains that seller. Each has its own pipe, private
profile and diagnostic file. Only one position lookup runs at a time,
and a new click replaces any queued click. A pin can stay open across
completion only if the exact same listing survives. A reply for a
collapsed row can populate the seller cache without reopening the map.

An in-progress full-market web view defers new lookups. The updater
signals when it releases the view, so pending demand resumes immediately.
The daily archive download does not delay either lookup. A later full-market
refresh remains independent of an already running sighting request.

On a cold lookup, each growing batch contains the current prefix of the
same publication and the expected count. The panel shows the verified
rows immediately and updates the listing count. A timeout or interrupted
transfer can leave usable rows marked **incomplete**. They remain in the
bounded session cache and disappear on exit. An existing complete list
takes priority, with its original age visible while refreshing. A rejected
identity, conflicting price or invalid row cannot create a partial result.
A batch never starts a separate network request.

The cache lifetime is **15 minutes from the completed attempt**, independently of
the shared market schedule. Successful empty results and failed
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
cache holds at most 128 items and 16,384 total displayed rows. It evicts
whole older items under pressure. The SQLite cache stores the offer order
and compact sale history together. Records from older helpers remain visible
with an older-format label until refreshed. A cache created before sale
history was available still receives one lookup to fill that history.

## Native source and validation

Both native helpers validate the eight-digit item key and open the matching
`?item=` route in the ordinary system web view. They use the page's selected
item loader and wait for the default **Where to buy** table. The browser
profile and the user's tabs are independent. No game integration is involved.

The page's market list must be Classic World, version 2 and non-preview.
The loaded item must independently match the world, ID, kind, version and
publication requirements. Catalog ID, display name and item/set basis must
match the requested item. The helper checks structured row identity when
present. It uses only the buying tab and its local Show more buttons.
On Linux a user stylesheet suppresses layout of the offscreen document.
The reader still uses the page's DOM fields, text and inline marker coordinates.
On both platforms the native poll advances table expansion and
checks for a marker. The helper delivers the first visible rows immediately.
Subsequent polls can group several local expansions, yielding between clicks
after two seconds of work. Linux uses nice 4 for interactive detail lookups
and nice 10 for the background market list. Approximate ages use a common time
origin across the preview and full table. The original timestamp takes
priority whenever available.

The helper preserves the site's seller order and reads the displayed map,
FM room, channel, uncertainty, stock, copies and status alongside the
offer price, quantity and sighting time. Site promotions are excluded.
Personal filters and preferred sellers are never applied.

For a bundle of two or more items, the site can supply a fractional
per-item price while displaying a rounded whole amount. The shared native
reader accepts the number printed in that same row's amount cell when
the structured price is positive and finite and the difference is at
most 0.5 meso. A displayed amount must be a positive whole number, with
optional correctly grouped thousands separators. Copy badges, stock and
seller labels cannot supply the amount. Missing or conflicting amounts,
fractional prices for a single item and fractional per-set prices fail
the check. An ordinary structured whole price remains authoritative.

Some bundle listings print a decimal unit price directly. Only per-item
bundles can use it, with one to four decimal places, valid grouping and
a matching structured amount to the displayed precision when supplied.
Python verifies the numeric value against the printed text on receipt and
on cache reload. The list uses the printed amount for these listings.
A price rejection allows one recheck of the same rendered table after
240 ms without a new market request. A persistent failure discards the
partial view and retains any previous complete result.

The buying tab can show a higher total than its table has offers. On each
page Lupin counts seller rows and adds the number remaining on the **Show
more** button. To use a lower total, two growing prefixes under the same
badge must predict the same number. The final table must have grown to
exactly that size with no button left. Only known seller rows and at most
one identified listing prompt are eligible for this fallback. A single
page, a changing total, repeated rows without growth or unknown row types
cannot establish a lower count. The normal exact badge match still works.

Every offer in the final table must validate. An explicit empty state is
required for zero offers. A mismatch after a preview gets a short local
recheck. A malformed or incomplete table keeps the last successful
result at its previous check time. The shared service can save a separately
verified sale series if the table fails. The legacy two-source merge is
only for older records and helper replies. It never adds rows to a new
website table.

Each lookup rejects tables above 8,192 rows. The app accepts at most
40 progress messages, 8 MiB per document and 32 MiB across the entire
response. Item lookups have ten seconds to show progress. The first
item and table milestones can renew that interval before rows appear.
Each increase in verified offer count allows up to 15 seconds for more
progress. The entire lookup is capped at 60 seconds. Repeated counts
cannot extend the deadline. Individual map lookups retain the 20-second
deadline. These budgets do not cause retries or change the cache lifetime.

`listing-last-error.json` and `shop-last-error.json` store the last failure
and timing summaries for up to five preceding failures of that type in
the same run. Timings include elapsed milliseconds, the last stage reached,
time since progress and the verified row count. They contain no seller or
item names, page content or images. These files stay local.

The helper exports at most 30 UTC days of sale aggregates
and four anonymous prices per sparse day. No raw sales enter IPC or the
cache. Fixed failure diagnostics omit seller names and page content.

## Daily market references

The default History view shows shared prior dates and the latest local reference
for today's UTC date. Its caption gives the actual publication time. A live
refresh can replace today's point. The daily archive owns prior dates, and
missing dates stay empty. Each point uses a comparable 24-hour sale reference
with its item/set unit and reported sample count.

Daily reference and Reported sales share a fixed chart height with a brief
transition inside the card. Only the selected source has active work. If a
local archive read fails, the chart keeps its last successful points and
shows the error. Reopening the view can retry that publication.

## Reported sale history

The source provides a UTC date, median price and observed sale count per day.
Lupin displays the source-normalized amount per item or set. In the sampled set
feed, dividing by the listed quantity would divide a set price by the number
of stars in the set. History reflects source observations, which can include
equipment variants. It has no role in the market reference or overlay comparison.

The chart fits the reported dates and draws a single date as a centered point
or set of points. **7d** covers seven UTC dates ending on the source publication
day. **All available** includes every reported date in the source's output, up
to 30 UTC dates. The choices appear only when both recent and earlier reports
exist. Otherwise the chart shows the available reports directly. Point at a day
or use the chart's arrow keys to see its price and count. Days without reports
inside the displayed span are left blank. Sparse days show individual prices if
the source sample reproduces the reported count and median. The stored
projection contains only dates, counts, medians and up to four anonymous prices
per day. An incomplete history update keeps the prior chart and its original
ages even when sightings update successfully.

The history chart is a single compact painted widget. It uses the existing
subtab slide and a short plot fade on a changed series. A repeated response
with the same data keeps the plot steady. The range and point selection operate
on the loaded data.

## Shop sighting presentation and ages

- **Checked** is the local completed successful download time.
- The **Checked** tooltip gives the underlying snapshot age. The website
  can show newer shop reports in the same view.
- **Seen** uses the row timestamp. If the page supplies only a relative
  time, Lupin indicates that the age is approximate.
- The displayed asking price uses the site's item or set basis. Bundle
  quantity, copy count and remaining stock describe distinct things.

The list and scroll position stay in place while a check runs. If a check
fails, Where seen shows the reason and the age of any saved results.
The cache stores a fixed reason code alongside the existing failure flag.
Timeouts, unverified prices and incomplete lists have distinct messages.
Unknown reasons use a generic message. No error text from the site is
displayed or saved. A successful check clears the warning and can return
the same sightings with a newer **Checked** time.

The compact filters and circular Refresh button stay above the scrolling list.
A gold arrow indicates a pending refresh after 150 ms. Its 900 ms rotation
stops on completion. A check or warning stays briefly in the same spot.
A disabled button alone can indicate the existing 30-second cooldown.
An expanded position has its own indicator. A still-valid map for the same
listing can remain during the check. A changed or conflicting report cannot
borrow an old pin. History displays a soft moving highlight behind its plot.
These effects make no requests. When there is room,
each seller, location and asking price share one line with quantity and
age underneath. Narrow rows wrap to protect the price. The map scales
inside the expanded listing while preserving its aspect ratio.

Subtabs use the existing slide animation and fit the minimum-width selected
card. `listing_rows.py` paints exposed sightings inside one scrolling widget;
large replies use lightweight records with no per-row labels or layouts. The first loaded result fades in from transparent with an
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
