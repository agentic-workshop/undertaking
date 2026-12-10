# Inspect a running mine

From the project root, use Python 3 and a C99 host compiler. Set `HOST_CC` to
choose a compiler. The capture runs the production game, world, simulation, UI,
renderer and HAL with the same fake GBDK boundary as the host tests.

```sh
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 250 \
  --json /tmp/mine-state.json --graph /tmp/mine-state.md
```

Use `--tick` for the first frame that reaches a simulation tick. Use `--frame`
for a specific frame, including a point when a menu holds the simulation.
Frame zero is the end of boot. The inspector seeds the initial mine via the
production simulator initializer, then runs each frame through `game_frame`.
The JSON goes to standard output if you omit `--json`.

`--input FRAME:BUTTON[+BUTTON][:FRAMES]` holds one or more buttons for one frame
by default. The first input frame is 1. Unspecified frames release all
buttons. Insert a release frame between separate presses of the same button.
The supported buttons are `RIGHT`, `LEFT`, `UP`, `DOWN`, `A`, `B`, `SELECT` and
`START`. For example, this opens the seed editor on frame 3.

```sh
python3 mine/tools/inspect/snapshot.py --seed 0xbeef --frame 4 \
  --input 1:START --input 2:DOWN --input 3:A --graph /tmp/mine-seed-editor.md
```

Each instance has a symbolic machine and state ID from [fsm.def](../../src/fsm.def),
the runtime state number, and relevant fields. Keys identify a role or site
within a mine session. `cart:8` identifies the level at world row 8,
`drill:7,8` identifies a drill at world column 7 and row 8, and `threat:0`
identifies a reusable threat slot. The snapshot also records the effective
seed, capture frame, simulation tick, session ordinal, raw game session counter,
shaft bottom, landing availability, and the input schedule. The UI record
includes the selected order kind and price, light and lamp status, and whether
the cursor is at a shaft or tunnel frontier. The seed and session can change
through a confirmed restart. Game codes in context fields use [sim.h](../../src/sim.h),
[world.h](../../src/world.h) and the owning production module. Cart and
threat target indexes refer to equipment slots where applicable.

The `panel` instance reports the reveal phase committed at VBlank and its
left, top, width and height in screen pixels. All four bounds are zero when
hidden. The requested menu row count comes from the current UI state. It can
change one frame before the committed phase. For example, the press frame can
already report a contextual menu request while the panel remains hidden.
The viewport instance includes the requested and VBlank-committed scroll
offsets in tile rows. The fixed two-row HUD remains visible at WX 7 and WY 128.

Construction runs within one frame, so the graph marks its last observed
result as history. The existing host trace hook supplies its transition,
source state and result. The inspector also records the build kind, quote, and
pre-order cash, project spending and shaft bottom at that transition. A confirmed
restart starts a new construction history.
The JSON reports `null` when the current session has no completed attempt.

The [state machine reference](../../../references/mine-panels-state-machine.md)
explains tick order, cross-machine links and transition guards. See the
[panel snapshots](../../../acceptance/mine-panels/model-snapshots/README.md)
for captured reveal and cancellation frames.
