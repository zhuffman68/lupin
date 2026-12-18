# Lupin 1.0.11

**Find shops on a room map, compare daily and weekly price moves, and track the items you pick up while training.**

### Before updating

- Korean translation and its bundled models have been removed. Lupin now has three tabs and a smaller installer.
- Weekly usage counting is on by default. After a verified live Classic World read, Lupin sends the week and a rotating code. You can turn it off before starting screen reading in **Settings → General → Privacy**. [What gets sent](https://github.com/zhuffman68/lupin/blob/v1.0.11/docs/USAGE_COUNT.md)

### Prices

- **Where seen** shows the full returned list. Sort by Newest or Cheapest, filter by channel, and select a listing to see its last reported position. Older sightings carry an age. Conflicting locations stay unpinned.
- **Top Movers** compares daily and weekly changes from a shared archive. **History** shows daily market references and reported sales. Use **Refresh market** to check for a newer reference.
- Compact cards put the watch star beside the name and the price at the right. Refresh indicators show progress and results without moving the list.
- Inventory pricing handles more crafted names, wide descriptions and equipment comparisons. Wayland display alignment is more reliable with matching monitors.

### Training and Database

- Follow item counts and the latest pickup on an optional overlay. **Training → History → Drop journal** groups saved pickups by map. Suggested sources stay local.
- Faster pickup checks and better handling of fading rows reduce missed and duplicate receipts. The tracker can still miss messages that disappear before confirmation.
- Drop pack 7 includes 201 monster–item links and 99 dated historical samples. **Settings → Updates → Drop reports** lets you review an optional GMS Hub workbook before applying it locally. Daily workbook checks are optional.
- The window uses the available desktop height by default. Use **Settings → General → Reset window size** to apply the new default to an existing installation.

### Install or update

In Lupin, open **Settings → Updates → Check now** and select **Download & install**. After the update, click **Start reading** to reconnect your display. Your saved settings and history are kept.

For a manual install, download the package for your system below.

- **Windows 10/11 x64** — Run `Lupin-1.0.11-Windows-x64-Setup.exe`.
- **Arch or Manjaro x86-64** — `sudo pacman -U ./lupin-1.0.11-1-x86_64.pkg.tar.zst`
- **Debian 12+ or Ubuntu 22.04+ amd64** — `sudo apt install ./lupin_1.0.11-1_amd64.deb`

[Checksums](https://github.com/zhuffman68/lupin/releases/download/v1.0.11/SHA256SUMS.txt) · [Verification](https://github.com/zhuffman68/lupin/releases/download/v1.0.11/VERIFICATION-1.0.11.md) · [Full changelog](https://github.com/zhuffman68/lupin/blob/v1.0.11/docs/CHANGELOG.md)

<br>

<h3 align="center">Buy monkey a beer</h3>
<!-- Balance the artwork's transparent padding so its visible centers align. -->
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="9" alt=""><a href="https://www.paypal.me/zhuffman68"><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/donate.png" width="190" align="middle" alt="Donate with PayPal"></a>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/header-spacer.svg" width="32" alt=""><img src="https://raw.githubusercontent.com/zhuffman68/lupin/main/docs/media/lupin-beer.gif" width="96" alt="Lupin drinking a beer">
</p>
