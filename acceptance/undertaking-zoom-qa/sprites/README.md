# Mixed sprite sizes on the flashed Undertaking ROM

**Reproduced in PyBoy 2.7.0 through the cartridge pad.** The 3× field shows compact and enlarged gameplay sprites together, including at the start of an ordinary shift. The enlarged sprites can retain visibly separate compact artwork inside their larger outline. The ROM SHA-256 matches the Player 01 flash receipt and the ONO-046 archive. [Flash receipt](../../undertaking-zoom/hardware/player-01-flash.json) · [LCD and OAM replay data](sprite-qa.json)

![The lift and worker through three LCD phases, with both authored stamps for comparison](shaft-sprite-comparison.png)

At the first working gallery, select shaft site (10, 8) and release the pad. These three 160 × 144 LCD frames all use camera (168, 88), simulation tick 4 and the same selected site. Coordinates and bounds below are native pixels. A hybrid preserves the compact stamp and adds selected tiles from the authored full stamp.

| LCD frame | Renderer subframe | Lift cage | Crane worker | Starter drill |
| --- | --- | --- | --- | --- |
| [227](shaft-same-tick-compact.png) | Fresh base | Compact | Compact | Compact |
| [229](shaft-same-tick-simultaneous.png) | 7 | Hybrid | Compact | Compact |
| [233](shaft-same-tick-hybrid.png) | 11 | Hybrid | Hybrid | Compact |

In frame 229 the cage's compact and fringe tiles contribute **34 of 34** and **140 of 140** matching LCD ink pixels. The compact contains **32** pixels whose color or opacity differs from the authored full cage at the same coordinates. The frame matches **142 of 192** authored full-stamp ink pixels. For example, position (83, 10) shows the compact ink in RGB (184, 136, 80), while (88, 24) shows the added fringe in the same color. One OAM entry at slot 4 supplies the compact. Seven later entries at slots 7–13 supply the fringe. The worker in the same LCD frame is still a single 8 × 8 entry. In frame 233 the worker retains all 30 compact ink pixels, including 19 whose color or opacity differs from the full stamp, and adds 52 matching fringe pixels. Only **63 of 107** authored full worker ink pixels match. The top of the full worker and the original compact worker appear together in the crop.

The effect recurs with no pad input. At tick 5 the compulsory compact base first appears on LCD frame 239. Idle subframes 3, 7 and 11 add the cage, worker and drill fringes at LCD frames 241, 245 and 249. The camera and site hold throughout. The compact base returns at LCD frame 255 on tick 6. These LCD frame numbers reflect this replay, including the visible-frame delay after a renderer call.

## Scope observed

| Route | LCD samples | Frames with both forms | Observed sprite behaviour |
| --- | ---: | ---: | --- |
| Opening surface | 45 | 13 | Empty cage and crane worker change size at different times. [Native frame](surface-simultaneous.png) |
| First gallery | 56 | 34 | Empty cage, crane worker and starter drill can all become hybrid in sequence. [Native frame](shaft-hybrid.png) |
| Deep paid workload | 90 | 80 | Ooze, loaded armoured cage and loaded cart expand in priority order. The two visible heavy drills and the turret stay compact across all 90 frames. [Native frame](deep-simultaneous.png) |
| Upper paid workload | 75 | 36 | Vine, fungus and loaded cart can change between compact and hybrid. The cage does so when it enters the field. [Native frame](upper-simultaneous.png) |

The effect occurs with headroom. Frame 229 uses 14 OAM entries with a peak of four per field scanline. Deep frame 38609 uses 29 entries and peaks at six per field scanline while the empty cart, turret and both heavy drills are still compact. The table covers the roles reached by these pad routes. Atmosphere, projectiles, and the cursor have their own rendering treatment and are outside the sprite comparison.

## Cause and qualification gap

Each fresh detail scene submits the atlas's separately authored single-tile compact for eligible objects and resets the expansion index. Idle rendering attempts one expansion per eligible subframe in object submission order. Expansion preserves the compact tile and excludes every full-stamp 8 × 8 tile whose rectangle overlaps it, including ink outside the overlap. Roles handed to this path late in the order can miss every expansion pass before the next tick. Both sizes are detail-view assets verified against the flashed ROM's linked tables and pattern bytes. [Compact selection](../../../mine/src/zoom_render.c#L651) · [Overlap rejection](../../../mine/src/zoom_render.c#L624) · [Expansion loop](../../../mine/src/zoom_render.c#L740) · [Fresh-scene order](../../../mine/src/render.c#L1093) · [Idle schedule](../../../mine/src/render.c#L1194)

ONO-046 captured isolated settled views, checked role anchors and visibility, and measured OAM budgets. The threat-view acceptance script requires the three logical threat anchors across two views. It does not assert a role's native footprint or fidelity across consecutive LCD frames. The archived LCD frame 38589 matches 0 of 70 submitted ooze fringe ink pixels. Archived frame 38709 matches 0 of 79 submitted vine fringe ink pixels. In the re-run of the same deep setup, LCD frame 38590 shows all 70 ooze fringe pixels. The renderer can publish fresh OAM at the end of a PyBoy tick after the image for that tick was drawn, so joining frame-end OAM to that image can report the wrong sprite representation. [Previous capture script](../../undertaking-zoom/qualification/native/visual/capture-threats.py) · [Previous threat manifest](../../undertaking-zoom/qualification/native/visual/threat-views.json) · [Pixel matcher](../../../mine/tools/replay/zoom_stress.py#L362)

## Replay

Run from the repository root with a Python interpreter that has PyBoy and Pillow installed.

```sh
python acceptance/undertaking-zoom-qa/sprites/replay-sprites.py --out /tmp/undertaking-sprite-qa
```

The opening route is New Game, Select → Up → Down → A, then move the reticle to (10, 8). The script counts idle LCD frames to reproduce the exact phase. The paid route repeats the legal ONO-046 orders and records the button history in the JSON. The script verifies the archived ROM, symbols and source bundle by SHA-256, so later working-tree changes do not alter the replay. It reads OAM and VRAM before advancing the LCD, matches OAM bytes to the renderer's published slots and atlas role, and stores the native captures, hashes, compact and fringe pixel witnesses, renderer subframes and pad trace. The comparisons use public controls and read-only game-state inspection. Physical Chromatic observations remain separate from this emulator replay.
