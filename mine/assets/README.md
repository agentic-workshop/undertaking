# Native Victorian mine art

The four approved [screen studies](../../references/mine-screen-studies/prompts.md) supply the silhouettes, mechanical details and palette direction. The [reference motif sheet](reference-motifs.png) shows the source areas at their study resolution. Its [crop coordinates](../tools/art/reference_crops.py) identify the exact inputs.

| Study motif | Native treatment |
| --- | --- |
| Shaft Ledger headframe, ore veins and stone | Two-tile triangular headframe cap, repeated uprights, dark coal seams below the first gallery and brighter crystal silhouettes at depth. The shale and slate use flat diagonal bands and local broken edges. |
| Night Shift crane and trestle, cut from the middle chamber | Horizontal triangular lattice beam, upright and hanging hook. Rails use a single horizontal profile with rivets or alternating ties. Installed lamps warm the finish on nearby rails and gallery floors. |
| Night Shift worker, cart, lift cage and four-corner selector | Hatted worker frames share a boot baseline. The tray is a side trapezoid with a pair of wheel hubs. The lift has evenly spaced bars with bright top and bottom rails. Four open corners leave the selected cell visible. |
| Abyssal Engine machinery and miners | Copper boiler bands, amber machinery, blue-black air and warm helmet highlights. Violet highlights mark the deepest ore. Gear sprites preserve side profiles. |
| Quarantine Line lamps, cannon and coral threats | Small amber lantern, rigid pedestal cannon and jointed fungus in coral. Two frames for each of fungus, vine and ooze use different silhouettes. Mint vine and icy ooze also mark their type by hue. |
| Night Shift mint colony | The vine and low ooze carry the glowing colony's branching silhouette and bright rim. Deep seams and exposed violet crystal show the surrounding rock. |

The trace preserves individual source silhouettes on a new pixel grid. Each row was redrawn for the target cell to keep rails, foot anchors, shaft bars, near-black air and one-pixel features aligned. The playable mine assembles reusable cells and separate sprites. The motif contact sheet remains reference evidence.

## Editable sources

- [Terrain and fixed machinery](terrain.txt)
- [Sprites](sprites.txt), including mirrored and alternate frames
- [HUD icons and facility marks](hud.txt) and [binary ledger glyphs](glyphs.txt)
- [RGB555 palettes](palettes.txt)

Each tile block contains eight rows of eight indices from 0 to 3. OBJ index 0 is transparent. The terrain and HUD palettes share the same air color at index 0, so metalwork, rock openings, machinery signs and HUD glyphs join cleanly. The selection palette uses a warm background at index 0 for a continuous highlight under the text. Glyph sources use 1-bit foreground and background and are packed into tile indices 3 and 0. The moving lift clears the background shaft boundaries. Cart wheels and the two lower rail pixels use consistent anchors.

## Export and visual evidence

Run the conversion from the project root with Python 3 and Pillow.

```sh
python3 mine/tools/art/reference_crops.py
python3 mine/tools/art/export.py
python3 mine/tools/art/export.py --check
python3 mine/tools/art/capture.py mine/assets/review
```

The exporter verifies the tile ID order and symbol counts against the [runtime ABI](../src/art_assets.h), validates palette entries and index bounds, round-trips every tile through the low and high bitplanes, and produces the [background atlas](bg-atlas.png), [transparent object atlas](obj-atlas.png), [labelled contact sheet](art-contact-sheet.png) and [GBDK data source](../src/art_assets.c). `--check` compares the output byte for byte against the checked asset files.

The data use **128 background tiles**, including **50 ledger glyphs**, and **42 object tiles**. The tile payload is **2,720 bytes**. The current renderer uses the 128 nonnegative signed BG indices and the separate OBJ slot range. Its 8 background and 6 object palettes occupy 112 bytes of RGB555 data. At runtime, the renderer caps 8 × 8 objects at 10 entries per scanline. The [art fixture](../tests/art/capture.c) stages surface freight, an excavated gallery, a threat scene, a deliberately crowded threat row and a site palette. It checks and composites the tile RAM, palettes and OAM entries supplied by the production renderer to the host adapter. It uses direct RGB555 expansion for visual review.


| Host capture | What to inspect | Peak OAM entries on one scanline |
| --- | --- | ---: |
| [Surface](review/surface.png) | Works windows, engine, headframe and crane in profile | 5 |
| [Active gallery](review/active-gallery.png) | Lit rail and hanging lamps on the east side, unlit floor and dig face to the west | 3 |
| [Threatened depth](review/threatened-depth.png) | Turret, vine, fungus and ooze below an upper seam still in solid rock | 8 |
| [Crowded scanline](review/crowded-scanline.png) | Cursor, threats, freight and defences share a gallery | 10 |
| [Site palette](review/site-palette.png) | Focus bar, quoted orders and the marked dig face visible above the panel | 3 |

The [2× review sheet](review/native-art-review.png) makes fixture trim and adjacent palettes easier to inspect. The individual PNGs are 160 × 144.
