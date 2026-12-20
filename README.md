<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/price_lens/resources/lupin.gif" width="73" align="middle" alt="Animated Lupin">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/price_lens/resources/wordmark.svg" width="122" align="middle" alt="Lupin">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="73" align="middle" alt="">
</p>

# Lupin

**Tools for MapleStory Classic World.**

Check market prices, track your training, and explore Classic World.

**Lupin reads your screen without hooking into MapleStory or sending game input.**

**[Download the latest release](https://github.com/zhuffman68/lupin/releases/latest)** · [Installation](#installation)

[What changed in 1.0.11](docs/PATCH_1.0.11.md) · This release removes Korean translation and its bundled models.

## Prices

Compare player-shop listings with color-coded market references beside each item. Hover inventory or equipped items to check their prices, or search by name directly in Lupin. Click a shop row in Lupin for its full item card. NPC shop lists are excluded from market overlays.

Star items to watch for them while browsing shops. Recently seen items stay in the Prices tab, with thumbnails and their last seen asking prices. Saved market prices remain available between refreshes.

Lupin downloads shared market prices daily. Use **Refresh market** for a newer comparison while shopping.

Open **Where seen** in Prices or Database to browse MesoWatch listings. Sort by **Newest** or **Cheapest** and filter by channel. Click a listing to see its last reported position on the room map when available. Click again to collapse it.

Older listings can show a last known position with its own age. Lupin flags conflicting locations and hides uncertain pins. Shops can move or sell out. Listings stay cached for 15 minutes. Use **Refresh** before making a trip.

Open **History** for daily market references and today's latest cached price. Choose **Reported sales** to see MesoWatch's sale prices and counts by day.

Open **Top Movers** in Prices for the biggest daily and weekly gains and declines from the shared archive. Each ranked move is at least 5,000 mesos and has 15 or more reported sales on both dates.

<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/prices.gif" width="640" alt="Lupin showing market prices beside items in two player shops">
</p>

## Training

Start a training session to see EXP gain, meso pickups, rates per minute and hour, and your estimated time to the next level. Compact overlays keep the numbers beside the game's status bar.

Pause and resume a session, save it with a map label and notes, or compare past runs. EXP can display as a percentage, raw EXP, or both. Meso and item totals count confirmed pickups from the visible log. History shows interruptions and pickups Lupin couldn’t confirm.

Open **Training → History → Drop journal** to see saved pickups by map. A possible monster is a lead, and the journal stays local.

The **Items** panel shows how many items you picked up and your latest pickup. Select **View pickups** for the full session list or open a saved run in **History**. Turn on **Show item overlay** to see the running total and latest pickup in-game.

<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/tracking.gif" width="640" alt="Lupin tracking overlays updating while a character trains">
</p>

## Database

Browse Classic World **Items, Monsters, Skills, Maps, and Quests**. Search by questline or individual title, or explore illustrated categories and jobs.

Look up item stats, market prices and recent shop locations in the same item card. Browse monster drops and locations, skill ranks, and quest rewards. Zoom into maps, hover over portal pins to see their destinations, or use **Find portal** to locate an entrance. Downloaded information stays available offline.

Lupin checks for [database updates](docs/DATABASE_UPDATES.md) at launch and every six hours. **Settings → Updates** shows the last check, data revision and source outages. [View the latest report](https://github.com/zhuffman68/lupin/blob/database-data/REVIEW.md).

For local reports, use **Settings → Updates → Drop reports → Import file** with a workbook you have permission to use. Hover over a drop to see its evidence.

## Installation

Choose your download on the **[latest release page](https://github.com/zhuffman68/lupin/releases/latest)**:

| System | Download |
| --- | --- |
| Windows 10/11 x64 | Run the `Windows-x64-Setup.exe` installer. |
| Arch / Manjaro x64 | Install the `.pkg.tar.zst` package. |
| Debian 12+ / Ubuntu 22.04+ x64 | Install the `.deb` package. |

Linux install commands are included in the release notes.

Allow about **3 GB of free space** during installation. Screen reading is included. Market and database updates need internet access.

Choose the game's display and click **Start reading**, approving screen sharing if asked. Keep the bottom status bar visible so Lupin can find the game. Search and Database also work without screen sharing.

Use **Super/Win + F9** to toggle prices and **Super/Win + F10** to start, pause or resume training. Change them under **Hotkeys…**. Lupin can stay in the system tray while you play.

The weekly usage count is on by default starting with 1.0.11. After Lupin reads Classic World, it sends only the week and a random code that changes weekly. Turn it off in **Settings → General → Privacy**. [Usage count details](docs/USAGE_COUNT.md)

[Windows help](README-WINDOWS.md) · [Database sources](docs/DATABASE_SOURCES.md) · [Technical documentation](docs/TECHNICAL.md) · [Credits](THIRD_PARTY.md)

<br>

<h3 align="center">Buy monkey a beer</h3>
<!-- Balance the artwork's transparent padding so its visible centers align. -->
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="9" alt=""><a href="https://www.paypal.me/zhuffman68"><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/donate.png" width="190" align="middle" alt="Donate with PayPal"></a>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="32" alt=""><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/lupin-beer.gif" width="96" alt="Lupin drinking a beer">
</p>
