# Mine Works native stress replay

The replay cold-boots the cartridge, selects seed `0002` with the pad, and uses ore sales to develop all four nominal landings. It pays to sink the shaft in twelve stages, open and light galleries, lay connected rails, install working drills, service damaged drills, buy research and armour the lift. Surface construction fills the machine registry and crowds one sprite scanline. The deep setup adds a powered turret beside the bottom landing.

The replay samples the opening surface, the bottom at camera offset 48, and the crowded surface with all 24 machine records. The simultaneous bottom workload requires three live threats across the mine, powered defence at depth 56, a loaded returning lift and at least one loaded cart. The snapshot and captures record the actual number of threats visible in the window.

[Stress results](stress-results.json) binds the readings and original 160 × 144 PNG captures to the exact ROM and its linker symbols. [Raw evidence](stress-raw.json) retains the pad timeline, orders and budget checkpoints, all cadence intervals, per-frame OAM and stack samples, and cursor pixel trials.

## Results

The replay passed on ROM `5027324d314d80e3e79dbe4502ec11f07cacc967e8254a2fee483d4831442f48` with linker symbols `f70c37da7321175d365c6b7a399f414f97408d721267a776dc25a80a82dcfa72`. Two cold runs produced byte-identical JSON and PNGs.

At tick 1990, the [bottom capture](bottom-full-workload.png) recorded 24 machines, three live threats with one in the viewport, a powered turret at (9, 56), six ore in each of two waiting carts and a returning lift carrying two more ore. The shift had sold 196 ore for 1,214 credits. The [surface capture](surface-full-registry.png) reached 10 sprite entries on one scanline.

| Check | Observed | Limit |
| --- | ---: | ---: |
| Bottom simultaneous-workload cadence, 19 intervals | 18 LCD frames at p95 | 24 LCD frames at p95 |
| Bottom visible cursor response, 24 trials | 4 LCD frames maximum | 6 LCD frames maximum |
| Peak hardware OAM | 15 per frame and 10 per scanline | 40 per frame and 10 per scanline |
| Fixed WRAM margin | 551 bytes | Positive margin |
| Stack margin above the fixed bank boundary | 4,031 bytes at lowest sampled SP | Positive margin |
| Sampled mode-3 tile and attribute writes | 0 of 1,214 | 0 |

## Reproduce

Use Python with PyBoy and Pillow from the Chromatic toolchain or an equivalent environment. Run from the project root with the expected ROM SHA-256 from the report and the matching `.noi` file beside the ROM.

```sh
python mine/tools/replay/stress.py \
  --rom mine/build/ono-sendai-mine.gbc \
  --expected-sha256 EXPECTED_ROM_SHA256
```

Cadence counts the LCD frames between successive simulation ticks at the cartridge's VBlank wait. Both endpoints must meet the simultaneous workload conditions for an interval to count in that group. Input trials restore the pad-reached emulator checkpoint between trials and sweep 24 LCD phases. Sampled cursor pixels must move one cell within six LCD frames.

Hardware OAM counts include all entries whose Y extent participates in scanline selection. Stack headroom uses the lowest stack pointer observed at LCD frame boundaries and selected native routine entries. GBDK tile and attribute map writes are sampled at the write instruction after the STAT poll. These observations are from the native emulator.
