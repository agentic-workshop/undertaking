# Undertaking native qualification

All 28 PyBoy checks passed on the 131,072-byte Undertaking cartridge. The ROM SHA-256 is `b8bfde596c6a3171483122033f1d23a6dfa7375aed160cb22b622442ceb4afb7`. The matching linker-symbol SHA-256 is `51a09682763756a5eef5c01ef6c873cc2b981412ce4817016deac0f442577bed`. An independent build in an empty directory reproduced both files. [Cartridge identity](integration/rom-identity.json) · [Qualification output](native-qualification.txt) · [Native capture overview](native-overview.png)

## Title and Codex

A and Start each started the same clean `51A7` mine at tick zero. Both buttons opened Read Codex from the title. B and Start exited the book and restored focus to that choice. The pause Codex restored the selected Mine Office action and camera while preserving the $8 shaft extension. It held six ore in the truck at tick 104. The same ore sold for $30 when play resumed at tick 109. Repeating an edited seed reproduced the new shaft and untouched accounts. Independent cold replays reproduced 19 settled checkpoints and 19 native captures across both title recordings. [Title and Codex contact sheet](features/undertaking/native-contact-sheet.png) · [Controller replay receipt](features/undertaking/feature-results.json) · [Full-screen reading and gauges](features/mine-field-guide/feature-results.json)

## Sky and wildlife

The native trace covered 3,915 consecutive LCD frames and 160 distinct sampled gradients through one day, twilight, night, and dawn cycle. The largest per-channel RGB step was eight. The celestial disc had no absent frames. Rook and bat each made eight passes, with at most one pixel of movement between successive visible samples. The replay also captured the bat with loaded freight and a paid turret during shot travel and impact. A fixed-input cold boot reproduced all 3,915 palette and hardware-object samples and the 104 source frames for the 1.74-second GIF. [Sky contact sheet](features/undertaking-sky/native-contact-sheet.png) · [Twilight bat GIF](features/undertaking-sky/twilight-bat.gif) · [Independent replay receipt](features/undertaking-sky/independent-input-verification.json)

## Loaded mine

The integration trace reproduced 23 checkpoints and 27 LCD captures over 14,312 frames. Under the simultaneous workload of 24 machines, three live enemies, powered defence and loaded freight, the 95th percentile tick interval was 18 LCD frames. The slowest sampled cursor response took five. The loaded panel first changed pixels in three frames, completed in ten, and restored the field in six. Across the broader integration route, opening completion took at most 12 frames and focus completion at most six. There were at most 19 hardware sprites on screen and ten on a scanline. The stress probe observed 1,536 direct panel tilemap writes and found no mode 3 writes or invalid destinations. [Integration replay](integration/independent-input-verification.json) · [Panel animation](animation/opening-contact-sheet.png) · [Full-load stress](stress/stress-results.json)

## Host checks

All 24 host programs and ten rejection checks passed. Coverage reached 3,935 of 3,980 executable lines (98.87%) and 2,690 of 2,902 branch outcomes (92.69%). The traced host scenarios matched 191,945 records with zero undefined events. They observed 126 of 138 modeled edges, including every required session, panel, defence, and retirement edge. The exhaustive transition fixture exercised all 138. [Coverage totals](coverage/summary.txt) · [Model replay](model/summary.json)
