# Native Victorian mine art

The **UNDERTAKING** opening has its own [reference study and native atlas notes](../../references/undertaking/title-study.md). The study used three actual LCD captures. The cartridge pairs its skyline and shale with a hand-drawn shaft alphabet and controller-selectable plaques.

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
- [Seeded terrain](enrichment-terrain.txt), [mineral patterns](minerals.txt), and [shared track patterns](enrichment-rails.txt)
- [Sprites](sprites.txt), including mirrored and alternate frames, [ambient motion](enrichment-sprites.txt), and [defence phases](defence.txt)
- [HUD icons and facility marks](hud.txt). The [original ledger glyphs](glyphs.txt) remain available as editable source.
- [Brass panel frame](panel.txt) and [compact panel font](panel-font.txt)
- [RGB555 palettes](palettes.txt)

Each tile block contains eight rows of eight indices from 0 to 3. OBJ index 0 is transparent. The terrain and HUD palettes share the same air color at index 0, so metalwork, rock openings, machinery signs and HUD glyphs join cleanly. The selection palette uses a warm background at index 0 for a continuous highlight under the text. The compact font drives current HUD and panel text. Cart wheels and the two lower rail pixels use consistent anchors.

## Export and visual evidence

Run the conversion from the project root with Python 3 and Pillow.

```sh
python3 mine/tools/art/reference_crops.py
python3 mine/tools/art/export.py
python3 mine/tools/art/export.py --check
python3 mine/tools/art/capture.py mine/build/art-review
```

The exporter verifies the tile ID order and symbol counts against the [runtime ABI](../src/art_assets.h), validates palette entries and index bounds, round-trips every tile through the low and high bitplanes, and produces the [background atlas](bg-atlas.png), [transparent object atlas](obj-atlas.png), [labelled contact sheet](art-contact-sheet.png) and [GBDK data source](../src/art_assets.c). `--check` compares the output byte for byte against the checked asset files.

VRAM bank 0 contains the active field patterns at nonnegative signed BG indices and the separate OBJ slot range. The atlas exporter reports live pattern counts and packs eight BG palettes and seven OBJ palettes as RGB555. Retiring the original 50 runtime ledger glyphs made room for loam, pockets of rooted subsoil, continuous bedding and the depth-specific rock faces. The seed selects stable world-cell variations. Rook and bat silhouettes use quiet colours and consume spare OBJ entries after working equipment and threats. The [art fixture](../tests/art/capture.c) stages surface freight, an excavated gallery, a threat scene, a deliberately crowded threat row and a site palette. It checks and composites the tile RAM, palettes and OAM entries supplied by the production renderer to the host adapter. It uses direct RGB555 expansion for visual review.

The floating menu uses seven more frame tiles in CGB VRAM bank 1. Reflected corners and rails join into a single beveled brass edge, with rubbed highlights, inset shadows and rivets. An arrow identifies the focused row and a brass thumb identifies scroll position where needed. The border and focus palette uses warm shadow, two brass tones and ivory.

The menus and the HUD share a compact font with 95 original glyphs covering printable ASCII. Each glyph uses three stroke columns, one tracking column and six authored scanlines. Six scanlines leave room for lowercase descenders. The renderer pairs glyphs in the standard 8 × 8 tile and uses the same bank as the frame. A 144-pixel panel holds 30 characters per row with a dedicated marker column and two frame tiles. The former layout held 18 characters per row in 160 pixels. The font and frame contribute 570 and 112 bytes of source-derived ROM data, respectively.

The field HUD uses two rows of four 40 × 8-pixel brass gauges. The top row shows the till, extracted ore, crew and threats. The bottom row shows steam supply/demand, remaining fuel, cursor depth and truck cargo/capacity. The till and extracted ore fit their full five-digit range. Values omit leading zeros and retain a single zero for an empty gauge. A copper exclamation next to the till signals debt. Another next to the skull signals active threats.

The exporter frames eight icons for the HUD from the same unframed art used in the field guide. The live font tiles join the authored rails and end caps. Eight framed icons and 21 dynamic text tiles occupy bank 1 signed indices 128 through 156.


| Host capture | What to inspect | Peak OAM entries on one scanline |
| --- | --- | ---: |
| [Surface](review/surface.png) | Works windows, engine, headframe and crane in profile | 5 |
| [Active gallery](review/active-gallery.png) | Lit rail and hanging lamps on the east side, unlit floor and dig face to the west | 3 |
| [Threatened depth](review/threatened-depth.png) | Turret, vine, fungus and ooze below an upper seam still in solid rock | 8 |
| [Crowded scanline](review/crowded-scanline.png) | Cursor, threats, freight and defences share a gallery | 10 |
| [Site palette](review/site-palette.png) | Earlier focus bar and quoted orders at the marked dig face | 3 |

The archived [2× review sheet](review/native-art-review.png) makes fixture trim and adjacent palettes easier to inspect. The individual PNGs are 160 × 144. Fresh art fixtures use the current presentation.
