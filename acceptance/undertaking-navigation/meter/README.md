# Native till and expense rail

The till uses cash held at the active pit. Its expense mark comes from field debt plus one payroll for the posted crew. A shortfall paints the digits red. Covering the bill with up to five dollars to spare paints them orange. Six or more dollars above expenses restores the yellow digits.

In detail, the eight-pixel edge uses a 32-pixel Window strip. The brass fill rises from the foot and a longer cream crossbar marks expenses. A larger bill steps up the amount represented by each pixel. Cash beyond the current range fills the rail to its stop. The detail strip uses Window rows after the three dial rows and consumes no OAM. In overview, the miniature rail shares the till's alert cell with the debt exclamation.

Run the native replay from the repository root against the linked ROM and its matching `.noi`.

```sh
python3 -B acceptance/undertaking-navigation/meter/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /tmp/undertaking-meter
```

The replay enters the mine through ordinary controller input, switches lenses, pans the detail lens and scrolls the overview. Test fixtures change only cash, debt and the active payroll cache at a settled frame. The next live pit tick renders each case through the normal HUD path. Native assertions cover the numeric glyphs, fill, expense line, warning, both positions of the detail rail, retained HUD scanlines and switch times. `observations.json` records the ROM hash and hashes of the unmodified LCD screenshots.

The [isolated build record](isolated/qualification.json) includes the payroll fixtures, representative LCD frames, and matched camera runs across 124 ticks on the private Hours build. It records 20/15 LCD frames to enter and leave detail and a worst pan of 5/7 frames in overview/detail. Run the same probes on the integrated menu cartridge for release evidence.
