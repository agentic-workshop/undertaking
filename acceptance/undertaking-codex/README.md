# The illustrated Field Codex

[Download the 1 MiB cartridge](release/49da9ceb/undertaking.gbc?raw=1) · [Checksums](release/49da9ceb/SHA256SUMS) · [Temporary bookmark version](release/49da9ceb/undertaking-volatile.gbc?raw=1) · [Controls and play guide](../../mine/campaign/README.md)

**Chromatic playtest 49da9ceb** includes the [first drum campaign](../undertaking-campaign/editions/d000a433/README.md) and ONO-083 through ONO-096. Source commit `5cbb9a83f85abc8cd816f159ba1d3533cb4f0048` builds the cartridge and its offline player. The [gate](../../gates/UNDERTAKING-CODEX.md) records the emulator verdict. The [physical test](handheld/README.md) is open.

Back up the existing game and save before writing a cartridge. The primary file uses MBC5 and 8 KiB of retained RAM. A signed journal can be checked immediately. **Power-off retention on the supplied device remains unverified.** The alternative uses only a temporary bookmark. Both builds play the same campaign. Keep an independent copy of a good save until you have tested restoration.

## First shift

[Watch both openings side by side](release/49da9ceb/first-shift.mp4?raw=1) · [Pit controls and stills](release/49da9ceb/checks/compare/stay/) · [Town controls and stills](release/49da9ceb/checks/compare/ride/)

The silent film pairs two cold runs at the original LCD rate. The pit owner buys Haulage and changes to 3×. The second owner waits at the first choice before riding out, so both drums break on frame 1,148 of the clip. The labels and clocks outside the game are annotations. [Replay both runs](replay/compare.py) with PyBoy 2.9.0 to compare every original LCD frame before video encoding.

Choose **Enter**. Sign a new deed with Select and A for seed **51A7**. Inez offers two ways to start. Stay with the pit once, then try the same deed and ride to town. Here is what the reports looked like in the second playthrough.

| The station | Just before the failure | The messenger | Growth terms |
| --- | --- | --- | --- |
| ![Saint Orra](release/49da9ceb/checks/mishap/ride/arrival.png) | ![The last report](release/49da9ceb/checks/mishap/ride/before-break.png) | ![Inez brings the news](release/49da9ceb/checks/mishap/ride/incident.png) | ![Bank growth offer](release/49da9ceb/checks/mishap/ride/offer.png) |

The drum bursts after **32 work ticks**, around eight seconds on the first open mine or town map. Reading freezes the clock. In the pit you see the accident. In town the news takes another 9 to 16 ticks. Heading back can let you beat the rider.

The quote locks when the drum breaks. The supplier charges $42 plus half the cash above $22, rounded down, up to $52. The fitter charges $12. Even a full $42 till needs $22 more. Standing idle after the break costs nothing. A signed advance pays the supplier directly and reserves the fitting. In town you can tell the Bank the truth, ask for expansion money and risk an audit, borrow from the Club or pledge the next three shipments to the Well. Return to the lift and confirm the fitting. A deed already past this event keeps its progress.

## Read in place

Choose **Read Codex** on the title or press Start in the House for the Journal. In the mine choose **Start → Info / Codex**. Press Up or Down to choose a row, Left or Right to turn a page, A to follow, B to retrace. Select takes you to Contents and Start exits. A+B changes mine scale outside the book. No reading action signs an order or refreshes a distant report.

| A working load | The two poses | A raw material | Calling in a favour |
| --- | --- | --- | --- |
| ![Ore route](release/49da9ceb/checks/codex/book/public/ore_route-1.png) | ![Cart](release/49da9ceb/checks/codex/book/public/cart-1.png) | ![Salt](release/49da9ceb/checks/codex/book/public/salt-1.png) | ![Leverage](release/49da9ceb/checks/codex/book/public/leverage-1.png) |

* Try **Freight → Ore route → Stalled loads**, then retrace to the same row. Search by symptom under **A to Z**. A full history retains your first selection and the fifteen most recent stops.
* Open the Journal's **Terms and goods** for a short definition or follow **Recipe map** to a product. Try Salt and Cinder for Glass. At the ward you can make one batch as a guest for a $4 bench fee. Lease the works to install fittings and appoint a steward for standing orders.
* The title edition is public. Six pages gain an extra passage after the House learns the truth. The [public frames](release/49da9ceb/checks/codex/book/public/) are safe to browse. Other test artefacts can contain endings.

## What was checked

Codex reviewed this edition on 12 December 2026. The records here distinguish [editorial proofs](pages/README.md) from actual emulator scanouts. The links below point to the reviewed cartridge.

| Test | Observed result |
| --- | --- |
| [Opening costs](release/49da9ceb/checks/model/opening.json) and [controller routes](release/49da9ceb/checks/mishap/mishap.json) | 524,288 starts across all 65,536 seeds. No unsigned reopening. Deed 51A7 broke at tick 32 on all four routes. The rider arrived at tick 42 on the first town visit. |
| [Campaign](release/49da9ceb/checks/qualification.json) and [economy](release/49da9ceb/checks/model/host.txt) | 24 suites, four endings, all 256 fitting combinations across 2,048 hand and standing batches, 146,470 ledger layouts and two alternating version 4 save records. |
| [Reader](release/49da9ceb/checks/codex/qualification.json) and [pad traces](release/49da9ceb/checks/codex/book/coverage.json) | 19 checks. 13 subjects, 94 articles, 329 index entries. All 251 public screens and 814 choices visited. 314 native captures reproduced across six cold replays. |
| [Screen changes](release/49da9ceb/checks/codex/book/boundaries/result.json) and [rapid Back](release/49da9ceb/checks/codex/rapid/rapid.json) | The public route took 10–33 LCD frames to show a complete changed page. A deliberate seal covers transfers. The tests inspect 46 changes, 13 button contacts during changes and both mine scales. |
| [Mine pause](release/49da9ceb/checks/codex/pause/mine.json) and [House Journal](release/49da9ceb/checks/codex/house/house.json) | Eight mine returns and fourteen House cases include an unconfirmed order, loaded freight, distant statements, a train quote and the crisis clock. |
| [Video and memory](release/49da9ceb/checks/budget.json) and [artwork](release/49da9ceb/checks/codex/probe/probe.json) | 687,244 linked bytes. The first ROM bank has 61 bytes free and fixed WRAM has 39. The reader reaches 31 objects and 10 per line. Further work must recheck those limits. |
| [Two CGB cores](release/49da9ceb/checks/cores/reader.json) and [deep mine](release/49da9ceb/checks/hardware/secondcore/report.json) | PyBoy and SameBoy agreed on 25 reader and return frames. All five longer-run simulation checkpoints and synchronized pictures agreed. An initial view and a transition differed by 16 and 39 moving field pixels. Gauges matched. |
| [Offline player](release/49da9ceb/checks/offline.json) and [Codex controls](release/49da9ceb/checks/codex/browser/browser.json) | Chromium completed four endings. Of 136 comparisons, 134 matched at the exact frame, one on an adjacent frame and one at a different mine animation phase. All 44 reader title comparisons matched. |
| [Prior browser](release/49da9ceb/checks/transfer/d000a433/browser/exchange.json), [first cartridge](release/49da9ceb/checks/transfer/0e8d9167/forward/cross-save.json) and [previous cartridge](release/49da9ceb/checks/transfer/d000a433/back/cross-save.json) | Both earlier playtests exchanged version 4 saves with this one in both directions. The direct browser test compared 14 LCDs and complete 8 KiB files. |
| [Startup](release/49da9ceb/checks/hardware/boot.json), [external RAM](release/49da9ceb/checks/hardware/sameboy.json) and [faults](release/49da9ceb/checks/hardware/recovery/recovery.json) | Cold starts, missing RAM, rejected writes, restored shifts and temporary bookmarks exercised under emulation. |

## Reproduce or check a download

Use [the campaign prerequisites](../../mine/campaign/README.md#build-and-check). The verification script uses only standard Python. Run from the repository root.

```sh
python3 -B acceptance/undertaking-codex/verify.py --sources
make -C mine -j4 codex-qualify CAMPAIGN_JOBS=3
python3 -B acceptance/undertaking-codex/package.py --out /tmp/undertaking-player
python3 -B acceptance/undertaking-codex/verify.py --kit /tmp/undertaking-player/Undertaking-Chromatic-49da9ceb.zip
```

The [kit record](release/49da9ceb/checks/kit.json) pins the distributed ZIP and its eight members. Different versions of the compiler, image libraries or compression tools may change hashes. The [rebuild report](release/49da9ceb/checks/rebuild.json) lists identical products from two separate builds. The player's HTML embeds the ROM byte for byte. It uses the same version 4 saves. Export a copy after saving in the game. Browser storage can be lost when moving a local file or closing a private session.

The kit also includes a searchable **Field-Codex.html** and **Playtest-Album.html** with 481 captured views. Open either directly. The ending plates stay hidden until requested. See the [browser checks](browser/README.md), [two-core instructions](secondcore/README.md), [cartridge notes](../../references/undertaking/codex-cartridge.md) and [older builds](../undertaking-campaign/README.md) for the separate comparisons.
