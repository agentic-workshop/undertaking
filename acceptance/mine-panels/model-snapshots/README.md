# Menu panel runtime snapshots

The host inspector ran the production game and renderer with the fake GBDK
boundary. Each replay used seed `0x51a7` at the shaft head (10, 4). By frame
3750, the lift at (10, 8) held 6 ore and was returning. Opening or cancelling
either menu preserved its state, load and timer at tick 250. The window registers
stayed at WX 7 and WY 128 for the HUD, and the camera stayed at row zero.

| Frame | Input path | Committed phase | Bounds in pixels (left, top, width, height) | Snapshot |
| --- | --- | --- | --- | --- |
| 3750 | Field | Hidden | (0, 0, 0, 0) | [JSON](field.json) |
| 3751 | Press A | Hidden | (0, 0, 0, 0) | [JSON](context-requested.json) |
| 3752 | A reveal | Seed | (64, 64, 32, 16) | [JSON](context-seed.json) |
| 3754 | A reveal | Unfold | (40, 56, 80, 32) | [JSON](context-unfold.json) |
| 3756 | A reveal | Expand | (24, 48, 112, 48) | [JSON](context-expand.json) |
| 3758 | A reveal | Open | (8, 40, 144, 64) | [JSON](context-open.json) · [Graph](context-open.md) |
| 3753 | B during seed phase | Hidden | (0, 0, 0, 0) | [JSON](context-abort.json) |
| 3760 | B after settling | Hidden | (0, 0, 0, 0) | [JSON](context-close.json) |
| 3758 | Select reveal | Open | (8, 40, 144, 64) | [JSON](dispatch-open.json) |
| 3761 | Select after settling | Hidden | (0, 0, 0, 0) | [JSON](dispatch-close.json) |

The UI requested the contextual menu on frame 3751. Its first bounds reached
the VBlank boundary on frame 3752 and its full bounds on frame 3758. Both B
replays and the second Select press returned to the field and released the
simulation without charging an order. Repeating all ten captures reproduced
the JSON and graph exports byte for byte. A separate capture verified that
closing the reveal let the simulation reach tick 251 on frame 3767. The B press
returned to the field on frame 3752, and the simulation counted from frame 3753.
The historical Mine Works order confirmation, cancellation and commit replayed
with the same outcomes. The first sale still settled at tick 109, one game
frame later at 1640.

The final replay used the source that built cartridge `91df14a710e34021`.
The runtime, fake GBDK and inspector source hashes were stable across the replay.

Run these commands from the project root to reproduce the snapshots.

```sh
snapshot_dir=acceptance/mine-panels/model-snapshots
snapshot() {
  name=$1
  shift
  python3 mine/tools/inspect/snapshot.py --seed 0x51a7 \
    --json "$snapshot_dir/$name.json" "$@"
}

snapshot field --tick 250
snapshot context-requested --frame 3751 --input 3751:A
snapshot context-seed --frame 3752 --input 3751:A
snapshot context-unfold --frame 3754 --input 3751:A
snapshot context-expand --frame 3756 --input 3751:A
snapshot context-open --frame 3758 --input 3751:A --graph "$snapshot_dir/context-open.md"
snapshot context-abort --frame 3753 --input 3751:A --input 3752:B
snapshot context-close --frame 3760 --input 3751:A --input 3759:B
snapshot dispatch-open --frame 3758 --input 3751:SELECT
snapshot dispatch-close --frame 3761 --input 3751:SELECT --input 3760:SELECT
```

The [inspector guide](../../../mine/tools/inspect/README.md) describes the
capture boundary and state fields.
