# Inspect a running mine

From the project root, use Python 3 and a C99 host compiler. Set `HOST_CC` to
choose a compiler. The capture runs the production game, world, simulation, UI,
renderer and HAL with the same fake GBDK boundary as the host tests.

```sh
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 250 \
  --json /tmp/mine-state.json --graph /tmp/mine-state.md
```

Use `--tick` for the first settled frame at a simulation tick. Use `--frame`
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
within a mine session. `drill:7,8` identifies a drill at world column 7 and row 8.
`threat:0` identifies a reusable threat slot. The snapshot also records the effective
seed, capture frame, simulation tick, session ordinal, raw game session counter,
shaft bottom, landing availability, and the input schedule. The UI record
includes the selected order kind and price, light and lamp status, and whether
the cursor is at a shaft or tunnel frontier. The seed and session can change
through a confirmed restart. Game codes in context fields use [sim.h](../../src/sim.h),
[world.h](../../src/world.h) and the owning production module. Cart and
threat target indexes refer to equipment slots where applicable.

`cart:0` identifies the first reusable cart slot. `assigned` is true while
the cart owns its current gallery, and `landing_open` reads the actual
shaft-facing geometry. The idle sentinel `y=64` denotes an unassigned cart.
`defence:9,8` identifies an emplacement at column 9 and row 8. When a lock
exists, `lock_slot_plus_one` identifies the threat slot plus one. An impact
records its original `impact_x` and `impact_y`, including when the target
moves or retires later in the tick.

The accounting fields include actual cash, debt, cumulative cash flows and
discretionary `available_cash` after the protected reserve and debt check.
`ore_kind` uses the drill-pad coordinate one row above the material and keeps
the mineral identity separate from the existing `ore_tier` sale grade.
Boiler records include rated and delivered steam, coal timer, health and the
repair quote. During a steam service interruption, a boiler can still burn
coal while its delivered output is zero.

The `panel` instance reports the reveal phase committed at VBlank and its
left, top, width and height in screen pixels. All four bounds are zero when
hidden. The requested menu row count comes from the current UI state. It can
change one frame before the committed phase. For example, the press frame can
already report a contextual menu request while the panel remains hidden.
The viewport instance includes the legacy overview scroll in tile rows. The fixed two-row HUD remains visible at WX 7 and WY 128.

Construction and drill retirement occur within one frame. The graph marks
their latest observed results as history. The host trace hook supplies each
transition, source state and result. The record includes the site and kind,
quoted cost or salvage, and the cash, project spending, salvage and shaft bottom
before the order. A confirmed restart clears the history. The JSON reports
`null` when the current session has no completed attempt.

`settlement` records the last committed settlement stage and the current
surface lighting phase. `menu_lines` records the current production menu
strings. `sources_sha256` binds the capture to its exact inputs.

The `zoom` instance records the projection that reached the display. Camera X and Y are absolute projected pixels, measured from the top-left world corner. SCX and SCY are the eight-bit hardware register values and may repeat after scrolling past 256 pixels. The requested origin is measured in 8 px hardware tiles. The cursor always uses logical mine cells. The generation and tick identify which camera-and-cargo observation was displayed together. When capturing a specific frame during a transition, `settled: 0` identifies the pending state. The last displayed camera is retained alongside the current request.

To inspect a view change, run the same seed twice with the Mine Office zoom command in one input schedule. Compare the `world`, `equipment`, and freight, drill, research and threat instances at the same tick. The camera, input frame and displayed generation can legitimately differ. The [first-sale comparison](../../../acceptance/undertaking-zoom/model/first-sale/README.md) records both views at tick 109, after the truck sold six units for $30. Use the native qualification captures for LCD pixels and timing. The host inspector runs against the fake GBDK boundary.

The [state machine reference](../../../references/undertaking-zoom-state-machine.md)
explains tick order, cross-machine links and transition guards. The
[Enrichment snapshots](../../../acceptance/mine-enrichment/model-snapshots/README.md)
capture the settlement, rare surveys, salvage and defence. The
[Mine Panels snapshots](../../../acceptance/mine-panels/model-snapshots/README.md)
preserve that build's reveal and cancellation frames.
