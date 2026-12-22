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

[What changed in 1.0.12](docs/PATCH_1.0.12.md) · Faster shop lookups, a single Prices list and map comparisons for Training.

## Prices

See a color-coded price beside each player-shop listing. Hover an inventory item or equipped gear to check its value, or search by name in Lupin. **Clean** means unscrolled equipment. NPC shop lists are excluded.

- **On-screen items** and **Recent items** scroll together. Identical offers share one card in Lupin. Every listing keeps its own label in the game. Click a card for details or star an item to highlight it in future shops.
- **Where seen** shows the latest reported shops. Sort by **Newest** or **Cheapest**, filter by channel and click a listing for its last known position. You can open a map while the rest of the list loads. Shops can move or sell out. Listings stay cached for 15 minutes, so use **Refresh** before making a trip.
- **History** shows daily market references and today’s latest saved price. Choose **Reported sales** for daily sale prices and counts.
- **Top Movers** ranks daily and weekly changes of at least 5,000 mesos, with at least 15 reported sales on both dates.

Lupin checks MesoWatch at launch and every 30 minutes. Use **Refresh market** to check sooner. **Checked** shows when Lupin checked the list. **Published** shows when MesoWatch produced it. **Last sale** refers to the most recent sale reported for the item.

<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/prices.gif" width="640" alt="Lupin showing market prices beside items in two player shops">
</p>

## Training

Start a training session to see EXP gain, meso pickups, rates per minute and hour, and your estimated time to the next level. Compact overlays keep the numbers beside the game's status bar.

Save a session with a map label and notes. Open **History → Compare maps** to see typical EXP and meso rates for the same character and level, along with run counts and training time.

**Items** shows your total and latest pickup. Choose **View pickups** for the full list, **Show item overlay** for an in-game summary or **History → Drop journal** to look back by map. Your journal stays local.

Lupin reads the pickup log more often during bursts. Keep it visible. Messages that disappear before Lupin can confirm them can still be missed.

<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/tracking.gif" width="640" alt="Lupin tracking overlays updating while a character trains">
</p>

## Database

Browse Classic World **Items, Monsters, Skills, Maps, and Quests**. Search by questline or individual title, or explore illustrated categories and jobs.

Look up item stats, market prices and recent shop locations in the same item card. Browse monster drops and locations, skill ranks, and quest rewards. Follow quest prerequisites and branches in either direction. Zoom into maps, hover over portal pins to see their destinations, or use **Find portal** to locate an entrance. Downloaded information stays available offline.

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

The weekly usage count is on by default. After Lupin reads Classic World, it sends only the week and a random code that changes weekly. Turn it off in **Settings → General → Privacy**. [Usage count details](docs/USAGE_COUNT.md)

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
