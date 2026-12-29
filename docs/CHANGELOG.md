# Change notes

The [GitHub releases page](https://github.com/zhuffman68/lupin/releases) is the
source for published downloads. A local version note or successful build does not
mean that version has been published. Current test results and platform limits
remain in [VERIFICATION.md](../VERIFICATION.md).

## 1.0.13 · December 29, 2026

[Release notes and installation](PATCH_1.0.13.md) · [Downloads](https://github.com/zhuffman68/lupin/releases/tag/v1.0.13)

### Database

- Fixed the last tile shifting sideways or getting cut off in category menus, including **Items → Equipment → Earrings**.

### Prices

- **Where seen** shows shop positions again after MesoWatch changed its shop cards and room images. Lupin still checks the seller, room and channel before showing a pin.
- Fixed timeouts when MesoWatch’s total differs from the number of offers in the table. Large lists get more time while new offers arrive.
- Inventory pricing now follows the correct row when hovering lower slots. Bright tabs, new-item outlines and stack quantities are less likely to interrupt a price.
- Shop prices fade over the **Add Item** window more reliably after moving the shop, including when the bundle field is disabled.

### Training

- See total gains, session averages and recent hourly rates together. A live graph tracks EXP, percentage progress, mesos and item drops. Choose the in-game rates under **Settings → Tracking**.
- Expand **Loot value and target** for farming goals and estimated NPC or market values. These are estimates before expenses.
- Open **Training history** to explore saved runs, map changes and trends. New sessions include timelines. Older records keep their original totals.
- **Compare maps** ranks spots for the same character and level. Runs with at least five measured minutes can now qualify despite brief interruptions.

## 1.0.12 · December 22, 2026

[Release notes and installation](PATCH_1.0.12.md) · [Downloads](https://github.com/zhuffman68/lupin/releases/tag/v1.0.12)

### Prices

- **Where seen** shows results in batches. Open a shop map as soon as a listing appears. Fixed missing position markers after MesoWatch changed its seller pages. If a lookup times out, verified results stay visible and you can retry with **Refresh**.
- On-screen and recent items now share one scrolling list and the same layout. Star an item from either section. Identical offers share a card while each in-game listing keeps its own label.
- Lupin checks MesoWatch at startup and every 30 minutes. **Checked** shows the last successful check and **Published** shows the age of the price list. **Refresh market** still lets you check sooner.
- New items preserve your scroll position. Active cards stay out of Recent items until they close. Small differences below 1% retain their direction.
- Room images can be reused across sellers. Lupin checks each marker individually, cancels outdated searches and gives a lookup up to 30 seconds while results arrive.
- Top Movers and prior dates in History still use the shared daily archive.

### Training

- **History → Compare maps** shows median EXP and meso rates, run counts and training time for the same character and level.
- Lupin reads faster during pickup bursts and can recheck a recent message. Recognition handles more repeated drops, bright backgrounds and enlarged text. Pickups still need two matching readings, so obscured or very brief messages can be missed.

### Database and settings

- Lupin checks for database changes at startup and every six hours. **Settings → Updates** shows source dates and a link to the review report. A failed check leaves your saved data available.
- Restored 32 quests, including The Circulation Desk and Defeat King Clang. Search by questline or step and follow the links between prerequisites and rewards.
- Quest availability updates separately from the catalog. Reviewed events follow their UTC schedules. NPC prices distinguish launch and saved values.
- Retired automatic NiaMeowDB and GMS Hub requests. Provider checks stop automatic retries after a 403 or 429. Local workbook imports remain available.
- Connected display controls take up less room. Open the display picker for full details.

## 1.0.11 · December 18, 2026

[Release notes and installation](PATCH_1.0.11.md) · [Downloads](https://github.com/zhuffman68/lupin/releases/tag/v1.0.11)

**Upgrade notes**

- Removed Korean translation and both bundled models. The smaller app now has Prices, Training and Database tabs.
- Added a weekly usage count, enabled by default. After a verified live read it sends only the week and a rotating code. Disable it in **Settings → General → Privacy**. [Details](USAGE_COUNT.md)
- Lupin asks before quitting during update download or preparation. After upgrading, reconnect your display with **Start reading**.

**Prices**

- Compare the largest daily and weekly moves in **Top Movers**. Each ranked item has at least 15 reported sales on both dates and a change of at least 5,000 mesos.
- Shared daily prices give new installations immediate history. **Refresh market** checks for a newer reference. Switch between daily references and **Reported sales** in History.
- Browse the full returned **Where seen** list, filter by channel and remember Newest or Cheapest across launches. Click a listing for the last known shop position when the room and channel agree. Refresh can retry an expanded position. Initial results appear while the rest load.
- Corrected rounded and fractional bundle prices such as Silver Ore. Standard variants are identified for ambiguous consumables including Red Potion, Blue Potion and Elixir.
- Improved recognition of crafted items, short names, wide tooltips and right-edge equipment comparisons. Wayland capture can correct a misplaced overlay when matching monitors are distinguishable from Lupin's own visible panel.
- Item cards show the watch star beside the name, a larger right-aligned value and a compact sale summary. Sources, Where seen and History use spare vertical space. Refresh feedback keeps cached rows visible.

**Training**

- Track item quantities and images alongside EXP and meso gains. The optional item overlay shows the latest pickup. History, CSV and the local Drop journal include saved pickups by map.
- Faster sampling on supported displays and improved letter and movement recognition help follow rapid, repeated drops through party EXP and fading messages. Coverage interruptions and unconfirmed pickups are now tracked separately.
- Updated the compact EXP and meso overlays, pace display and training panels. **Connection details** includes an optional local pickup replay that starts off.

**Database and settings**

- Drop pack 7 contains 201 monster–item relationships, including Darkwood catalysts, post-update throwing-star reports and Manhole Cover from regular Ligators. Its 99 historical samples are dated. Hover over a drop to compare reports.
- **Settings → Updates → Drop reports** can download or import an English GMS Hub workbook. Optional daily checks leave changes pending for review.
- Added verified Hearth and Hollow equipment, holiday rewards, Firefly Earrings and Aurora Stamp exchanges.
- The narrow window uses the available desktop height. **Reset window size** restores the default. Refresh and tab animations respect Reduce motion.

## 1.0.9

See [the patch record](PATCH_1.0.9.md) for downloads, installation and verification.

- Database shows more monster drops and item sources, including named shops, quest start items, crafting routes, reward boxes and past Cash Shop offers. The built-in source pack can update from GitHub between releases. Narrow navigation keeps the current category readable.
- Item cards in Prices and Database show daily sale prices and counts in **History**, with seven- and 30-day views. **Where seen** can refresh recent shop sightings on demand.
- Inventory prices handle wide scroll titles and the combined flash of inventory tabs and new-item borders more reliably.
- English-to-Korean translation recognizes “congrats” and its common short forms.

## 1.0.8

See [the patch record](PATCH_1.0.8.md) for downloads, installation and verification.

- Inventory prices stay visible through flashing inventory tabs and blinking new-item outlines.
- Shop price labels fade where they overlap the add-item window, including when those labels cover part of the form as it opens.
- Price cards stay steady as hovered items appear or disappear.
- Database adds Forgotten Hollow, including its maps, monsters, quests, gear and shops. Mano and Stumpy Black Sacks show their reported Kerning City Party Quest reward source.

## 1.0.7

See [the patch record](PATCH_1.0.7.md) for downloads, installation and verification.

- Database maps show numbered portals and their destinations. Find portal
  highlights the entrance and pans it into view, while Back restores the
  selection and map view.
- Meso tracking handles rapid pickup bursts more reliably, keeping short-lived
  messages while OCR is busy and recovering amounts that were initially unreadable.
- Tracking can recover after losing sight of the game even while EXP digits
  are unreadable, without resetting the session or counting hidden gains.
  Clearer messages distinguish a visibility hold from paused reading.
- Item names and prices stay steady while switching detail tabs; tab slides,
  resizing, live price updates and watch controls remain active.
- New shop-location sightings fade and slide in when Where seen refreshes;
  existing rows move smoothly without flashing. Removed the item/reference
  count line above on-screen prices.
- Adding items to a player shop no longer fades and shifts the cards already
  visible in Lupin. New/removed cards animate individually, with existing rows
  moving smoothly when their position changes.
- Inventory prices recognize more long scroll titles and equipment descriptions,
  including unequal comparison panels and descriptions fitted to the bottom edge.

## 1.0.6

See [the patch record](PATCH_1.0.6.md) for downloads, installation and verification.

- Find recent shops in the **Where seen** tab on item cards in Prices and
  Database: seller, channel/FM room or map, asking price, quantity and sighting
  age. Results load when opened, animate in and stay cached for 15 minutes.
- Search, watched/recent selections and inventory descriptions share the same
  detailed cards. Click a shop row for its full card; full-width tabs and paired
  stats make Overview easier to browse.
- On-screen items use the available height. Moving between the list and item
  details retains scroll positions and uses a clean slide without doubled text.
- Reduced interface stalls during screen reading, card changes and crowded shop
  hovers. Page slides, card resizing, wheel scrolling, watched-item expansion
  and rolling numbers retain their animations while doing less repeated work.
- Steadier inventory prices through brief unreadable frames, moving descriptions
  and small pointer movements, including consumables, scrolls and materials with
  a shop open. Shop-item hovers continue to use listing labels only.
- Market refreshes, image loading and large description searches do more work in
  the background. Unchanged overlays and hidden pages avoid unnecessary updates;
  the reader starts when needed and releases idle resources.
- Korean reading handles clear chat messages with unreadable timestamps/senders
  and slightly varied bubble colors. Translation checks shortage and negation,
  improves party/skill wording and discards results for messages that have moved
  away or changed.
- Prices and Database share image caches. Korean translation loads on demand
  and can release after an idle interval; both local models remain included.
- Window placement is remembered. Settings can clear cached installers, and
  Linux packages omit unused debug data while retaining the translation models.
- Safer shutdown and updates on Windows while screen readers are finishing.

Implementation, measured results and platform limits are recorded in
[the performance work log](PERFORMANCE_PASS.md) and [verification](../VERIFICATION.md).

## 1.0.5

See [the patch record](PATCH_1.0.5.md) for installation and verification details.

- Shop prices can use a complete first read immediately, including when a
  description touches unused space beside a listing.
- Inventory prices can appear before shop repair finishes. Repeated tooltip
  checks and alternate readings reuse unchanged pixels to reduce delay and CPU
  work, while changed items, scrolling and NPC shops retain their checks.
- Database maps show verified portals with destination names and links to other
  released maps. A separate Spawns toggle keeps portal views uncluttered.
- Map previews support zoom controls, mouse-wheel zoom and drag panning. Back
  restores the previous map view, and Fit resets it.
- Quest cards link to follow-up steps, including Rowen's Cursed Dolls chain,
  using completed-quest requirements as well as explicit next-step links.
- Korean reading detects complete chat-history rows without including scenery
  behind the text. Lupin beside the game and moving chat backgrounds no longer
  restart or mask those reads. Difficult rows yield to other messages;
  timestamps and channel badges stay out of translations, and interrupted reads
  can retry.
- Market-status ages roll their changing numbers while the surrounding text
  stays steady, including when the source has not published newer prices.

## 1.0.4

See [the patch record](PATCH_1.0.4.md) for downloads, installation and verification.

- Meso pickups keep counting while EXP values are being confirmed. Briefly
  unreadable character text holds the affected reading without restarting the
  session; a different character still pauses it safely. Waiting messages now
  distinguish a covered log from a delayed or unreadable reading.
- Shop prices reuse verified unchanged pages and avoid redundant reading.
  Newly opened or scrolled shops receive earlier reader time, and complete rows
  can appear while missing rows are still being checked.
- Inventory prices stay steady while a new item's orange highlight animates,
  including the blended border beside a weapon's icon.
- Shop labels fade more reliably when the add-item price form opens or moves
  over them, including when labels hide part of the form. Only overlapping
  labels fade. Moving the pointer over a verified form's controls no longer
  incorrectly ends the fade while other native form evidence remains visible.
- Settings pulses and shimmers while an application update is available.
  Reduce motion keeps a static update indicator.
- Settings uses compact General, Prices, Tracking, Translation and Updates
  pages, with matching cards and sliding navigation. Translation controls stay
  in sync with the main page, and the main window remains usable while editing.
- Shop rows touched by item descriptions recover more reliably after scrolling.
  A missed row no longer holds back other new prices or keeps the previous
  page's labels in place.
- NPC buy, Buy Back and sell lists stay excluded when changing inventory tabs,
  including empty Set-up pages. Separate inventory and equipped-item descriptions
  can still show prices, including when they overlap the NPC shop.

## 1.0.3

See [the patch record](PATCH_1.0.3.md) for installation and verification details.

- Shop prices and comparisons stay visible while hovering and scrolling,
  including orange-selected rows and pages with sold-out listings. Covered
  currency text and characters moving behind a shop no longer interrupt labels.
- Inventory and equipped-item prices appear with less delay and flicker, including
  personalized equipment, equipped comparisons and items near the window’s edges
  while shops are open. Animated hand cursors no longer make inventory prices
  repeatedly disappear and return; new-item highlights and scenery behind
  descriptions no longer interrupt an otherwise verified item. Inventory price
  cards prefer the space directly above the hovered description.
- Only shop labels overlapped by the add-item price form fade, then brighten when
  it closes, even when labels initially cover its inputs and buttons. Other
  labels stay visible while the listings are checked again.
- Recent-item history updates more smoothly as items are added.
- Animated card changes use safer cleanup to prevent native crashes.
- Sold Items windows no longer replace active shop listings.
- Market status shows when the source's prices are old and when Lupin will check again.

## 1.0.2

See [the patch record](PATCH_1.0.2.md) for validation and platform checks.

- Shop sales-summary panels, including “Total Sales / Total Received,” are
  excluded from item pricing so the actual shop listings can be read.
- Shop browsing prioritizes newly visible listings for 1.5 seconds after scrolling,
  including labels over an item description. Previous-page references cannot
  move onto new listings, and normal hover behavior returns after browsing stops.
- Duplicate item names require visible item evidence before receiving a market
  reference. An unpriced Blue Moon top cannot inherit the earrings' price.
- Late OCR and covered-row recovery cannot restore an asking price or item ID
  after its visible source changes or the shop disappears.
- Re-reading changed shop pixels preserves an active OCR request's timeout.
  Search by exact item ID works even when market data is missing or old.
- Clipped non-scroll names ignore hypothetical scroll-color hints, including
  Ink-and-Wash Painting Name Tag Ring. Quotation typography and missing spacing
  around quoted names receive conservative normalization.
- Inventory descriptions and comparison panels are associated with the hovered
  slot across supported window positions instead of choosing the nearest title.
- Price status distinguishes unidentified items, unverified variants and missing
  sales data. Combined-variant references remain withheld until verified.
- Windows staging requires its reader and runtime resources. Package checks
  select an explicit release and report missing migration coverage.
- Retired provider-selection and overlay paths are removed while saved settings
  and upgrade compatibility are preserved.

## 1.0.1

- Tracking automatically holds when Classic World can no longer be recognized,
  including manually selected capture areas. Timers, gains and pace are preserved,
  and returning to another character cannot silently replace the current run.
  Stop and a new Start release the previous character binding, including after
  a paused session. A tracking-hotkey pause stays manual during recognition loss.
- Meso tracking follows pickup lines through scrolling and fading, recognizes
  EXP, party and item messages as scrolling evidence, and preserves uncertain
  reads without treating them as an empty log. Pickup reading has its own bounded
  worker so shop OCR cannot delay it.
- Market refreshes follow the actual snapshot expiry, removing the gap between
  expired prices and the next scheduled fetch. Old source data uses bounded
  retries; refreshed shop labels update without hovering or rereading the shop.
- Periodic update checks catch up after a busy reader, cooldown or server retry
  deadline. Disabling launch checks cancels a pending launch request. Native
  notifications open a compact review with release notes, Later and Download &
  install; the same version is announced only once.

## 1.0.0

The first stable release brings together Prices, EXP/Meso Tracking, Translation
and Database, with the refinements below.

- Prices search results and their match count return together when cleared,
  preserving the existing shop/item cards without a second layout jump.
- Database sorting uses a compact popup in the existing breadcrumb row.
- Page-footer shortcuts use brighter, larger, bolder text in the same position
  on every tab, including both translation modes.
- Enter dismisses the Korean writer without a late preview resizing it. The
  translating/copied notice follows it into the same corner with a short
  transition and an independent expiry timer.
- Outgoing Korean uses verified game terminology for MapleStory, party quests,
  towns and common market shorthand while preserving exact item names. Scoped
  checks reject lost names, numeric roles, questions or negation.
- Source-preview desktop launchers refresh their own stale runtime paths;
  existing installed shortcut identities and custom assignments are preserved.
- Linux restarts retain desktop authentication and schema settings; a new
  launch can recover missing settings left by an older updater.
- Overlay startup uses a versioned handshake, bounded retries and a visible
  recovery action. Update success waits for the new app and its overlay helper.
- Windows update helpers run outside the installation directory and require a
  matching live-child startup receipt before reporting success.
- Gloves Attack Scroll: Chaos has user-confirmed availability. Verified,
  reachable catalyst recipes establish 14 further scroll outcomes. Fresh,
  exact native item observations can establish circulation independently of a
  recorded market sale; availability never supplies a missing price.

Package and publication verification is recorded in [VERIFICATION.md](../VERIFICATION.md).

## 0.17.10

- Clearer Database browsing, remembered sections and compact breadcrumb links.
- Broader Korean message coverage and bounded continuous-scan scheduling.
- Developer documentation consolidated; retired portable helpers removed.
- README header image markup adjusted to preserve the transparent presentation.
- Compact clipboard-only Korean writer beside the game HUD, with shared draft
  state, bounded preview expansion, OCR exclusions and native-focus fallback.

## Historical patch notes

These records preserve the behavior, local artifacts and acceptance limits at
the time. Follow current development and installation guides for current commands.

| Version | Main changes | Record |
| --- | --- | --- |
| 0.17.9 | Native-installer-only distribution; Korean reading and README revisions. | [Notes](archive/patches/PATCH_0.17.9.md) |
| 0.17.8 | Korean phrase handling, rescan reuse and translation history. | [Notes](archive/patches/PATCH_0.17.8.md) |
| 0.17.7 | Signed GitHub updates and steadier price-card transitions. | [Notes](archive/patches/PATCH_0.17.7.md) |
| 0.17.6 | Price-history transitions and hovered-description cards. | [Notes](archive/patches/PATCH_0.17.6.md) |
| 0.17.5 | Price-card grace, history animation and shop-label stability. | [Notes](archive/patches/PATCH_0.17.5.md) |
| 0.17.4 | Five-minute rates, retained pause pace and stable identity. | [Notes](archive/patches/PATCH_0.17.4.md) |
| 0.17.3 | EXP validation recovery and clearer reading states. | [Notes](archive/patches/PATCH_0.17.3.md) |
| 0.17.2 | Compact tracking cards, independent clocks and NPC-hover fixes. | [Notes](archive/patches/PATCH_0.17.2.md) |
| 0.17.1 | Tracking placement and separate overlay visibility controls. | [Notes](archive/patches/PATCH_0.17.1.md) |
| 0.17.0 | Pickup-based meso tracking, separate cards and clipboard writer. | [Notes](archive/patches/PATCH_0.17.0.md) |

<br>

<h3 align="center">Buy monkey a beer</h3>
<!-- Balance the artwork's transparent padding so its visible centers align. -->
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="9" alt=""><a href="https://www.paypal.me/zhuffman68"><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/donate.png" width="190" align="middle" alt="Donate with PayPal"></a>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="32" alt=""><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/lupin-beer.gif" width="96" alt="Lupin drinking a beer">
</p>
