# Undertaking title study

One ImageGen study used three unmodified 160 × 144 LCD captures from the field-guide release on Player 01. Each file went into the image request as a visual reference. The surface plant supplied the horizon and headframe, the rail route supplied the underground section, and the Codex supplied the brass framing. The capture source is the emulator replay of ROM `f429645a787f369aa50def46572fa923728a53f8dbe17d39c63ddeb272de508d`.

| Input | SHA-256 |
| --- | --- |
| [gauges-surface.png](../../acceptance/mine-field-guide/field-guide/gauges-surface.png) | `b97d0699760ba12813f3929dd24a6babe4a9dbc49b9a2206cd4da5d6f6c8fb78` |
| [10-new-route-cart.png](../../acceptance/mine-field-guide/integration/10-new-route-cart.png) | `3e6ee74eabca2bdf7c85f26a4e8b01c60e035cda33b1e602a5693e0b1bd35040` |
| [codex-03.png](../../acceptance/mine-field-guide/field-guide/codex-03.png) | `9dac21daa71c4dbf1b6129fd31f00d68f99a5b14ba2270723db1652a62eeb7be` |

## Study

![ImageGen title study](../../mine/assets/title/undertaking-study.png)

ImageGen returned a 1322 × 1190 PNG with SHA-256 `e803158876b2bca017594673abfeda4b661cd2ca8a5138e104b02ef4a1a2eb31`. The prompt is recorded as submitted.

> Design one opening screen for the original Game Boy Color game UNDERTAKING. Use the three supplied actual 160×144 game screenshots as the visual sources for hardware-scale pixel shapes, native colony, timber/brass, slate texture, forge colours, orthographic flat section. Produce a single coherent straight-on, unframed 10:9 display mock-up, nearest-neighbour pixels. A thin Victorian colliery on the skyline, below ground an enormous word UNDERTAKING spelled exactly in one line as channels excavated out of the rock: letters built of railhead beams, pit props, shafts, cross ties and tiny lanterns. Legible at handheld size, individually readable ten letters with clear rock between, high contrast pale timber around dark cuts. Two understated selectable options underneath in distinct rows reading NEW GAME and READ CODEX. Use visually quiet negative space around the menu; no other text, no controller art or console mock-up, no HUD on this screen. Restrained, fine, meticulous coal and iron engraving. Strict flat 2D elevation. This is a concept reference for hand-authored cartridge tiles.

## Native engraving

The skyline is sampled from the study. Repeated shale tilework keeps the underground space within the VRAM budget. Individually drawn letter strokes form each rail, joint and pit prop, with hanging lamps inside the wordmark. Two separate selector plaques use native 5 × 7 glyphs. The focus moves by replacing two tilemap cells.

The exporter packs 189 tile patterns including the selector, 360 tilemap cells and eight four-colour RGB555 palettes. Run `make -C mine art` to compare the generated files with their editable sources. [Art exporter](../../mine/tools/art/undertaking_title.py) · [Native pixel proof](../../mine/assets/title/native-title.png)
