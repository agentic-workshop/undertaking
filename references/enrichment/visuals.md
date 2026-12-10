# Procedural visual vocabulary

ONO-021 defines the art direction carried by ONO-022. The [approved native motifs](../../mine/assets/reference-motifs.png) establish a flat side elevation with thin horizontal rails, vertical cage guides, a cutaway through the soil, and crisp working machinery against dark air. The [surface](../../mine/assets/review/surface.png), [active gallery](../../mine/assets/review/active-gallery.png), and [threatened depth](../../mine/assets/review/threatened-depth.png) fixtures show where fine detail can sit without obscuring a control, deposit, or actor. Each hardware tile measures 8 × 8 pixels. Review both the full 160 × 144 image and a nearest-neighbour enlargement.

## Material and movement

| Family | Editable cartridge patterns | Composition and reading order |
| --- | --- | --- |
| Surface loam | `SOIL_A`, `SOIL_B` | Alternating sod and cut earth share a horizontal top profile. Small roots and pebbles descend from that profile. The brass industrial profile gives way to a quieter earth tone beneath machinery. |
| Subsoil | `SUBSOIL_A`, `SUBSOIL_B` | Sparse roots and larger gravel clusters bridge the loam and first stone bed. Both variants retain a solid base, so their varied gaps still read as material. |
| Bedding | `BEDDING_A` through `BEDDING_D` | Four connected tiles step from an upper to a lower edge and back across a four-column course. Rendered bedding recurs at a seed-offset depth within each band. Adjacent stone supports the contour with broad tone clusters. |
| Rock and gallery edge | Existing `ROCK_A` through `ROCK_D`, `ROCK_CAP_A/B`, `ROCK_SOFT`, `ROCK_BEDROCK` | Ordinary stone varies between split faces and compact grain. Exposed cap, frontier and bedrock retain distinct shapes. The shale, slate, iron and violet depth palettes maintain a value break with open air. Geological highlights use shade 2 sparingly and leave the brightest highlights to ore and interaction cues. |
| Working mine | Existing rails, floors, shaft, lamp, skyline, buildings and freight sprites | A line of floor pixels anchors carts and machines. Lit galleries warm infrastructure and raise its contrast. The chimney, headframe, crane and works retain orthogonal silhouettes and hand-placed positions. |
| Ore and HUD | Existing ore, icons, compact font and panel | The render path retains deposit and lighting priority above rock. The foreground cursor, lit ore, loaded carriers and threats keep their contrast and draw priority. HUD text and the panel use the compact cartridge font. |
| Chimney plume | `PLUME0`, `PLUME1`, `PLUME2` | A narrow wisp, curled head and broken billow read rising above the boiler's chimney. Frames share the outlet alignment and stay within one 8 × 8 cell. Steam is visible during a powered tick. |
| Surface rook | `ROOK0`, `ROOK1` | Raised and lowered wings share a body anchor. Small dark wings in open sky beyond the crane convey scale and weather. The seed influences the starting phase of the wingbeat and its position among open sky cells. |
| Gallery bat | `BAT0`, `BAT1` | Pointed wings and a low-hanging body use a quiet outline tucked into open headroom above machinery. The seed places the bat in starter-gallery headroom. The bat has two silhouette frames and uses a muted OBJ palette. |
| Hostile creatures | Existing right/left fungus, vine and ooze pattern pairs | Fungus has a cap and splayed legs, vine has a branching tip and rooted foot, and ooze has a wide low base. Animate cap and leg offsets, tip curl, and the breathing ooze rim around a consistent contact row. The hostile coral, mint and ice palettes separate them from decorative movement. |

Environmental additions live in `mine/assets/enrichment-terrain.txt` and `mine/assets/enrichment-sprites.txt`. Amend existing rock and hostile patterns in `mine/assets/terrain.txt` and `mine/assets/sprites.txt` to retain their runtime IDs. The indexed sources and palette text remain editable. The exporter checks 2bpp packing and ABI order and regenerates the labelled contact sheet and sprite/background atlases.

## Palette assignments

Loam uses the existing BRASS palette with no shade 3. Subsoil uses SHALE. Bedding patterns default to SHALE and use the existing depth palette for their actual row, as do the main rock fills. The outline, cracks, and rock face use indices 0, 1, and 2. Warm foreground highlights, ore and selection retain their existing palettes. The rook, bat and plume share a seventh OBJ palette named SOOT. Its RGB555 triples are transparent `0,0,0`, dark coal `8,9,12`, blue-grey `14,16,19`, and warm steam `22,22,21`. The rook and bat use the middle shades. The plume may use all three opaque shades.

## Seed and visual scope

Let `ink` be the XOR of the low and high bytes of the 16-bit seed. Start a row at `phase = 5y + ink` and add 13 for each column in unsigned eight-bit arithmetic. Fold the phase with `phase >> 3`, `x >> 1` and `y >> 1`. The low bits of that result choose ordinary stone and soil patterns and optional local mirroring. Let `course` be the sum of both seed bytes. At depths where `(y + course + floor(y / 16)) & 7` is zero, choose the continuous bedding tile `(x + course + floor(y / 16)) & 3`. The other values remain a baseline lithology for that depth. Bedding has a fixed course direction and matching tile edges. Caching, rendering order and camera movement leave a cell's material choice stable. The stable skyline keeps the exposed chimney and works silhouette familiar across shifts. Repainting cached seeded rows on a new seed must also restore the shaft, excavated edges and ore from live world data. Resetting an identical seed restores the unworked visual layout.

World generation, excavation, ore amount and hazard scheduling remain authoritative for their own terrain and random draws. The visual seed never advances those streams. New material patterns apply after the existing special geology cases. Render ambient objects in air/headroom and behind the cursor, threats, freight, machines and their functional effects. Lit fixtures and panel occlusion take precedence. Derive cosmetic animation from `sim.tick` and seed phase where appropriate so a menu freezes the display and a replay reproduces each phase.

## Native budget

| Measure | Panel baseline and planned use |
| --- | --- |
| ROM | 32 KiB fixed CGB-only. The panel ROM's last occupied address is `0x79DF`, leaving 1,568 ROM bytes. Reclaim 943 bytes by retiring the 50 original BG glyph tiles (800), glyph map (51), and the unused corresponding BG and OBJ default palette bytes (50 and 42). Keep the old glyph source and prior evidence. The compact panel and HUD font stay active. |
| BG tiles | Signed positive IDs allow 128 bank-0 patterns. Start from 78 live baseline patterns after the 50-glyph retirement. Eight reserved patterns bring the plan to 86. The compact type and frame continue in CGB VRAM bank 1. |
| OBJ tiles and palettes | Baseline 42 patterns and six palettes. Seven more patterns and one ambient palette give 49 OBJ patterns and seven palettes. Authored additions use 120 tile/palette bytes for OBJ and 136 bytes for BG tile/palette data. |
| Sprites | Spend at most three OBJ entries per frame on the plume, rook and bat. The fixed limits are 40 total entries and 10 per horizontal scanline. Paint critical sprites first, then use remaining space for atmosphere. |
| WRAM and pacing | Keep the existing 32-row ring and 16-row surface cache. The baseline has 281 fixed WRAM bytes free. Verify positive margin and native viewport redraw, 6 LCD frames for visible pad response, 24 LCD frames for steady tick p95, and safe map writes. The existing panel reveal and cancellation tests must still pass. |

The baseline budget is traceable to the [linker map](../../mine/build/ono-sendai-mine.map), [runtime tile ABI](../../mine/src/art_assets.h), [renderer](../../mine/src/render.c), and [architecture](../../ARCHITECTURE.md). These are design allocations. Measure generated data, fixed memory and panel/field timing against the implemented cartridge before qualification.

## Replay examples

The [labeled design studies](visual-studies.png) compare the native-size surface fixture to provisional 8 × 8 compositions at `51A7` and `51A8`. The provisional pages stage the same surface silhouette and depth profile with shifted bedding, loam and wing cels. They omit interactive actors and HUD. ONO-022 retains exact-cartridge seed A/B/A comparisons and timing measurements.

- Cold boot seed `51A7`. Inspect the new loam on row 5, which currently uses surface floor, and the new rooted subsoil on solid cells of row 6. Inspect ordinary rock away from the shaft at rows 10–12. Compare with the [prior surface fixture](../../mine/assets/review/surface.png) for profile and separation. Scroll to the deepest row and back. Compare these source cells with their original tile and palette selections.
- Enter seed `51A8` with the pad, capture the equivalent soil and ordinary rock cells, then restart `51A7`. For each capture, hash one byte of tile ID and then one of BG attributes per tile over x0–6 at world rows 5–6 and 10–12. Both `51A7` visits reproduce the original tile-and-palette signature. `51A8` changes the signature while preserving the surface line, shaft, rail and HUD placement.
- Capture sequential ticks around the chimney, open sky and gallery headroom. The plume and critter silhouettes change within their expected footprint. A menu holds the tick and hides any sprite overlapping its panel cells. Closing the menu restores the visual field.
- Inspect the crowded, lit and threatened gallery. Cursor, lamps, haulage and hostile silhouettes remain distinct. The source fixture can deliberately fill a scanline, and the exact ROM stress replay measures the worst observed OAM, tick, input and VRAM loads. Finish with source-bound host coverage and an independent node verdict.
