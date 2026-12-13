# The Reach on the Game Boy pad

`maps.py` starts three new deeds on seed `51A7` using PyBoy. It reads cartridge
symbols for assertions and timing. Only controller events change the game.
It also checks the office permutation for all 65,536 seeds against the
address digest from the C model.

## Reproduce

From the repository root, with the campaign toolchain and the PyBoy, Pillow
and NumPy packages installed in the selected interpreter, run

```sh
make -C mine campaign-player
cd mine
python3 -B campaign/qualify.py maps passages
```

The map report and unscaled 160 × 144 captures are under
`build/campaign/playtest/maps/`. The passage report is in the adjacent
`passages/` folder. `make -C mine campaign-qualify` from the repository root
adds the host simulations, campaign endings, signed loan transfers, all
other controller routes and the offline Chromium player checks.

## What the traces prove

* **Walks** visits all 221 regional hexes and all 143 town addresses in each
  view. It checks every edge for wraparound, compares the visible cursor
  pixels to the selected location and reads back the address and four rows
  of lettering from each LCD. It opens all 20 station cards and all nine offices. Both
  views exercise an unsigned railway proposal, its second endpoint, a nested
  House visit and cancellation. All journal bytes except the map cursor
  must stay unchanged throughout a walk or quote.
* **Zoom** changes both maps in each direction with A+B. Every displayed
  frame must show the old view, the House seal or the new view in that
  order. The test reconstructs the full loading screen from the seal's
  eight two-bit tiles and palette.
* **Held** keeps Left down through the western edge and holds A+B beyond
  a complete redraw. It releases the contacts separately in both orders
  and checks that a fresh A opens the selected address. Pad records are
  `[frame, button]` pairs. A third value gives the hold duration in frames
  when it differs from the default four.

The offline player repeats the held inputs and checks the same map views
against the cartridge captures. Separate trials use keyboard events,
two simultaneous touch contacts and a simulated standard gamepad.

Chromium also replays the rail, neighbourhood, frontier and guided routes
on fresh browser profiles. Each return visit reopens the same profile.
Every selected LCD frame must match the native capture at its recorded
frame number in RGB555. The checks compare the signed payload and 13-byte
header in every written slot. Unused SRAM can power up differently in each
emulator. The separate v4 import test starts both cores with the same
deed and compares all 8,192 bytes after the next signature.

These are emulator checks. Physical button feel and cartridge timing still
need a Chromatic hardware pass.
