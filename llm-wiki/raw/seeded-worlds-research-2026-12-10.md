# Seeded worlds research, 2026-12-10

[Seeded worlds](../wiki/seeded-worlds.md) · [Independent GBDK ROM probe](seeded-probe-2026-12-10.md)

## Source observations

| Source | What the source establishes |
| --- | --- |
| Pan Docs | CGB memory map, 32×32 hardware tile maps, separate CGB BG attributes, 8×8 2bpp patterns, CPU/PPU memory access restrictions and normal/double-speed timing. Pan Docs reports 160 M-cycles for OAM DMA at either speed. [Memory map](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Memory_Map.md) · [Tile maps](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Tile_Maps.md) · [Tile data](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Tile_Data.md) · [VRAM access](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Accessing_VRAM_and_OAM.md) · [Rendering timing](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Rendering.md) · [456-dot scanline](https://raw.githubusercontent.com/gbdev/pandocs/master/src/STAT.md) · [OAM DMA](https://raw.githubusercontent.com/gbdev/pandocs/master/src/OAM_DMA_Transfer.md) |
| GBDK, RGBDS and GB Studio | GBDK documents explicit-width integers, ROM/SRAM banking, memory access and ISR costs. RGBDS documents selectable sections and instruction timings. GB Studio can export its GBVM engine for direct native edits. [GBDK coding guidelines](https://gbdk.org/docs/api/docs_coding_guidelines.html) · [Banking](https://gbdk.org/docs/api/docs_rombanking_mbcs.html) · [Interrupts](https://gbdk.org/docs/api/docs_using_gbdk.html) · [RGBDS assembler manual](https://raw.githubusercontent.com/gbdev/rgbds/master/man/rgbasm.5) · [SM83 instruction timing](https://raw.githubusercontent.com/gbdev/rgbds/master/man/gbz80.7) · [GB Studio engine eject](https://www.gbstudio.dev/docs/extending-gbstudio/engine-eject/) |
| Quintra | Game Boy Color C/GBDK runtime, Rust developer tools, seeded mission topology and room generation. The published parity test reads completed ROM room maps from WRAM for comparison with its Rust reference. The README describes a progression-critical placement bug fixed with actor-footprint reachability and a separate cold emulator SRAM preflight. The project uses MPL-2.0 for software and separately controls art, audio, writing and branding. [Project and license](https://github.com/struktured-labs/quintra) · [Cartridge generator](https://raw.githubusercontent.com/struktured-labs/quintra/main/src/game/procgen.c) · [Parity harness](https://raw.githubusercontent.com/struktured-labs/quintra/main/scripts/test_procgen_parity.py) · [Build and verification targets](https://raw.githubusercontent.com/struktured-labs/quintra/main/Makefile) |
| Pirate's Folly | The pinned assembly source has a coordinate-keyed lattice hash, fixed-point terrain sampling and a seed-dependent world lookup. Its schedule prepares entering cells before blitting and its source includes a host/ROM seed sweep. The README distinguishes an eight-digit seed from its internal 16-bit fold and documents two alternating save slots. A fold limits distinct effective terrain seeds. Its layout and transfer figures apply to its implementation. [README](https://raw.githubusercontent.com/splch/pirates-folly/ffae280f41de2d0ee1bb7d6f02452dc85e7e885e/README.md) · [SM83 world sampler](https://raw.githubusercontent.com/splch/pirates-folly/ffae280f41de2d0ee1bb7d6f02452dc85e7e885e/src/world.asm) · [Seed sweep](https://raw.githubusercontent.com/splch/pirates-folly/ffae280f41de2d0ee1bb7d6f02452dc85e7e885e/tests/lint_worlds.py) |
| Coordinate generation and hex topology | Eiserloh discusses stateless, addressable noise for unordered queries. LayerProcGen documents deterministic context from lower-layer chunks, including boundary halos. Red Blob derives axial coordinates, six neighbors, pixel transforms and hex graph distances. These are algorithm references with no SM83 timing claim. [GDC noise-based RNG](https://www.gdcvault.com/play/1024365/Math-for-Game-Programmers-Noise) · [Layer dependencies](https://runevision.github.io/LayerProcGen/md_LayerDependencies.html) · [Red Blob hex grids](https://www.redblobgames.com/grids/hexagons/) |
| Physical cartridge | OpenAI advertises 4 MB of reprogrammable storage and .gb/.gbc support. ModRetro documents flashing through Chromatic Developer Mode. These sources leave persistent window count and cold-boot retention for the supplied cartridge unverified. [OpenAI product specifications](https://openai.com/supply/product/modretro-codex-cartridge/) · [ModRetro quickstart](https://support.modretro.com/en_us/chromatic-codex-edition-quickstart-guide-By1iOlcMg) |

The source reads confirm that both approaches exist on Game Boy hardware. Their author-reported timing or capacity belongs to the named build and is unsuitable as a direct estimate for a new engine. No third-party game was built or played for this research.

## Synthetic host check

A standalone fixture for this research ran in memory on macOS arm64 with CPython 3.13.3. It generated chunks covering `[-4,4] × [-4,4]` for seeds `0, 1, 2, 255, 65536, 0x12345678, 0x80000000, 0xffffffff`. It regenerated them in shuffled and reverse order. A checker enumerated actual open border crossings from walkable cells under both four-neighbor square and six-neighbor axial movement. It compared each crossing against the selected shared-edge set and confirmed zero extra diagonal hex crossings. Separate breadth-first searches from the origin hub reached every carved cell for all eight seeds with both neighbor tables. It also verified 16-cell floor decomposition for every signed 16-bit coordinate.

The fixture used version 1 and the following byte-for-byte hash contract. Explicitly mask the multiplication after every byte. The struct format has no padding. In a cartridge reference, use unsigned-32 operations and serialize each input field explicitly. Using selected upper bits below is sufficient to reconstruct this fixture, which makes no hash-quality claim. [FNV-1a specification and constants](https://www.rfc-editor.org/rfc/rfc9923.html)

```python
from struct import pack

def key(seed, version, stream, x, y, variant=0):
    value = 0x811c9dc5
    for byte in pack("<IHBhhB", seed, version, stream, x, y, variant):
        value = ((value ^ byte) * 0x01000193) & 0xffffffff
    return value
```

- For a non-origin parent, take a unit step toward zero on x if y is zero, or on y if x is zero. When both are nonzero, stream `1`, variant `0`, picks x when bit 31 is zero and y when it is one.
- For adjacent chunks A and B along an axis, use the lexicographically smaller coordinate pair. Axis variant `0` means endpoints differ on x, and `1` means they differ on y. Open the edge when either `parent(A) = B` or `parent(B) = A`, or when the top four bits of stream `3` are zero. The selected port offset on the unchanged axis is `3 + ((key(stream=2) >> 24) % 10)`, applied to both sides.
- Starting from each border opening, first step one cell toward the interior. Then move along x to local x=8 and along y to local y=8. Add hub (8,8) even if the chunk has no selected edge. Keep all other cells blocked. The selected portals at offsets 3 through 12 keep corner diagonals sealed.
- SHA-256 of the fixture's occupancy bytes in the seed order above, chunks sorted by x then y, and row-major local cells with 0=blocked and 1=carved, was `21600b593a45aaa79861a770b914e19379564a61376b790fa220e5cf77457969`.

| Seed | Hash at version 1, stream 2, x=−1, y=0, variant 0 |
| --- | --- |
| `00000000` | `27122638` |
| `ffffffff` | `e5a3c054` |
| `12345678` | `61d116a8` |

This fixture ran only on the host. It checked the carved graph and seam rules with point-sized actors. Terrain layers, gate puzzles, scrolling, SM83 timing and power-cycle SRAM were outside the fixture. The independent GBDK ROM probe implements a separate small generator contract and checks repeatable outputs and shared edges in PyBoy. It supplies on-target instruction execution evidence for the cartridge toolchain. [Independent GBDK ROM probe](seeded-probe-2026-12-10.md)

## Proposed verification matrix

| Test | Evidence to capture |
| --- | --- |
| Generator identity | A table of signed boundary coordinates, streams, profiles and seeds covering zero, high bits, all ones and seam crossings. Compare raw chunk bytes in a host reference and live ROM WRAM. Shuffle request order, evict and revisit, compare both sides of each shared seam, and verify that adding a cosmetic query leaves topology fixtures stable. |
| Connectivity and solvability | Flood-fill required portals, actors and exits with the real collision footprint. Run a separate state-space traversal for keys, switches, one-way transitions and consumption. Include deliberately invalid fixtures, bounded retry exhaustion and fallback parity. For unlockable loops, check whether they bypass a required objective. |
| Replay | Pin emulator version, input trace, hardware mode, ROM hash, world identity and initial save. Feed buttons on numbered simulation ticks and compare canonical state at checkpoints. Repeat across renderer load and cache eviction. Keep wall-clock counters out of world generation. A matching map and an equivalent full replay are separate assertions. |
| Persistence | Verify changed and untouched chunks after discarding cache and regenerating. Use a fresh emulator process with real cartridge RAM bytes. Check CRC/marker corruption, interrupted writes, fallback copy, capacity and older generator versions. On a physical cart, cold-start after saving unique test patterns to detect bank mirroring and verify actual persistence. Record cartridge, firmware, mapper header, ROM hash, and observed retained banks. |
| Timing and resources | Use fixed camera/controller traces for cold boot, warm revisit, seams, corner movement, fastest supported camera, maximum hex redraw, save activity and representative actor/audio load. Use profiler symbols and compare native builds with equal output and budget. Record normal/double-speed mode, cycle units, maximum dirty queue, missed frame deadlines, fixed/switchable ROM bank usage, WRAM per bank and stack high-water. Verify hardware display and input behavior on the same artifact. |

Use ROM linker maps and the emulator profiler before scheduling hardware verification. Hardware measurements belong beside emulator measurements with the method and unit recorded. The wiki's derived byte and cycle counts are budgeting examples. [Emulicious profiler](https://emulicious.net/) · [GBDK emulator profiling controls](https://gbdk.org/docs/api/gbdk_2emu__debug_8h.html)
