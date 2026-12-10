# Mine enrichment native qualification

PyBoy passed all 23 native qualification checks on the clean-reproduced 64 KiB CGB cartridge `bfeb1caedf37601e3855d4db62092af8ff1e78289eb5defa3eab485c84f8d308` with linker symbols `ab89d7207ae95e1cd2b23456c6bb8ba019ec1527c2086842ba9c6582a9b87073`. The first physical shipment sold six ore for $30 at tick 109. Paid orders expanded the east drift and commissioned different depths from the same seed. All 49 camera offsets were observed. A second cold boot played the fixed input for 14,047 frames and matched 23 checkpoints and 27 complete native framebuffers, including OAM. [Build identity](rom-identity.json) · [Fixed-input verification](independent-input-verification.json) · [Native contact sheet](native-contact-sheet.png)

The cartridge’s observed state transitions matched 61 distinct model edges without a rejected sample. The deterministic manifest bound to the recording also matches the shared model’s manifest. The native replay retains individual settled button timings and cash and ore conservation from the opening field through combat, research, cancelled orders and seed replacement. Two complete qualification runs produced 189 byte-identical artifacts. [Execution transcript](native-run.log) · [Model check](model-check.txt) · [Native recording](native-replay.json)

## Exact feature replays

Each fixture booted the same ROM. A second cold boot executed the recorded input and reproduced its checkpoints and LCD frames.

| Replay | Checkpoints | LCD frames | Observed behavior |
| --- | ---: | ---: | --- |
| [Living strata](../features/living-strata/feature-results.json) | 17 | 25 | Two seeds and a same-seed return, bedding, rook and bat motion, firing-boiler plume, camp through town growth, daylight, ridge parallax and the live lift cable. |
| [Defence](../features/defence/feature-results.json) | 15 | 13 | Paid basic and Arc emplacements rise, fire, travel, hit and lower. Damage matches the locked target. Repeated strikes follow 12- and 8-tick intervals. |
| [Minerals](../features/minerals/feature-results.json) | 31 | 17 | Cleavable Copper cuts four units in 14 powered ticks and sells all 23 units for $184. Foxfire cuts in 16 ticks versus Violet ore in 14, and both sell six units for $72. Native samples show the Foxfire glint and its one-slot VRAM pattern writes. |
| [Steam and investment](../features/steam-and-investment/feature-results.json) | 42 | 18 | The cart takes four, three and two ticks per cell across the Haulage choices. A grade-two sale finances a boiler. A hostile disables the exposed boiler with 18 ore in transit, sheltered steam keeps the loaded lift moving, and a $10 repair restores gallery supply with cargo intact. Drill sale credits $13 and preserves track. |
| [Track and tunnels](../features/track-and-tunnels/feature-results.json) | 34 | 6 | Independent drill batches cross the same boiler and track, then the outer batch crosses both Arc cells and the upgraded rail. Paid cuts preserve shared rock partitions in both directions. The non-nominal depth-11 drill sells six ore for $30. |

The two panel opening paths first changed the LCD in three frames and completed in 11. Each opening stage occupied its expected rectangle, and both HUD rows retained the shared compact font. Under capacity stress the animated panel completed in 12 frames and B restored the exact field in six. [Panel animation](../animation/opening-contact-sheet.png) · [Capacity stress](../stress/README.md)
