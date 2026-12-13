# The Saint Orra Exchange

[Chromatic cartridge](release/1d7fb4c5/undertaking.gbc?raw=1) · [Cartridge, offline player and guides](release/1d7fb4c5/Undertaking-Chromatic-1d7fb4c5.zip?raw=1) · [Checksums](release/1d7fb4c5/SHA256SUMS) · [Film](release/1d7fb4c5/the-salt-line.mp4?raw=1) · [Controls](../../mine/campaign/README.md)

Your House has more Cinder than it can burn. You could sell the whole lot to keep the bank quiet. Leave five sacks behind and the Glassworks can take the night shift.

[Jump to one of six playable moments](visits/README.md) with a copy of a signed House, or start a new deed.

## Play a deed

Unpack the kit and open **Undertaking.html**. It contains the same cartridge as the download. Use the arrow keys, **Z** for A, **X** for B, **Shift** for Select and **Enter** for Start. A+B changes the scale in the mine, town or region. [The quick guide](START-HERE.txt) also ships inside the kit.

1. On a fresh deed press **B** to enable Mr Quill, **Select** to restore seed **51A7**, then **A** to sign. Try staying in the mine until the lift fails. Finance the drum in Saint Orra and return to fit it. Restarting from mine pause remembers your choice of tutor.
2. Press **B** in the repaired mine and visit Saint Orra again. Use the Exchange's street directory at **F7**. Lease the Glassworks at **C4**, secure **C5** and **B4**, then light the lamps at **B4** with a Cinder. Both sides touch the Council at **B5**. Check for the gold star and the $4 canvassing discount.
3. Open the regional map from the House desk. Choose Saint Orra at **G09**, plot a line and find White Stair at **K14**. Check the $47 quote before signing. Ride the express, survey the station and pay $20 to charter the Salt supply. A crossing alone does not move goods between two routes. Use a shared station.
4. At the Exchange use **Left** on Buy one or Sell one for the largest legal quote. **Right** starts at one. Left and Right change a quote by one, Up and Down by ten. A signs and B cancels. Check the receipt. Additional A presses at a receipt or shortage stay on the same page.
5. If rents stop, repair a raided workshop first. Canvass for a ward with zero support and check whether a rival opposed you on the same shift. The district plan shows which sides of each office are still earning a privilege.

| Street control | Railway works | Counter | Working mine |
| --- | --- | --- | --- |
| ![Council lamps](release/1d7fb4c5/checks/streets/privilege/earned-street.png) | ![Branch on the atlas](release/1d7fb4c5/checks/rail/first/branch-detail.png) | ![Bulk quote](release/1d7fb4c5/checks/counter/surplus/quote-0.png) | ![Freight at 3×](release/1d7fb4c5/checks/sprites/busy-3x.png) |

## Playtest results

| Test | What happened |
| --- | --- |
| [Clean build](release/1d7fb4c5/checks/rebuild.json) | Both cartridges, debug symbols, offline HTML and playtest album matched. The clean run passed [35 cartridge suites](release/1d7fb4c5/checks/qualification.json) and [19 Field Codex checks](release/1d7fb4c5/checks/codex/qualification.json). |
| [Controller trial](release/1d7fb4c5/checks/consumer/browser.json) | A shift 64 railway business carried over from the [previous build](../undertaking-reach/README.md). Selling 50 units took 29 inputs, down from 61. Seven browser boots reproduced 54 cartridge screens and the 8,192-byte save. |
| [Trade model](release/1d7fb4c5/checks/model/host.txt) | 5,544 bulk trades matched individual orders. 40,000 capacity checks and 41,139 rejected orders tested the limits. Rejections left the books unchanged. |
| [Town](release/1d7fb4c5/checks/recovery/recovery.json) and [tutorial](release/1d7fb4c5/checks/restart/restart.json) | Two district routes and five restart or resume cases also ran through the [local Sites worker](release/1d7fb4c5/checks/site/local-worker.json). All 75 screens matched. The shared player needs no network access after loading. |
| [Hardware limits](release/1d7fb4c5/checks/budget.json) | The 1 MiB CGB-only MBC5 cartridge fits the 4 MiB limit. The linker used 595,416 bytes, leaving 20 fixed ROM bytes and 39 fixed WRAM bytes. |
| [Second emulator](release/1d7fb4c5/checks/network/summary.json) | Across 123,130 frames no blocked video writes, clipped samples or blank play frames were observed. Of 121 screens, 115 matched PyBoy. Six captured another phase of a train light. [Counter comparisons](release/1d7fb4c5/checks/counter-cores/summary.json) had 63 matches and four harbour animation differences. |
| [Offline endings](release/1d7fb4c5/checks/offline.json) | Four routes matched 134 of 136 captures on the same frame. One matched an adjacent frame and one differed in mine animation. The [album](release/1d7fb4c5/checks/album-qa.json) has 723 captures and hides ending plates by default. |

## Reproduce the checks

Run these in the repository root with the [campaign toolchain](../../mine/campaign/README.md#build-and-check). The first check works with Python 3 alone.

```sh
python3 -B acceptance/undertaking-exchange/verify.py --sources
make -C mine test
make -C mine -j3 codex-qualify CAMPAIGN_JOBS=3 BROWSER_PYTHON=python3
python3 -B acceptance/undertaking-codex/package.py --out /tmp/undertaking-player
```

Use [compare.py](compare.py) with an independent checkout and [archive.py](archive.py) with the extra emulator and browser reports. The [Sites build](../../site/README.md#house-campaign-and-field-codex) verifies the pin and the embedded player. Publication is separate.

## On the Chromatic

Back up the old ROM and save before writing. The primary cartridge uses 8 KiB of battery RAM with two 4 KiB slots. It imports version 4 journals and writes version 5. Keep the original for older builds. The [volatile cartridge](release/1d7fb4c5/undertaking-volatile.gbc?raw=1) forgets its bookmark at power-off.

Physical timing and retention still need a device check. Test A+B while moving, inspect zoomed workers, pan with a proposed line, save twice and power-cycle. Check that the train, warehouse, support and cash survive. See the [hardware notes](../../references/undertaking/codex-cartridge.md).
