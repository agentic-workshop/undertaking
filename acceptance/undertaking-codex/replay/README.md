# ONO-095 · Reading the cartridge

[crawl.py](crawl.py) drives PyBoy from a cold title with the eight Game Boy buttons. The public walk visits every choice on every leaf, including duplicate destinations under different aliases. It predicts the next record, leaf, cursor and history depth from the compiler manifest. It checks the returned position, every visible text run and the exact two-plane House arrow against the native LCD. No controller inputs depend on editing memory.

## Repeat the walk

Start with a campaign build and its `codex.json`, `face.h` and symbols. Use the Python environment for the campaign tests. The [disclosure test](../veil/disclosure.py) produces a version 5 journal in `deed-1/live/awake.sav`. For the version 4 control, [previous.py](../veil/previous.py) plays the preserved d000a433 cartridge to the same public awakening. Omitting the journals runs the public, timing and title checks.

```sh
"$PYTHON" -B acceptance/undertaking-codex/veil/disclosure.py /tmp/book-new
"$PYTHON" -B acceptance/undertaking-codex/veil/previous.py /tmp/book-old
"$PYTHON" -B acceptance/undertaking-codex/replay/crawl.py /tmp/book-proof \
    --crisis /tmp/book-new/deed-1/live/awake.sav --legacy /tmp/book-old/awake.sav
```

- **smoke** uses all eight buttons. The reader opens at Contents, turns the Freight pages, follows Ore route to Stalled loads, Lift and Steam, backs up and tries Select and B. It opens The Reach and follows the link on the last page of Freight orders to Lift a line. Start returns to the title. This short tape is suitable for browser comparison.
- **boundaries** compares every frame of at least 46 redraws with the old screen, the eight-tile House seal and the destination. It requires them in that order and checks 13 sequences of short, held, repeated and overlapping buttons on a single visit.
- **public** follows both the subject and name directories. It checks Empty truck, Lift and No dividend by name. The stress route includes a held A, A+B, held paging, repeated Select, wrap in both directions and 24 links between Cart and Drill. It checks the surviving 16 bookmarks. On Ore route it presses B five frames after A and holds through the transfer to require a single return. One distinct B tap can also be remembered during a redraw. A negative control changes a copy of the loaded cart image and requires the reference checker to reject it.
- **known** and **legacy** load the supplied journal on a fresh boot. Start opens the House journal. The reader checks every conditional body against the revealed variant. The checks include the pre-entry campaign values, economic counters, the return to the selected journal row and the original cartridge save bytes.
- **volatile** repeats the smoke route on the no-RAM build when present.

## Check Back during a redraw

The full walk includes this test. To run only the timing cases, use the same campaign build and environment.

```sh
"$PYTHON" -B acceptance/undertaking-codex/replay/crawl.py /tmp/book-proof --boundaries
```

On Ore route, A opens Truck sales. Try B for four frames starting 5, 8, 10, 13, 14 and 17 frames after A. Each must retrace exactly once. The first tap ends before the new page is ready. Also try a long hold, a one-frame tap, A+B together, a staggered overlap, two taps within one transfer, a new B during a previous return and B during a page turn. The two chord cases leave Truck sales open. The two taps within one transfer share a single pending return. The last two cases check the row and the history depth on Freight and Ore route respectively.

`boundaries/result.json` records the time to each observed destination and return. `boundaries/index.json` includes the input sequence and trail for each case. Each audited move also records `source_seal_target`, the counts of complete old, loading and new frames. The loading screen in `boundaries/seal.png` is a real capture. Its expected pixels come independently from the generated `house_seal` tiles and the native House palette.

## Reading the evidence

`coverage.json` records the ROM, symbols, manifest and replay results. Each route supplies a `pad.json` tape with native PNG names and SHA-256 digests, an `index.json` linking screens and individual button transitions to the manifest, and a `result.json` summary. Each image is a direct 160 × 144 capture. A second cold emulator replays the recorded input frames without navigation logic, symbols or manifest, then compares every captured pixel.

Record IDs, leaf numbers and cursors in JSON start at zero. Filenames count pages from one. Timing values count LCD frames since button contact. `changed` marks the first visible pixel change, which can include animation. `ready` marks a stable reader state. `displayed` marks the first full LCD frame identical to the verified settled frame. Holds longer than the ordinary four frames are in the tape's `holds` array. Contrast uses the native ink and background colours with relative sRGB luminance. The [specimen check](../specimens/validation.py) verifies the banner or portrait, field artwork, OAM and alternate poses.

| Design subject | Actual public capture |
|---|---|
| Contents, Freight selected | contents-focus.png |
| Freight, Lift selected | freight-focus.png |
| Ore route | ore_route-1.png |
| Three cave creatures | creatures-1.png |
| Inez | steward-1.png |
| Rail travel | travel_time-1.png |

The design studies live under [pages](../pages/). The physical display and independent browser checks have their own evidence.
