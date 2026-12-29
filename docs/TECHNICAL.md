# Technical details

For installation and everyday use, start with the [README](../README.md).
For source setup, tests and build tools, see [Developing Lupin](DEVELOPING.md).
The [architecture](../ARCHITECTURE.md) explains the component boundaries;
[VERIFICATION.md](../VERIFICATION.md) records evidence and remaining platform checks.

## Screen capture and game boundaries

The only game observation is ordinary OS screen capture. Lupin does not open,
inspect or enumerate the game process; read its memory, files or packets; hook a
renderer; send game input or window messages; or parent a window to the game.
It creates and controls only its own windows and helper processes.

One display dropdown selects the capture display. Click **Start reading** and
approve the desktop sharing chooser if one appears. On Windows, Qt captures the
selected display without a portal chooser. Linux Wayland uses the desktop's
screen-sharing portal. A normal launch waits for Start reading, even when the
previous display is remembered.

If shop results appear in Prices but labels are missing, check that the
dropdown and the shared monitor agree, especially on desktops with several
displays of the same size. A wrong selection also puts inventory hovers
outside the expected cursor area. On Wayland, Lupin can realign a single
shared monitor when it can verify its own visible panel there twice. This
check skips manual crops, active Training sessions and older sharing helpers.
For full-workspace sharing the dropdown still controls the selected region.

The primary control changes between Start, Pause and Resume reading. Pause holds
screen reading and tracking; Resume reuses the sharing session. Connection
problems offer an explicit reconnect action. **Settings → Connection details**
shows the existing captured image and diagnostics without starting another share.

Automatic game-area detection uses visible status-bar LV/border pixels, UI scale
and window-caption pixels. The FPS counter and movable minimap are not required
windowed anchors. A borderless full-display view needs corroborating frame
pixels. If bounds are uncertain, reading waits rather than treating the whole
monitor as the game. A manual area selection takes priority until reset.

The OS captures the chosen display; item OCR is restricted to the identified
game area. Static pixel guards detect movement and coverage before drawing new
labels. Capture queues apply backpressure, unchanged shop pixels skip OCR, known
shops use small read regions, and the reader uses two worker threads.

On KDE Wayland, the independent annotation helper uses XWayland for desktop
positioning. Its canvas is transparent to input and cannot accept focus. The
X11 bypass-window-manager flag applies only to Lupin's canvas, keeping it clear
of desktop-panel repositioning. No game window handle or ownership is involved.

Qt plugin lookup is limited to the running PySide installation in Lupin's own
processes. Existing desktop-wide Qt plugins cannot shadow the bundled capture
plugins. Capture helpers communicate through bounded local IPC; connecting to
the sharing helper has a deadline, while the OS consent dialog itself has no
artificial consent timeout.

## Market prices and item cards

The Classic World regular/cash catalog comes from OSMS Data Explorer. One
scheduled collector publishes the MesoWatch reference and 30 dated snapshots
through GitHub. Lupin checks that file on launch and daily for history and
Top Movers. Current prices come from a separate MesoWatch full-market
check at launch and every 30 minutes. **Refresh market** can check sooner
after a two-minute cooldown and restarts the 30-minute timer. Search,
watches and OCR frames read the local reference.

A short-lived native helper loads the public market page through WebKitGTK on
Linux or the shared production WebView2 runtime on Windows, then exits. No browser
application, personal browser profile or DevTools connection is needed. Screen
images, OCR text and searched names stay local. The separate
[weekly usage count](USAGE_COUNT.md) reports only a week and a rotating code.

A validated archive and its reference install atomically. A newer direct reference
takes priority over an older archive. Failed updates preserve last-good prices and
their original ages. Source publication, fetch/check time and latest observed
sale are distinct. Reference validity allows 25 hours from publication. Deal
colors require a verified match, sufficient samples and a sale within 24 hours.

Prices require exact verified game IDs, names, clean condition and item/set units.
Well-formed listing/catalog ID mismatches are omitted, not guessed. Malformed IDs,
duplicates, wrong worlds and generations without exact rows are rejected.
Equipment comparisons assume unscrolled items and do not value individual stat
rolls. NX retail prices never substitute for resale prices. Stars and bullets use
set units. A median is not presented as the amount of a particular sale.

Player-shop labels stay visible while hovering over merchandise. Only an
overlapping verified add-item form fades the affected labels. Inventory
and equipment descriptions outside the list can show their own prices
while the shop is open. NPC vendor rows do not receive price labels.

**Where seen** sorts the complete returned list locally and can request a
verified room position for the selected listing. [Location evidence and
refresh limits](MARKET_LISTINGS.md) are separate from the market reference.
[Top Movers](../README.md#prices) uses shared daily history. An item can have
a history chart without qualifying for the rankings.

The Prices page combines search, compact on-screen listings, watched items and
shared selected-item cards. Search and Database use the same item identity and
market snapshot. Watches use exact IDs. A selected watched item takes precedence;
collapsing the watched panel returns to the on-screen context.

Active GUI cards have a two-second grace period before retirement to recent
items, separate from the current observations required to draw overlays. Recent
items keep up to 100 unique session entries, thumbnails and the last confirmed
asking price; they clear on exit. Quote/age refreshes do not restart structural
animation. Thumbnail downloads have their own bounded cache and never renew
price validity. Private caches and fetched images are not packaged.

## Tracking

The Training dashboard shows session gain, average per hour and recent
pace per hour together. Average uses the entire run and Recent uses up to
five measured minutes. Edit the map label or notes directly beside the
character. Hover ETA to compare the recent estimate with the session
estimate and projected level-up time. **Settings → Tracking** controls
all three in-game overlays independently. Select five-minute rates, session
rates or both hourly rates. In Both, 5m and Avg share the usual space
and an arrow compares recent pace with the average. Per-minute rates
remain on the single-basis overlays.

The dashboard graph follows the live run or up to ten recent saved runs
when idle. Choose EXP, EXP %, Meso or Items, then Per hour or Total.
Select a specific receipt in Items to isolate its curve. Hover or use the
arrow keys to inspect points. A dashed line marks the average on hourly
graphs. Vertical markers indicate map and level changes. Best 5m is the
highest hourly pace sustained over a measured five-minute window.

Expand **Loot value and target** to choose an item by name and a goal.
The time estimate uses confirmed pickups since Start. **View all** on
the Items card opens the same inline section.

Loot estimates use current local prices, including for old runs. Choose
Market or NPC to see alternative sale estimates. The pickup list shows stack
values. Direct meso gains stay separate. Combined per hour includes direct
mesos and the priced portion of loot before expenses. Unresolved, cash and
per-set items are excluded. Market estimates require a fresh matching
unscrolled reference. NPC estimates use the catalog sell-back field.

**Training history** groups map segments for new runs and keeps older records
separate. Choose a character and local calendar period. Select **Trends** to graph
runs from oldest to newest. Hourly summaries divide total gain by total
measured time for each metric. Open a run for a graph or select an
individual map within it. Older runs have totals only. CSV still exports
all saved segments and excludes timeline data.

**Compare maps** ranks median hourly rates by character, level and map.
A named segment needs five measured minutes and at least 90% measured
time. Older records without an active clock require uninterrupted readings.
A level change excludes the segment. Meso comparisons require five minutes
on the pickup clock and exclude legacy wallet changes. Select a map for
the qualifying runs, median, best rate and common pickups.

EXP/meso tracking starts stopped on every launch. Start explicitly enables it;
Pause holds the session and its displayed pace; Stop and save ends it. Starting a
new session resets its totals and initial rate measurement. Moving maps preserves
totals and rate windows while saving map-history segments.

EXP warmup needs 30 seconds of accepted readings, not wall-clock time. Both rate
windows cover up to five active minutes; meso rates have a separate ten-second
minimum. Timers tick each second, while gains, rates and ETA use two-second
snapshots. Pause and context changes appear immediately. A paused session does not
switch to another visible character. Identity must be reconfirmed before Resume.
Percentage progress remains available on a confirmed level-up when raw EXP for
that interval is unavailable. Raw rates and the History coverage note use the
same measured intervals.

Losing visual recognition automatically holds the session, independently of
manual Pause. Timers stop at the last verified frame; the original character
must be confirmed before automatic resumption. A manually selected rectangle
also needs game anchors. Switching desktop focus alone does not pause a readable
game, and unreadable EXP digits alone do not interrupt meso reading.

Meso tracking counts confirmed visible pickup-log arrivals. It does not read the
wallet, subtract potion costs, count trades or estimate profit. Start/Resume and
coverage gaps seed existing messages so an old line is not counted again. Equal
amounts in distinct arrivals can count separately. Fast or hidden arrivals may be
missed. Each total requires two agreeing observations of a new pickup.
Active Training targets ten full frames per second. On supported displays,
intermediate log and HUD tiles target about 15 readings per second when
quiet, 30 during combat and up to 60 for brief pickup bursts. Slow delivery
reduces the rate. Actual rates depend on the desktop and reader workload.
The reader can revisit a small, in-memory strip of unresolved text for up
to 250 ms. Two independent reads still have to agree. The history tooltip
and CSV separate coverage interruptions from unconfirmed pickup readings.
A legacy warning can be a single uncertain frame. Neither count indicates
how many drops were missed.

A separate lightweight worker reads only the pickup crop, so shop OCR cannot
hold up its queue. Per-line position and visual evidence follow scrolling and
fading. EXP and party messages also anchor the log. The **Items** panel shows
the session's unit total and latest pickup. **View all** reveals an alphabetical
breakdown by name, inventory category and quantity. It keeps ambiguous clipped
names as displayed. Expand Training history and select a run or map
segment to see the corresponding breakdown below the list. CSV includes the total and the item list in the segment's row. Each
breakdown can list up to 512 different name/category pairs, and the total
includes any extra units. The receipt supplies the item, category and quantity.
Both the work queue and arrival history are bounded, and Stop releases the worker.

EXP and MESO have separate visibility checkboxes. Their compact overlays stack
beside the bottom-left HUD, narrowing before using the above-HUD fallback. Native
locator pixels stay clear. Hover Recent for its five-minute basis.
Paused, warmup, checking and hidden states remain distinct from accepted values.
The EXP overlay shows ETA below the cumulative gain and adds raw EXP per hour
in Percent and Both modes. The meso overlay shows Paused immediately and Log
covered after one second of obstruction. The Training tab carries pickup
reader diagnostics.

The optional item overlay and local **Training history → Drop journal** use the
same confirmed receipts. A suggested source is not evidence of a kill
or a drop probability. **Connection details** can retain a short pickup
replay in memory when explicitly enabled. Only **Save locally** exports
the crops. [Pickup diagnostics](TRACKING_AND_READER_PERFORMANCE.md)

## Database and sources

The [shared database](DATABASE_UPDATES.md) checks for changes on launch
and every six hours. [Workbook imports](DATABASE_SOURCES.md#downloaded-monster-workbook)
require a user-selected file and manual approval. Reports keep their sources and measured samples keep their dates.

## Shortcuts and motion

Defaults on both platforms are Super/Win+F9 for prices and +F10 for tracking.
Customized bindings are preserved.
Shortcut buttons share one configuration flow. Registration uses Windows
RegisterHotKey, the Wayland GlobalShortcuts portal or an X11 passive grab, never
keyboard hooks, key-state polling or synthesized game input.

Panel, card and overlay transitions are short and interruptible. Reduce motion
disables decorative motion and pauses the header sprite. Hidden/minimized headers
also stop their animation. Pointer-following price labels reuse the current
identified item rather than issuing another market request for each movement.

## Installation, updates and desktop behavior

Normal downloads are Windows Setup, Arch/Manjaro and Debian/Ubuntu native packages.
Portable Windows downloads are retired; existing portable users should close
their old copy and install Setup manually. The supported offline Windows check
is **selftest-windows.bat**, which runs the packaged application self-test without
capturing a screen or interacting with a game.

Windows installs per user to Programs/Lupin. Upgrade/removal asks only Lupin to
close through its local control endpoint. Linux uses the native package manager.
Settings, histories, prices and logs live under per-user paths, not the program
folder. Legacy internal settings/socket/desktop/portal identities remain stable
so upgrades retain data and approved sharing.

GitHub update checks use signed metadata and exact artifact hashes. Launch and
scheduled checks do not install automatically; the user chooses **Download &
install**. Linux authentication goes through the fixed polkit helper and native
package manager. Source checkouts do not automatically check/install updates.
See [update details](UPDATES.md).

Minimize-to-tray is enabled by default with an OS notification. The tray provides
panel, reading, settings and quit controls. If no tray is available, the panel
stays in the taskbar. Closing the panel or Quit stops capture normally; minimizing
preserves it. `--minimize` controls only Lupin through its own IPC.

## Validation limits

Fixture tests, isolated installed checks and Wine transactions are separate from
live acceptance. Native Windows VM desktop/shop capture has been exercised;
physical multi-monitor, mixed-DPI, fullscreen-exclusive and additional-platform
behavior still require validation. macOS is not a supported release target.
No automated browsing, purchases or game control is performed. OCR can remain
unreadable or ambiguous, and upstream market/database information can be delayed
or incomplete. Current source changes are not evidence of a tested installer;
consult [VERIFICATION.md](../VERIFICATION.md) for the exact tested state.
