# ONO-035 native emulator qualification

**Both native replays passed.** PyBoy 2.7.0 on CPython 3.13.12 used pad presses and releases with read-only WRAM, VRAM and LCD observations. A second cold boot replayed the fixed input timelines and reproduced the archived states, image pixels and OAM at their recorded frames.

- ROM SHA-256 `f429645a787f369aa50def46572fa923728a53f8dbe17d39c63ddeb272de508d`
- Same-build `.noi` SHA-256 `196e39d9d11bd9eec983f57d1296c58921eb9252e832735e3dba1424f9cd8260`
- [Integration replay](integration/native-replay.json), [transition manifest](integration/transition-manifest.json) and [independent verification](integration/independent-input-verification.json) cover the established game loop, 23 settled checkpoints and 27 native images across 14,121 LCD frames.
- [Field-guide replay](field-guide/native-replay.json), [feature verdict](field-guide/feature-results.json) and [independent verification](field-guide/independent-input-verification.json) cover 16 settled checkpoints and 15 native images across 2,158 LCD frames.
- [Full native qualification](native-qualification.txt) passed all 24 gates. The [ROM identity](integration/rom-identity.json) confirms that an independent empty build reproduced the cartridge and its symbols byte for byte.

The focused replay compared eight gauge frames and symbols against live CGB tile patterns and verified each readout against the same-build symbols. At the shaft tip it rendered depth `8` and steam `8/2`. At the surface with the starter consignment loaded it rendered the truck at `6/8`. [Surface gauges](field-guide/gauges-surface.png), [shaft gauges](field-guide/gauges-shaft.png), [loaded truck](field-guide/gauges-loaded.png)

Extraction cost $24. The $44 till held a $24 reserve, leaving $20 spendable and a $4 shortfall. The refused order preserved cash, equipment and terrain. The later shaft quote showed the actual $42 till and $18 spendable. Confirming the $8 order left $34 in the till and extended the shaft once. [Reserve shortfall](field-guide/reserve-shortfall.png), [shaft quote](field-guide/reserve-quote.png)

A opened site actions and Info showed the selected lift. Start opened the pause menu with Resume, New Shift and Info / Codex. The replay checked all nine pages, the eight illustrations, Left and Right limits, B back to the focused guide choice and Start directly to the field. Truck cargo and its countdown held through page navigation at tick 104. The same six units sold for $30 after play resumed at tick 109. [Lift Info](field-guide/site-info.png), [Codex and HUD contact sheet](field-guide/native-contact-sheet.png)

The host qualification exercises debt, essential credit and below-reserve recovery eligibility.
