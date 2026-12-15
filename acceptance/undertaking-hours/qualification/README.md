# ONO-205 · Cartridge qualification

**House of Hours `86c5c497` passed the branch playtest checks in emulation.** Physical cartridge retention, display response, button feel and speaker balance remain open. [Checksums](../release/SHA256SUMS) · [Replay controls](controls/README.md) · [Release procedure](../release/README.md)

## Where the limits are

| Check on the distributed ROM | Result |
| --- | --- |
| [Link](final/link.json) | 128 MBC5 banks in 2 MiB, 160 objects and 1,651 cross-bank call sites verified. Both CGB headers and checksums passed. |
| [Memory](final/memory.json) | 560 fixed ROM bytes and **28 fixed WRAM bytes** free. Lowest sampled SP in the battery and volatile campaign routes was `0xDE9D`, leaving 541 bytes above the campaign stack floor. |
| [Journal](../journal/README.md) and [migration](final/browser/migration.json) | A full three-mine record uses 4,061 of 4,080 payload bytes per slot. The two-bank volatile bookmark uses 6,143 of 6,176. The importer took v4, v5 and v6 copies. A malformed v7 quarter with a valid checksum fell back to the prior record. |
| [Pacing](pacing/README.md) | 35/35 cases. The worst 3× simulation tick during motion was 24 LCD frames with staged threats, 22 in a natural wave. The latest reticle appeared in five. The timings measure the delay between game events. |
| [Density](final/density/results.json) | Up to 24 installed machines. Both views retained every paid position on the full route. In the same crowded gallery, 1× used 16 sprites and seven on one line, 3× used 25 and eight. The separate mixed stress case reached 33 and **ten**, the scanline limit. |
| [Sky](sky/README.md) | Four districts and four phases. Zero flagged scanlines across 388,876 eligible at 1× and 4,224 at 3×. The early discrepancy on line 55 was accounted for by the 11 opaque pixels of live sprites sampled before VBlank. |
| [A+B](chord/README.md) and [short taps](pulse/README.md) | 18 lens switches, two Command transitions with Right held, four map toggles. Paused panel changes settled in 14–25 frames in this set. The release matched the earlier 29 capture digests. Both emulators caught rapid directions at all 38 offsets. The dense mine passed all 24 offsets. |
| [Audio levels](final/audio.json) | Live House and Casebook passages used all four channels. Mute silenced the guide and both lenses. Pausing produced 90 silent trailing frames in each view. [Listen to the score](../music/house-of-hours.mp3). |
| [Illustrated reader](final/reader.json) and [sheet return](../help_checks/README.md) | 323 public leaves, six revealed leaves, 4,745 exact information returns. No simulation changes or save calls while reading the help entries. |

The numeric margins above describe the measured workloads. Another fixed allocation, a deeper call chain or one more overlapping moving body needs a fresh audit. A native stack sample cannot establish all possible call depths.

## How the machine count was recovered

The [trial reproduction](../crowding/README.md) left ten of sixteen paid turret bodies invisible at 1×. The installation still existed. The bodies competed with workers, vehicles and the reticle for sprite positions. The new renderer puts persistent machine parts in the background map. Mobile actors and cues can use the sprite table. The [paid yard](final/pacing/all-machine-cells-1x.png) and [detail passes](final/pacing/results.json) check 24 distinct locations at both scales. Panning brings each location into the smaller 3× viewport. A sale removes exactly one machine.

| Crowded 1× view | Crowded 3× view | Giant step | After sale |
| --- | --- | --- | --- |
| ![24 installed](final/density/crowd-1x.png) | ![Working gallery](final/density/crowd-3x.png) | ![Moving giant](final/density/giant-step-3x.png) | ![23 installed](final/density/after-sale-3x.png) |

The [host tests](host/README.md) exercise the C model, row builder, assets and transitions. All [51 host suites](final/host.txt) and [28 native suites](final/native.json) passed. Some use controlled funds, threat records, damaged saves or forced extremes. The [100 played stages](../journeys/README.md) use only the controller and verified parent journals. They include an untouched fourth wave and the [paid water cut](../journeys/depths/west-cut.png). [Full browser replay](player/README.md) uses the same cartridge inside the offline HTML.

## The information mark

| House profile | Sections | Opens and returns | Presses |
| --- | ---: | ---: | ---: |
| [Played](final/help/live.json.gz) | 42 | 239 | 1,041 |
| [Vacant and low](final/help/low.json.gz) | 711 | 1,673 | 6,745 |
| [Full and high](final/help/high.json.gz) | 921 | 2,833 | 10,932 |
| Total | 1,674 | 4,745 | 18,718 |

The checks compare the calling sheet, tab, scroll position, selected row, bookmark trail, cartridge LCD and expected topic. For setup and subject checks see the [help replay](../help_checks/README.md). The [row measurements](../flow/README.md) include the separate compositor tests for prices, signatures and captions.

## Repeat the checks

Build the current Hours source first. See [the regression controls](controls/README.md) for the extracted baselines. Then follow the [host](host/README.md), [native](native/README.md), [field pacing](pacing/README.md), [shaft restoration](lens/README.md), [chord](chord/README.md), [weather](sky/README.md), [journal](../journal/README.md), [visits](../fieldbook/README.md) and [browser](player/README.md) procedures. For a quick audit using only Python, run `python3 -B acceptance/undertaking-hours/coverage/check.py` from the repository root.
