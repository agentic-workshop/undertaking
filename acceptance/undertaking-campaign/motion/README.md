# The yard and the deep shaft · d000a433

[Cartridge](../editions/d000a433/README.md) · [Camera measurements](review.json) · [Reel frame index](frames.json)

## ONO-064 · Crossing the scroll boundary

Every row is a new cold boot in PyBoy 2.9.0, seed 51A7. Each 160 × 144 frame comes straight from the emulated LCD. The two development controls isolate the campaign renderer change in `src/zoom_render.c`. The last row shows the released cartridge with the later sprite work, first-drum event and lens emblem. All three reruns of [the camera suite](../../../mine/campaign/camera_test.py) reproduced their original qualification reports byte for byte.

| Row, top to bottom | First cursor ink | West pan | 36 pans, p95 / max | First 3× entry | Uniform fields during entry | Loaded cart entry |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c7f4b30f · original campaign | 3 | 11 | 9 / 11 | 24 | 21 | 20 |
| 20e9ee5d · motion changes only | 3 | 8 | 8 / 8 | 20 | 17 | 18 |
| d000a433 · release | 3 | 7 | 7 / 7 | 21 | 0 | 19 |

The unit is one Game Boy frame, about 16.74 ms. A four-frame **Left** press moves the reticle from (11,0) to (10,0) in 3×. World X goes from 264 to 240 and the LCD scroll register wraps from 8 to 240. Look at the white corners on the upper left. The trailing edge leans toward the target at +3. The wheel arrives on the left at +7 in the release, where the last two samples coincide.

| At press | +3 | +7 | First verified destination |
| --- | --- | --- | --- |
| 3853 | 3856 | 3860 | 3864 |
| 3754 | 3757 | 3761 | 3762 |
| 4469 | 4472 | 4476 | 4476 |

![Three native westward pans across the winding wheel](pan.png)

**A** accepts Zoom to 3× on the Mine Office menu over (10,4). The release holds a winged emblem on the dark field at +8 and +20. The gauges stay in place. The two historical settled headframes have identical RGBA hashes. The last column is sampled one frame after the camera settles.

| At press | +8 | +20 | Verified headframe |
| --- | --- | --- | --- |
| 929 | 937 | 949 | 954 |
| 929 | 937 | 949 | 950 |
| 1365 | 1373 | 1385 | 1387 |

![Three native scale changes showing the historical shutter and current emblem](lens.png)

The [earlier public checkpoint](../checkpoint/camera/qualification.json) already included the optimization. It also took 7 frames at the 95th percentile for pans and 21 for the first zoom, with 16 uniform fields. The current release retains those timings and fills the shutter. Its idle tick p95 was 21 frames, versus 19 and 18 in the development controls. Across 54 taps, release response was 3 frames at p95 and 4 at worst.

### Command and cartridge checks

- In 1×, 3× and mixed play the player paused, cancelled, then paid exactly $22 for a boiler at (12,4). Both controls have the same pre-order state and the same 124 simulation hashes for ticks 31–154. With the release’s new opening the order falls on tick 60. All three release routes agree on ticks 61–184. Those comparisons include terrain, timers, the House and the accounts.
- The [release route](../editions/d000a433/checks/camera/qualification.json) exercised 245 steps, 18 diagonal pans and 16 scroll wraps. Its 4,934 ordinary fields had zero split scrolls, alternate screens or uniform fields. It checked 439,589 background patterns and 12,155 sprite patterns. The 3× route peaked at 18 of 40 objects, 5 of 10 per scanline, 350 resident background slots and 616 bytes of sampled stack margin.
- The [cartridge report](../editions/d000a433/checks/qualification.json) counts 614,719 bytes used in the 1 MiB image. The fullest bank occupies 16,257 of 16,384 bytes. The camera cache occupies 2,517 bytes, with 38 fixed WRAM bytes left. These are emulator and linker checks. Physical display and cartridge behavior remain unmeasured here.

## ONO-077 · A six-unit delivery

[The deep controller stream](../editions/d000a433/checks/deep/pad.json) contains 2,208 button presses from cold boot. Every press is held four frames. Each short study follows the log up to its verified still, then releases the controls so the action stays in view. The depth is the bottom of the shaft. For the impact, the reticle looks one row lower at (9,57).

| 3× study | Shaft | Inclusive native frames | Still | Seconds |
| --- | ---: | --- | ---: | ---: |
| [West gallery](west.gif) | 12 | 8109–8513 | 8109 | 6.78 |
| [Impact](impact.gif) | 56 | 26541–26689 | 26649 | 2.49 |
| [Grade-three lift](gem-hoist.gif) | 56 | 34989–35165 | 35045 | 2.96 |
| [Crane to truck](gem-crane.gif) | 56 | 35955–36311 | 36199 | 5.98 |

![Four samples per study, in table order](contact.png)

The fifth film, `sale.gif`, follows **all** the buttons through payday. It keeps the original camera changes. The read-only probe checks the complete lift record, mine ledger and PNG against all five recorded stills. The six grade-three units sell for $72. From the loaded truck at frame 36284 to the last frame at 36735, sold units rise from 419 to 425, revenue from $2,290 to $2,362 and the till from $218 to $290.

![Grade-three lift at 35045, overview at 35378, crane at 36199, truck at 36284 and payday at 36735](payout.png)

**The sale posts at frame 36357, tick 1094.** The log first shows six grade-three units in the crane at frame 36048. The truck takes two at 36085, two at 36140 and two at 36194. The mine marks the truck away after the sale. It returns at 36732. The five stills above show frames 35045, 35378, 36199, 36284 and 36735.

The [index](frames.json) lists the first native frame of every run of identical pixels. A run lasts until the next entry or through the inclusive end of the shot. Each entry gives its native RGBA checksum and GIF delay. Clip file checksums refer to the generated 5× copies. The four linked previews use the same pixels and delays at 1×. Each enlargement was decoded and checked across all 25 pixels of every 5 × 5 square.

The four short studies track native time to within one centisecond at each change. The longer film has 1,691 scanouts and 668 changes including the initial image. For browser playback, GIF delays have a two-centisecond floor. This stretches the full GIF to 28.48 seconds with up to 0.64 seconds of temporary lag. The lossless RGB video restores all 1,691 frames at exactly 4,194,304 / 70,224 Hz (28.31 seconds). Its timing comes from the native frame indices.

## Repeat the checks

Use Python with PyBoy 2.9.0, NumPy, Pillow and ImageMagick 7. For the exact-rate video add FFmpeg with libx264rgb and ffprobe. From the repository root run

```sh
cd acceptance/undertaking-campaign/motion
python -B camera.py /tmp/undertaking-camera
python -B receipt.py /tmp/undertaking-reel --jobs 3
python -B lossless.py /tmp/undertaking-reel
```

The default camera replay uses the [released ROM](../editions/d000a433/undertaking.gbc) and the small [pad](3x/pad.csv) and [tap](3x/taps.csv) logs. Their SHA-256 values must agree with the released report. It checks nine intervening PNGs from boot through the west edge and reproduces the bottom row of each camera sheet. To repeat the whole ONO-062 suite from the release source, use a clean checkout at `345069d`, run `make -C mine campaign`, then run `python -B mine/campaign/camera_test.py` from its root. Compare `mine/build/campaign/camera/qualification.json` with the archived report.

The two development controls were rerun from retained QA builds. Their original binaries are outside this evidence package. With those builds available, pass all three `build/campaign` directories in order to `camera.py` after its output path. The [row report](review.json) identifies each cartridge, symbol file, probe, qualification result, controller stream, comparison trace and sampled frame by hash.
