# Saint Orra and the Reach

[Player kit](release/69e50c3b/Undertaking-Chromatic-69e50c3b.zip?raw=1) · [Battery cartridge](release/69e50c3b/undertaking.gbc?raw=1) · [Watch The Salt Line](release/69e50c3b/the-salt-line.mp4?raw=1) · [Full controls](../../mine/campaign/README.md) · [Checksums](release/69e50c3b/SHA256SUMS)

**13 December 2026.** The Reach is the emulator playtest of ONO-108 through ONO-117, built from [1622fe9](https://github.com/agentic-workshop/undertaking/commit/1622fe94c94f42fe8873b8a2d9c5254b4cdd0638). The kit contains both cartridges, symbols, an offline game and two searchable albums. Open `Undertaking.html` to play on a computer. Entering the Codex or reading a lesson costs no time.

## A deed to try

On a fresh deed press **B** to switch on the tutorial, **Select** for 51A7 and **A** to sign. Let the drum break, get an advance and return to fit it. B now takes you from the pit to the House. In town, find the Exchange at F7. Its directory takes you to any office.

| One frontage | Two sides and a service | Service withdrawn |
| --- | --- | --- |
| ![Claimed block](release/69e50c3b/checks/streets/lease/block-1-street.png) | ![Council star appears](release/69e50c3b/checks/streets/privilege/earned-street.png) | ![Council privilege lost](release/69e50c3b/checks/streets/privilege/withdrawn-street.png) |

Lease Glassworks at C4. Buy the quay at C5 and the gas lamps site at B4. Fund the lamps with $6 and a Cinder. Both lots touch Council at B5, so its gold star cuts the canvassing price by $4. Choose which offices matter to you. Each of the four wards gets one service, and five offices can reward a good position. A raid or lost support can break the arrangement.

| Plot a railway | Ride to White Stair | A busier region |
| --- | --- | --- |
| ![The quoted railway](release/69e50c3b/checks/capital/opening/white-stair-line.png) | ![The Salt charter](release/69e50c3b/checks/capital/opening/white-stair-charter.png) | ![Connecting lines](release/69e50c3b/checks/rail/first/branch-detail.png) |

On the regional map, plot a line from Saint Orra at G09 to White Stair at K14. It costs $47 and shortens that trip from four shifts to one. Sign the $20 charter at the far end. In [one complete run](release/69e50c3b/checks/capital/capital.json) a first sample and eleven Salt deliveries supplied four ingredients in seven batches. The railway earned $36 and Council saved $24. We saved and restarted at shift 22 and finished at shift 45 with $266 and no debt. The [film](campaign/README.md) stops outside the mountain. The raw evidence below includes spoilers.

The board has 221 hexes, twenty stations and 190 possible station pairs. The twelve new businesses offer surveys, charters and orders. The nine main holdings still comprise three working pits, a depot, a relay and four workshops. New House streets are investments linked to those workshops. The region and town both use **A+B** to fold or reopen the map at the current address.

## Results

| Check | Evidence and limits |
| --- | --- |
| [Rebuild](release/69e50c3b/checks/rebuild.json) | A fresh checkout reproduced both ROMs, symbols, the player, eight generated manifests and all 32 controller reports. The initial page test mistook Back for a further page. We corrected the sentinel, reran that suite independently, then ran the entire clean gate. |
| [Model](release/69e50c3b/checks/model/host.txt) | All 65,536 deeds, three urban stages, 12,451,840 line quotes and 135,520 atlas views. The 143 urban addresses include offices and waterways. [524,288 opening cases](release/69e50c3b/checks/model/opening.json) broke at tick 32 and zero reopened without financing. |
| [Cartridge](release/69e50c3b/checks/qualification.json) | 32 suites include four outcomes, the tutorial on both opening routes, all forty lessons, city gains and losses, [all 190 lines built and removed](release/69e50c3b/checks/saturation/saturation.json), and the 1× and 3× mine. [The standalone mine](release/69e50c3b/checks/model/stock.txt) also passed its independent tests. |
| [Hardware budget](release/69e50c3b/checks/budget.json) | 1,048,576-byte CGB-only MBC5 image within the 4 MiB limit. 589,693 bytes linked. Fixed ROM has 20 bytes free and fixed WRAM has 39. The banked code and data still have room. The packed Realm occupies 1,008 bytes. |
| [Second core](release/69e50c3b/checks/network/summary.json) | [Six SameBoy routes](cores/README.md) ran 123,119 frames, including 190 lines and twelve simultaneous contracts. At least 672 bytes of stack margin in these routes. No blocked writes, visible-line DMA starts, clipped samples or blank play frames. Of 121 paired captures, 115 matched PyBoy exactly. Six showed another step of the locomotive lamp. |
| [Working mine](release/69e50c3b/checks/hardware/secondcore/report.json) | 75 orders, nine paired screens. All nine HUDs matched. Two field images differed by 55 pixels in total on the moving rook. Eight [cold starts](release/69e50c3b/checks/hardware/boot.json) and [journal trials](release/69e50c3b/checks/hardware/sameboy.json) were emulator tests. |
| [Field Codex](release/69e50c3b/checks/codex/qualification.json) | 19 checks. [The reader](release/69e50c3b/checks/codex/book/coverage.json) visits 288 public pages and 941 links, plus six private variants. There are 14 subjects, 106 articles and 383 index labels. [28 reader screens](release/69e50c3b/checks/cores/reader.json) matched across two cores. |
| [Offline game](release/69e50c3b/checks/offline.json) | Four ending routes matched 134 of 136 frames directly. One aligned on the adjacent frame and one differed in mine animation. Fourteen additional boots matched 335 Reach screens and fourteen signed records. The [album](release/69e50c3b/checks/album-qa.json) offers 691 captures and hides ending plates by default. |
| [Local Sites worker](release/69e50c3b/checks/site/local-worker.json) | The same offline HTML served locally. Thirteen reader and 104 Reach captures matched. The browser and cartridge produced the same 8,192-byte save after transfer. No Site was published or audience changed. |

[Paired railway careers](balance/README.md) compare six investment plans across 1,024 seeds, both early and late. All 12,288 model careers reached the sealing ending using one financing strategy. They bypass the menus. Timber often pays off early. A second mineral siding can beat a loop later if you sell its stock.

**Controller cautions for 69e50c3b.** Stop pressing A when stock reaches zero and press B to return. Extra presses can follow a shortage link and buy another good or spend a shift. [The sale trial](release/69e50c3b/checks/economy/sales.json) demonstrates both paths. Canvassing takes a shift, so a rival can immediately undo the gain. Starting again through mine pause clears the tutorial switch. Use the title to start another guided deed.

## Reproduce the checks

To verify the distributed files with Python 3, run the first command at the repository root. Add `--sources` to compare the checked-out sources, or `--kit PATH` to check a downloaded ZIP. For an older edition, use the checkout that produced it.

```sh
python3 -B acceptance/undertaking-reach/verify.py
make -C mine test
make -C mine -j3 codex-qualify CAMPAIGN_JOBS=3 BROWSER_PYTHON=python3
python3 -B acceptance/undertaking-codex/package.py --out /tmp/undertaking-player
```

Follow the [toolchain guide](../../mine/campaign/README.md#build-and-check). The clean run used GBDK 4.5.0, clang 21, Node, PyBoy 2.9.0, Pillow, NumPy, Chromium and Playwright. [compare.py](compare.py) compares two complete builds. [archive.py](archive.py) also needs the separately collected SameBoy, model, browser and film evidence. The [file manifest](release/69e50c3b/files.json) includes each of those records. To prepare a local Sites bundle use [the player guide](../../site/README.md#house-campaign-and-field-codex).

## Handheld checks still open

Preserve the existing cartridge and save first. Confirm the mapper and save capacity against the [hardware notes](../../references/undertaking/codex-cartridge.md). The primary uses an 8 KiB battery journal with alternating 4 KiB slots. The [temporary alternative](release/69e50c3b/undertaking-volatile.gbc?raw=1) loses its bookmark on power-off. Keep a backed-up version 4 save for older cartridges. The new writer emits version 5 in the opposite slot.

On a physical Chromatic, check cold start and audio, alternating A+B and held directions, map edges with a line proposed, the first night scene, legibility of Council stars and zoomed miners, a new charter and two successive journal saves. Power off between loads, check cash and service orders, then transfer the 8 KiB file back to the offline player. Physical timing, controls and power-off retention are still unverified.
