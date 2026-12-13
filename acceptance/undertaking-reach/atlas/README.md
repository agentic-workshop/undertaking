# The regional survey

Use the pad to cross the Reach. The upper rule shows the row and column,
the number of railways and the **A+B** lens control. A+B keeps the cursor
and the origin of an unsigned line. **B** on the map cancels a proposal.

| Mark | Meaning |
| --- | --- |
| Copper rails | Commissioned track |
| Turquoise ring on the whole chart | A station at which a train stops |
| Open square on a line | Trains pass this station without stopping |
| Little bar under a flag in the close view | The site has a rail stop |
| Dotted cyan line | A proposed connection over open country |
| Cyan over existing track | The quoted path shares track already drawn |
| Cross beside the line count | The selected direct line can be lifted |

After you pick an origin, its direct stops retain their bright rings. Once
you point at a destination the rest of the network recedes into slate.
Two tracks crossing in the field cannot exchange passengers.

## Reproduce the host check

From the repository root, with Node.js and Clang on the path, run

```sh
make -C mine build/campaign/atlas-test HOST_CC=clang
mine/build/campaign/atlas-test
```

`campaign-host` runs the same check. It links both rendering banks and
the campaign model to a small host display. Across 80 seeds it visits
each hex in both directions in both lenses and checks every ordered pair
of stations. It compares the overlapping tiles after each pan, verifies
reported faults and ownership flags, tracks palette and object limits,
and reads the two bitplanes of the preview tiles along the quoted path.
The busiest fixture commissions all 190 lines.

## Check the frame between two positions

After building the cartridge, use the Python environment with PyBoy,
Pillow and NumPy to run the optional frame check.

```sh
make -C mine campaign
python3 -B acceptance/undertaking-reach/atlas/pans.py
```

The replay follows the perimeter, sweeps the region, commissions a line
and sweeps both views with a proposal open. Across 716 moves it checks
that the map and the address above it change in a single frame. It
excludes the pulsing cursor and the train from the comparison. The
four lines of text below the chart update separately. The report and
any failing frames go to `mine/build/campaign/playtest/pans/`.

See the [map replays](../replays/README.md) for cursor and text checks
and the [network replay](../rail/README.md) for all 190 railways.
