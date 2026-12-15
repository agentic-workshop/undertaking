# ONO-205 field pacing and display capacity

The native driver boots deed `51A7`, pays for its placements through the controller, compares both lenses and records PyBoy 2.9 LCD frames. A signed Undertaking Trials cartridge with four economic terms supplies the predecessor comparison. Physical Chromatic timing and display behaviour remain open.

## Integrated preview

Candidate 05 `f988d4a0` passed all 35 timing cases with the strict driver. The longest moving 3× tick interval fell to 24 frames in the mixed encounter and 22 in the natural encounter. The corresponding still intervals were 20 and 19. Visible reticle response stayed within five frames across both lenses, and the longest paused lens change settled in 24. All 24 placements matched at native LCD scale.

The preview measured 7,129 LCD frames, 95,011 sampled VRAM and palette stores, and 281,036 stack observations. All sampled writes stayed within LCD and address limits. Peak OAM use was 33 entries and ten on one scanline. Detail used up to 215 of 350 BG leases and 30 of 64 visible OBJ slots. The lowest SP was `0xDE95`, with 1,173 bytes above the detail cache. This preview check used SHA-256 `f988d4a0a340c8a2f4e9c67992cefea5516efc4625e854a22fbf9366219e8039` and symbols `a108e9bfea01d4b9665ddd1130e21e16d42631ab8cc966f799d2e656cf33c048`.

## Candidate 03 baseline

The 2 MiB Hours baseline `187d1f27` exceeded the inherited 24-frame tick limit three times while panning at 3×. Two intervals occurred with two staged giants, a fungus, a loaded wagon and three paid workers. One occurred during the untouched game's first natural wave at shaft depth 24. Each interval was 25 LCD frames and 3,511,140 emulator CPU cycles. Every measured camera move showed its reticle within five frames, against the inherited six-frame limit. [First staged exceedance](baseline/mixed-threats-3x-camera-first-tick-over-24.png) · [First natural exceedance](baseline/natural-wave-3x-camera-first-tick-over-24.png) · [Baseline results](baseline/results.json) · [Raw trace](baseline/trace.json.gz)

| Case | v6 max tick, still / moving | Hours baseline max tick, still / moving | Hours max visible reticle |
| --- | --- | --- | --- |
| Opening 1× | 16 / 16 | 16 / 17 | 4 |
| Opening 3× | 18 / 21 | 19 / 21 | 3 |
| Yard 1× | 17 / 18 | 17 / 19 | 4 |
| Yard 3× | 19 / 22 | 19 / 21 | 3 |
| Paid full registry 1× |  | 18 / 20 | 4 |
| Paid full registry 3× |  | 20 / 23 | 3 |
| Staged mixed threats 3× |  | 22 / **25** | 3 |
| Natural wave 3× |  | 22 / **25** | 3 |
| Aquifer and cavern 3× |  | 20 / 24 | 3 |
| Deep foxfire 3× |  | 19 / 19 | 3 |

At 1× the Hours yard displays all 16 paid turret bodies as background tiles. The v6 yard reproduces ten absent bodies despite all 16 accepted orders. It reaches 16 hardware objects and all ten entries on a scanline, compared with six objects and four per scanline in the Hours yard. The Hours mixed threat case reaches 33 objects and ten per scanline. The first saturated frame places 30 objects and fills lines 56–61. The same 24 paid machine locations were checked on the LCD in both lenses, including all 16 linked tower cuts after panning across the full yard. [Hours yard](baseline/dense-yard-1x.png) · [Hours detail](baseline/all-machine-cells-3x-03-04.png) · [v6 yard](trials/dense-yard-1x.png) · [First saturated frame](baseline/mixed-threats-3x-steady-first-full-scanline.png) · [v6 results](trials/results.json)

### Live workload

- Wage work and deposits paid for the 16 yard towers, then six gallery cuts, lamps, rails and five gallery machines. The full registry used the original drill, a second rig, three signed posts and a delivered lot of 12 coal sacks. The headed rigs alternate two visible working poses, and the native trace records ore and freight positions from simulation.
- A separate branch stages the three enemies and wagon in the paid gallery. Native simulation steps the giant fungus from column 5 to 6 at tick 87. The same scene reaches 30 visible detail OBJ tile IDs and retains the fixed bodies behind the moving threat. The untouched branch sinks to depth 24 and observes the first fungus climbing from row 24 through rows 23 and 22. [Fungus motion](baseline/natural-wave-3x-steady-motion-3.png)
- Another cold boot pays for 11 shaft orders to depth 52. At depth 24, the camera crosses water, open cavern and the copper seam. At depth 52 it pans across foxfire. Native tile readbacks track their visual phases as the game ticks. [Aquifer and cavern](baseline/aquifer-cavern-3x-steady-motion-1.png) · [Deep foxfire](baseline/deep-foxfire-3x-steady-motion-1.png)

### Measured machine limits

The baseline sampled 7,549 LCD frames and 95,166 linked VRAM and palette store attempts. No sampled store hit mode 3 or an invalid address, and the two overlap planes committed in VBlank. VBlank interrupts continued through slow controller passes. No sampled LCD frame was disabled. Paused A+B lens chords published a settled view within 25 frames and temporarily disabled OBJ during the transition. All sampled scenes remained at their requested scale.

The baseline observed up to 215 of 350 detail BG leases and 30 of 64 visible detail OBJ slots. The lowest sampled SP was `0xDE96`, 1,174 bytes above the detail cache ceiling at `0xDA00`. The stack top is `0xE000`. The same probe saw `0xDE9F` on the v6 predecessor. Candidate 03 has 36 bytes between the fixed data segment and `0xD000`. These are observed limits for the routes above.

## Reproduce

Use the checkout's campaign harnesses and Python with PyBoy 2.9 and Pillow. Pass the exact ROM alongside its same-stem `.noi`. Select a fresh output folder. The driver emits native 160 × 144 PNGs, a per-case JSON summary, the branched pad and paid-order tape, and a gzip trace of LCD frames and linked CPU hooks. `--strict` returns failure after recording timing or display exceptions. `--suite dense` runs the yard, full-registry, staged and natural-spawn routes.

```sh
python3 -B acceptance/undertaking-hours/qualification/pacing/replay.py \
  --rom /path/to/undertaking.gbc --out /tmp/hours-pacing --strict

python3 -B acceptance/undertaking-hours/qualification/pacing/replay.py \
  --edition trials \
  --rom acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.gbc \
  --out /tmp/trials-pacing --strict
```

The linked opcode signatures identify library map, pattern and palette stores and the two direct overlap-plane stores. The driver samples LCD mode immediately before each store. Frame-end OAM counts use every entry whose Y extent overlaps a line, including X-clipped entries. Stack observations come from linked execution and frame-end hooks. The hook registration checks that the ROM's live art tables retain their original bytes. An independent baseline replay with hooks disabled matched all 7,549 sampled LCD frame states, cycle counts and 75 shared native screenshots. A camera action's visible response requires the native RGB reticle pixels to match the decoded active OAM patterns. Timing intervals use the entry point of the live simulation tick and the emulator's LCD-frame and CPU-cycle counters. The v6 run covers the opening and 16-turret routes common to both editions. Its original machine-overlap replay is also retained. [Archived crowding replay](../../crowding/README.md)

## Distributed cartridge

[Candidate 11 results](../final/pacing/results.json) · [LCD and CPU hooks](../final/pacing/trace.json.gz) · [1× registry](../final/pacing/all-machine-cells-1x.png) · [3× west yard](../final/pacing/all-machine-cells-3x-03-04.png)

All 35 cases passed on `86c5c497`. Across 7,131 measured LCD frames the replay observed 399 ticks, 95,004 map, pattern and palette stores, and 281,031 stack samples. Mixed threats reached 20 frames still and 24 moving at 3×. The first natural wave reached 19 and 22. The maxima for reticle appearance and paused lens settlement were five and 24 frames respectively. The lowest sampled SP was `0xDE94`, 1,172 bytes above the cache. Peak occupancy reached 33 objects, ten on one line, 215 of 350 background leases and 30 of 64 visible object tile slots. All 24 registered positions passed both lens checks.
