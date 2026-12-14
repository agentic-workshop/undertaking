# Balance trials qualification

**Local candidate 4367a4aa.** The [compiled receipt](verified.json) covers the signed v5 control and the opt-in v6 game. The [host checks](host.json) exercise the rules with separate orders, bounded fixtures and the native page builder. The [portable kit](../release/Undertaking-Trials-4367a4aa.zip) was unpacked into an empty directory. The Accounts link opened the paired player there. All three extracted HTML files reproduced the [recorded browser results](portable.json).

## Cartridge

| Check | Observed |
| --- | --- |
| Image | 1,048,576 bytes, CGB only, MBC5, 8 KiB SRAM, both header checksums valid |
| Linked usage | 628,230 bytes. The signed control used 619,012. |
| Fixed space | 16,375 of 16,384 ROM bytes used. 37 fixed WRAM bytes free. |
| Structure limits | Realm 1,013 bytes, Album 1,600. Two 4 KiB save slots, at most 3,998 of 4,080 payload bytes each. |
| Bank references | 105 objects and 798 cross-bank call sites checked |
| No-RAM variant | Header differences only. Warden repeated. The 6,176-byte temporary bookmark passed its last-byte check. |
| Text | 256,868 layouts, 2,487,145 nonempty lines, maximum right edge 158/160. The Codex has 131 records, 294 leaves and six alternates. Its compiler rejected 41 invalid fixtures. |
| Field | Depth 56, 24 machines and 470 ore sold by tick 1,055. A second cold run matched 31 LCDs across 37,133 frames with 2,256 presses. |
| Timing | 86 A+B cases. The trial and control both settled within 29 frames. The trial had a longest shutter of 17 frames and no blank frames. The camera matched simulation state at 124 paired ticks. |
| Actors | Both trial configurations passed 41 paired bodies across nine scenes. The arrival had eight machines and one fungus. The stack reached ten hardware objects on one line. |

[Arrival at 1×](arrival-1x.png) · [Arrival at 3×](arrival-3x.png) · [Three actors together](stack.png) · [Why the cart required a clear sight line](../journeys/lens/README.md)

The reported stack margin covers only the sampled frames. The full-size temporary bookmark is at capacity. The fixed ROM bank has nine bytes free. A change of compiler or interrupt path merits another check. Physical LCD behaviour, cartridge power loss and input on Player 01 remain untested.

## Replay results

| Trial route | Deed | Closing shift | House | Inputs | Frames | Minimum sampled stack margin |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Warden | 51A7 | 30 | $26 | 536 | 9,185 | 711 bytes |
| Usurper | CAFE | 31 | $181 | 525 | 8,882 | 711 bytes |
| Ascendant | 62C9 | 37 | $29 | 491 | 8,368 | 697 bytes |
| Empty Chair | 19E2 | 36 | $17 | 594 | 9,757 | 711 bytes |

These are ordinary qualification routes with purchases, production and research. They use different strategies from the Estate study. Each route begins at the title and plays through the score page. All 40 contextual tutorial lessons were seen. The trial ran 14 campaign suites plus the zero-mask actor replay and a decode of the linked Field Codex. The default edition ran the original 38 campaign suites and 19 Codex checks, including the offline transfer and album.

The [trial player](../player/README.md) passed its 22-screen save and transfer test. The four ending runs in Binjgb matched PyBoy on the same frame for 131 of 136 captures. Four matched on the next frame. One fitting scene differed by 17 moving pixels. All ending and score screens matched at their original frames. Both sides of the [eight decisions](../release/visits/README.md) matched on all 85 frames. The regular and trial browser histories remained intact.

## Reproduction

The tested macOS arm64 environment used GBDK 4.5.0, Node 22.24.0, Python 3.13.3, PyBoy 2.9.0, NumPy 2.5.5, Pillow 13.0.0, Playwright 1.66.0 and Chromium 151.0.7922.34. Use the repository root, place Node and an executable called `chromium` on PATH, and choose a Python with those packages. The [clean rebuild](../control/README.md) uses one compiler at a time because a parallel compiler was terminated with signal 9 during a comparison. The serial comparison completed.

```sh
python=$(command -v python3)
t=acceptance/undertaking-trials
make -C mine -j2 codex-qualify CAMPAIGN_JOBS=3 REPLAY_PYTHON="$python" BROWSER_PYTHON="$python"
make -C mine -j2 campaign-trial-check CAMPAIGN_JOBS=3 REPLAY_PYTHON="$python"
"$python" -B "$t/control/rebuild.py"
"$python" -B "$t/qa/host.py"
"$python" -B "$t/qa/receipt.py"
"$python" -B "$t/release/kit.py"
```

The receipt checks the local outputs, original qualification reports and recorded browser evidence. Reproduce the [campaign player](../player/README.md), [trial book](../release/accounts/README.md), [eight pairs](../release/visits/README.md), [controller journeys](../journeys/README.md), [production plans](../workload/README.md), [five-rule comparison](../council/README.md) and [all-deed sweep](../council/census/README.md) using their own drivers. Use new output locations for temporary evidence. Builds made with a different compiler distribution may have different binary hashes.
