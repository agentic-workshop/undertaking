# Native menu art review

The [2× review sheet](native-art-review.png) shows the field, the lift actions opened with A, the Mine Office opened with Select, and shaft-tip orders. Each quadrant is an unfiltered nearest-neighbour enlargement of a 160 × 144 PyBoy framebuffer from the [matched ROM and controller replay](../animation/native-replay.json). The [opening animation](../animation/opening-contact-sheet.png) shows the intermediate frames.

The ROM SHA-256 is `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301`. The symbol file SHA-256 is `92692d0260d8f32ffbabf3a22ae08a6147baba40557c47d4c64f18cb7a4115f0`.

| Position in the sheet | Native framebuffer |
| --- | --- |
| Upper left | [Field](../animation/a-00.png) |
| Upper right | [Lift actions](../animation/a-11.png) |
| Lower left | [Mine Office](../animation/select-09.png) |
| Lower right | [Shaft-tip orders](../animation/occluded-site.png) |

The 144 × 64 pixel panel sits at the centre of the display. The frame uses four RGB555 shades on each edge, bevels at the corners and repeated stippled highlights. Brown highlights and the brass arrow mark focus. The lift example shows a denied order in copper. The mine remains visible on each side and the two-row HUD stays fixed at the foot of the display.

Each row has room for 30 characters, compared with 18 in the earlier full-width menu. The shaft-tip quote fits `SINK` and `$8` on a single 30-character row with the price aligned against the right margin. The 4-pixel advance includes a clear tracking pixel between glyphs. The field HUD uses the same 3 × 6 glyphs and row spacing beside its original meter icons.

The [native verification](../animation/animation-results.json) reconstructs 5,760 menu text pixels and 1,856 HUD text pixels from the cartridge's live VRAM tiles and palette for each opening and compares them to the LCD framebuffer. It decodes the HUD and both menus against the same glyph table. The runnable [animation replay](../../../mine/tools/replay/animation.py) performs those checks. The [editable sources and host capture commands](../../../mine/assets/README.md) document the tile and font export.
