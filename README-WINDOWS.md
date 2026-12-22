# Lupin for Windows

**Tools for MapleStory Classic World.** Market prices, training stats, and a searchable game database.

1. Download the Windows installer from the [latest GitHub release](https://github.com/zhuffman68/lupin/releases/latest).
2. Run the **Windows-x64-Setup.exe** installer, then open Lupin from Start. Administrator access is not required.
3. Choose the game's display and click **Start reading**. A real display is preselected. Keep the game's bottom status bar visible.

Requires Windows 10/11 x64, about **3 GB free space** during installation, and internet for market updates and uncached item images. Python, Qt and screen OCR are included. Setup prepares the shared WebView2 runtime when needed, which may require an internet connection on first install. Lupin checks MesoWatch at launch and every 30 minutes. Use **Refresh market** in Prices to check sooner.

**Win + F9** toggles prices. **Win + F10** starts tracking, then pauses or resumes it. Use **Hotkeys…** to change assignments.

## Using Lupin

- **Prices** compares listings, searches items and shows last reported shop positions in **Where seen**. Star an item to watch for it. **Top Movers** and **History** use the shared daily archive.
- **Training** tracks EXP, mesos and item pickups. Keep the status bar and lower-right pickup messages visible. EXP pace needs 30 seconds of clear readings. Meso pace needs ten seconds. Brief pickups can be missed. Turn on **Show item overlay** to see the latest pickup.
- **Database** includes item sources, monster drops, maps, quests and skills. For extra community reports, review the optional workbook under **Settings → Updates → Drop reports**.

## Updating to 1.0.12

Use **Settings → Updates → Check now** to download and install the update. After restarting, choose **Start reading** to reconnect your display. [See the changes in 1.0.12](docs/PATCH_1.0.12.md). The weekly usage count is on by default and sends only a week and a rotating code after a verified live read. Turn it off under **Settings → General → Privacy**. [Usage details](docs/USAGE_COUNT.md)

The panel resizes and remembers its size; maximizing is disabled. Minimize sends it to the tray by default. Click its icon to restore, or right-click for controls. Close or Quit ends reading and sharing.

If you have an older portable copy, close it and install the current Windows installer manually. Portable releases are retired. Updates preserve settings, prices and history. Uninstall through **Settings → Apps**. The installation folder includes **selftest-windows.bat** for an offline check.

Windows uses its native certificate trust for market connections. A temporary connection failure gets one automatic catalog retry; persistent failures show their cause. Certificate checking remains enabled.

Earlier builds were tested with a running shop in a Windows VM. Live capture and mixed-DPI alignment have not been verified on physical Windows hardware for this release.

[Everyday use and troubleshooting](README.md) · [Technical details](docs/TECHNICAL.md) · [Credits](THIRD_PARTY.md)
