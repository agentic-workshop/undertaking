# Native panel opening and compact type

PyBoy recorded consecutive 160 × 144 RGB LCD frames from ROM `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301` with linker symbols `92692d0260d8f32ffbabf3a22ae08a6147baba40557c47d4c64f18cb7a4115f0`. A selected the lift's local actions and Select opened the Mine Office at the same site.

| Opening | First pixels | First full frame |
| --- | ---: | ---: |
| Surface A | 3 LCD frames | 11 LCD frames |
| Surface Select | 3 LCD frames | 9 LCD frames |
| A with 24 machines, three threats and loaded freight | 3 LCD frames | 11 LCD frames |

The opening showed 32 × 16, 80 × 32, 112 × 48 and 144 × 64 pixel rectangles centred on (80, 72). Each visible phase had exact bounds and a consistent framebuffer through the next phase. The mine and both fixed HUD rows stayed pixel-identical outside each rectangle.

Both main panels use a four-pixel character advance and a 30-character text area. The replay checked 5,760 actual text-area pixels, 1,856 HUD text pixels and the focus marker against the live CGB tiles and palettes on each path. It decoded repeated letters and digits in the menu and both HUD rows against the same linked glyph data. The settled PNGs show textured brass on all four edges, the focus marker, an unavailable-order reason and the right-aligned $26 quote.

The lift inspection submenu changed the visible content while the frame stayed open. B during the smallest visible stage restored the exact field framebuffer in three LCD frames. Opening and cancelling preserved the mine, equipment, ore and accounts. At the depth-8 shaft tip the panel covers the reticle and identifies the site as `SHAFT TIP        X 10 DEPTH 8`. Closing restores the reticle.

[2× nearest-neighbour opening sheet](opening-contact-sheet.png) · [Measurements and native frame links](animation-results.json) · [Fixed-input cold-boot verification of 33 frames and three state checkpoints](independent-input-verification.json)

A second complete cold run reproduced all 32 generated integration artifacts and all 39 generated animation artifacts byte for byte.
