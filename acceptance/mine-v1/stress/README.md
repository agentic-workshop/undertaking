# Native cartridge stress replay

The replay starts from a cold boot, enters seed `0002` through the controller, and pays for every order with freight revenue. It builds routes at depths 8, 24, 40 and 56 and completes the heavy-drill and armoured-lift research and installation. It measures the baseline surface, a surface with 24 machine records, and the bottom gallery with the full registry.

`stress-results.json` identifies the exact cartridge and linker symbols, records the live workload and budgets, and gives results. `stress-raw.json` retains the pad timeline, economy checkpoints, all steady cadence readings, per-frame OAM and stack samples, and input phase trials. The three PNG files are original 160 × 144 emulator frames.

The full-workload capture is at tick 2055. It records 24 machine entries, a powered turret at (9, 56), three live hostiles, a returning lift with six units, and a loaded cart with another six units. At this checkpoint, 136 units had sold for 992 credits and the mine had no debt. Two hostiles occupy the same cell in the capture.

## Reproduce

Use Python with PyBoy and Pillow from the Chromatic toolchain or an equivalent environment. Run from the project root with the expected ROM SHA-256 from `stress-results.json` and the matching `.noi` file beside the ROM.

```sh
python mine/tools/replay/stress.py \
  --rom mine/build/ono-sendai-mine.gbc \
  --expected-sha256 EXPECTED_ROM_SHA256
```

Each steady interval begins and ends at a distinct simulation update observed at the cartridge's VBlank wait. The simultaneous workload group requires both ends of an interval to have 24 machine records, three living hostiles, a powered defence, a loaded returning lift, and offset 48. The OAM counts include every sprite whose Y extent participates in hardware scanline selection.

A separate input phase sweep starts from each existing pad-reached checkpoint. The replay restores the in-memory emulator state between trials, moves the cursor one cell, and reads the six identifying pixels at the old and new positions on each LCD frame. The reported stack high-water mark is the lowest SP observed at LCD frame boundaries and selected runtime function calls. The map write check samples LCD mode at GBDK's write instruction after it polls STAT in the native update loop.
