# Native pad and mine regression

The exact cartridge and matching linker symbols are recorded in [the native replay](native-replay.json). The pad reached the starter sale of six ore for $30, excavated and lit the eastern gallery, laid rail, installed a drill and shipped its six-unit batch. It also bought research, built a powered defence and repaired an attacked drill. Two same-seed shifts paid to choose different landings at depths 20 and 24. Each first tunnel showed which alternate landing the order would close. A second cold boot reproduced all 23 WRAM and topology checkpoints and all 27 native screen captures.

The replay drove the fixed HUD and camera through offsets 0–48. Depth 63 remained visible when site actions opened at offset 48. The replay checked the live HUD readouts against the mine ledger, freight counts and cursor depth. Both captured cancel paths preserved the preceding world, ore and accounts, and the separate [opening replay](../animation/README.md) checked B during reveal.

| Input event | Worst first visible response | Worst complete image |
| --- | ---: | ---: |
| Opening a floating panel | 3 LCD frames | 12 LCD frames |
| Moving focus | 5 LCD frames | 5 LCD frames |
| Redrawing an open panel | 3 LCD frames | 9 LCD frames |
| Closing a panel | 5 LCD frames | 7 LCD frames |
| Confirming a shift replacement | 4 LCD frames | 7 LCD frames |

The complete-image measurement includes visual changes elsewhere in the field. The replay also records the first changed pixel in the panel region independently. The 57 classified native model transitions matched the checked model, including the four opening transitions and normal close. The animation replay additionally observed a Seed-phase cancellation. No sampled native state pair was unclassified.

[Native capture sheet](native-contact-sheet.png) · [Cold-boot verification](independent-input-verification.json) · [Model check](model-check.txt)
