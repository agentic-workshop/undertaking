# ONO-188 · Paint the deep rocks and light rare seams

House of Hours uses six geology cuts at both lenses. Hard rock has compression bands, caverns have a dark opening and broken flowstone, and coal has black facets. Water carries a moving horizontal reflection. A bright edge moves along the copper fracture and across the foxfire crown. The 8px cuts and the 24px drawings share silhouettes and palette ramps. [Native atlas contact sheet](lenses.png) · [Timed animation sample](shimmer.gif)

## Renderer and world checks

[check.sh](check.sh) builds the production art and host fixtures in temporary storage. It needs Node, a C99 compiler and Pillow in the Python environment selected with `STRATA_PYTHON`.

- Decoding the generated palette-indexed assets reproduced all 12 authored figures pixel for pixel. Their 60 unique detail patterns fit in the integrated Hours atlas of 1,978 of 2,016 patterns. Every animated detail frame changes one of the nine hardware tiles in a cell.
- The overview loaded six background roles and uploaded at most two 16-byte patterns per tick. The detail ring-buffer fixture queued only one or two hardware tiles per animation step, preserved the visible map before the display latch, panned out and back, rebuilt the detail lens, and queued no further foxfire changes once that cell was exhausted. [Detail map fixture capture](detail-field.png)
- On 512 seeded claims the host fixtures observed 4,378 hard rock cells, 4,512 cavern cells, 1,536 coal cells, 7,026 water cells, 1,250 cleavable copper cells and 942 foxfire cells. Mounted lamps kept their art. Production ore extraction preserved the glint at partial stock and revised its row when stock emptied, removing the rare seam from both lenses.
- The native `stone.o` uses 895 ROM bytes and zero static WRAM. Moving geology uses zero OAM entries. The v6 exporter produced byte-identical output before and after the Hours additions.

## Linked cartridge replay

[replay.py](replay.py) drives the paired native lenses in PyBoy. Select `UNDERTAKING_HOURS=1` and pass the v7 ROM with its matching `.noi` and a capture directory, for example:

```sh
UNDERTAKING_HOURS=1 python3 -B acceptance/undertaking-hours/strata/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/ono188-replay
```

Candidate `9487d057` was observed in PyBoy on deed `51A7`. The route used an $800 funding fixture and 11 paid shaft orders to depth 52. Both lenses showed every terrain type and all phases of water and rare ore with the reticle on an adjacent cell. Foxfire remained in phase on return from panning off the seam. [Observed 1x water](emulator/water-1x-2.png) · [Observed 3x cavern](emulator/cavern-3x-0.png) · [Observed 3x foxfire pulse](emulator/foxfire-3x-2.png)

The pad orders opened, lit and railed the drift, purchased a heavy drill and moved the paid hand onto it. The finishing fixture supplied the drill unlock, one unit of remaining ore and a primed boiler. The production drill took that unit and credited the ore counter from 12 to 13. Both lenses then displayed the bare rock through nine successive sampled ticks. The replay reads active tile pixels from CGB VRAM and retains the LCD output. Physical hardware was outside this replay. [Depleted seam at 1x](emulator/depleted-1x.png) · [Depleted seam at 3x](emulator/depleted-3x.png) · [ROM hash, tile readbacks and pad tape](emulator/replay.json)
