# Project Ono Sendai architecture

## Accepted record ownership

**2026-12-10 · Accepted by JC.** Notespike owns project design, architecture, build scope and acceptance. The [local wiki](llm-wiki/wiki/index.md) owns reusable ModRetro development knowledge. This keeps the case for a technical option available across games while giving the selected solution one project record.

## Mine prototype decisions

| Decision and status | Owner and rationale | Evidence and affected work |
| --- | --- | --- |
| One side-elevation square-grid mine, pad-only oversight and increased native Victorian detail. Adopted for the prototype, 2026-12-10. | JC selected the projection, interaction, freight and economy, defence, research and visual priorities. The four studies inform the native silhouettes and palette. | [PRD](PRD.md) · [Screen studies](references/mine-screen-studies/four-studies.jpg) · ONO-003/004/009/010 |
| CGB-only unbanked GBDK C cartridge, with a shared host and cartridge runtime. Working build choice, 2026-12-10. | The implementation team chose GBDK C to control tile streaming, fixed-step simulation and cartridge fitting while compiling the same logic for host verification. The cartridge enables CGB double-speed for render and simulation work. GB Studio and a custom SM83 engine were considered. The former remains useful for authored scenes and the latter can be revisited on measured need. | [Makefile](mine/Makefile) · [HAL](mine/src/hal.c) · [Runtime research](llm-wiki/wiki/index.md) · ONO-003/010/011/012 |
| Deterministic generated strata, finite equipment and cargo, and a recoverable operating economy. Working rules and tuning, 2026-12-10. | The implementation team chose a 20 × 64 section and sized the queues for bounded memory, visible ore movement and a repeatable opening. JC owns later changes to product rules. | [World](mine/src/world.c) · [Economy](mine/src/sim.c) · ONO-003 through ONO-008 |
| Executable state model, parallel work by runtime boundary and two coverage thresholds. Adopted for the candidate, 2026-12-10. | JC requested graphable core state machines, maximum parallel implementation and at least 90% coverage with interlocking mock-driven scenarios. The coverage gate measures executable lines and branch outcomes independently. | [Feature decomposition](FEATURE_DECOMPOSITION.md) · [State graph](references/mine-works-state-machine.md) · ONO-003/011/013/014 |

## World and placement

Coordinates increase to the right and down. In the 20 × 64 section, the surface plant sits at row 4 and the shaft occupies column 10 down to its current bottom. Initial depth is 8. Only the west pilot drift at x7–9, y8 has been excavated, with a working drill, two rail cells and a lamp. The surface crane and truck remain at x11 and x16. The pilot supports early sales and gives the player time to plan.

**Geology and haulage.** The default opening seed is `0x51A7`. Two deterministic streams place deposits in the ordinary and shallower horizons. The independently chosen lower landing pairs are y20/24, 36/40 and 52/56. The first lateral cut in a band fixes the elevation of both sides of its cart route. The earlier landing saves four rows of sinking and lift travel. Its deposit baseline is twelve units lower, and its richest deep vein is farther from the shaft. Travelling to the later elevation costs steam and time but can reach a larger deposit. The player's branches and lighting determine which part of the seeded geology becomes usable.

**Spatial work.** A Sink order at the bottom or its next cell opens four shaft rows. A Tunnel order carves the selected pad and the cell directly above it. It needs an inward connection to the shaft or a cut on its chosen row. A lamp occupies an independent fixture slot, coexists with track or a machine, and lights a two-cell radius along the same side. Equipment requires open space, support and light underground. The connected, supported drill also needs the right ore grade and an inward rail path. Only a chosen and reached landing supplies a cart to its gallery.

**Quotes.** Surface equipment prices are listed below. At depth, equipment and lamp prices add one for each complete eight rows below y8. A tunnel starts at $2, adds the same depth surcharge, and adds one for each additional pair of cells beyond the first from the shaft. The first shaft extension costs $8 and each subsequent extension costs one more. All confirmed works use the quoted price at the selected coordinate. [World interface](mine/src/world.h) · [Placement rules](mine/src/placement.c) · [Construction gate](gates/MINE-WORKINGS.md)

| Equipment | Base cost | Footprint and prerequisites |
| --- | ---: | --- |
| Drill | 12 | One supported gallery cell over grade 1, with continuous rail from its shaft-facing neighbour. |
| Rail | 4 | One supported cell and contiguous access toward the shaft. The recovery drill cell at (12, 8) is reserved. |
| Boiler | 22 | One supported surface or gallery cell. Supplies the common steam pool. |
| Turret | 16 | One supported surface or gallery cell. |
| Crane | 12 | One supported surface cell immediately beside the shaft. |
| Heavy drill | 24 | Extraction. One supported gallery cell with a connected route over grades 1–3. Can replace a base drill. |
| Arc turret | 22 | Gunnery. Replaces a gallery turret and occupies a second supported cell directly away from the shaft for its capacitor. Both cells must pass validation. |
| Fast cart | 14 | Haulage. Replaces one rail with an upgraded rail segment and preserves the route. |
| Armoured lift | 26 | Armour. One upgrade marker at the surface shaft head (10, 4). The cage continues travelling the full shaft. |

Placement checks map bounds, unlocks, the shaft and truck reservations, occupancy, clear terrain, support, compatible ore and connected routes. At row 8, columns 11 and 12 are reserved for recovery rail and drill use. Travelling entities overlay the field; their positions do not reserve ground. Rails remain connected after placement and compatible upgrades. `sim_build_reason` adds machine capacity and price checks to the shared world validator. `sim_build` authorizes one construction transition, writes the whole footprint, installs or upgrades the machine record, debits the price once and refreshes route metadata. A refused order returns its reason before any mutation. [Placement implementation](mine/src/placement.c) · [Paid transaction](mine/src/sim.c)

## Fixed-step simulation and operating rules

`game_frame` waits for VBlank, samples the pad, applies press edges and D-pad repeat, handles the UI and advances the simulation every 15 eligible frame iterations. A held direction starts repeating after 14 frames and repeats every five frames. A, B, Select and Start act on press edges. Menus, confirmations, pause and seed editing freeze the frame divider. In-frame detection of a confirmed new session clears the divider and skips the simulation step on the confirmation frame. The new mine starts at tick zero and advances after 15 eligible frame iterations. Observed wall time also depends on the render workload.

`sim_tick_with_services` samples steam, freight and labour availability, increments the tick counter, then executes the stage list in [fsm.def](mine/src/fsm.def). Stage order is power allocation, drills, freight, wages, turret fire, and surviving threats followed by due wave admission. `sim_tick` supplies all services for normal play. Host scenarios can drive the same boundary with an unavailable service.

### Freight and accounts

- Drills buffer up to 8 units. A standard drill takes 2 units every 18 powered ticks. Extraction research reduces that interval to 14 and a heavy drill takes 3 units per cycle. A drill with zero HP is disabled. Absent labour, a full buffer or a disabled lift blocks it. A depleted deposit idles it, and lack of allocated steam holds it without extraction.
- The cart for each gallery takes up to 6 units from a drill on its connected gallery. A full load dispatches a cart, and depletion or damage can release partial buffered loads. Carts and lift select eligible loads in round-robin order. Carts move one cell per four ticks, load for three ticks and wait two ticks at the shaft. The lift moves one row per two ticks, pauses three ticks at each handoff and holds up to 6 units. The source releases its batch when the receiver takes custody.
- The surface crane buffer and truck each hold 8 units and keep one grade at a time. A powered crane moves up to 2 units per three ticks into a docked truck. The truck leaves once full or when its 12-tick loading window expires, records the sale once, clears the load, and returns after 22 freight ticks. Grades 1, 2 and 3 pay 5, 8 and 12 cash per unit.
- Freight interruption holds cart, lift, crane and truck phases and their cargo. Absent labour holds carts and lift pickup, and leaves cranes without a steam allocation. Loss of steam holds powered machinery and the lift. Labour can still move carts during steam loss. Fuel and wages follow their own demand and timers. Crews and freight resume from held state when their service is restored.
- Cash starts at 44. Discretionary spending requires zero operating debt and leaves a reserve of 24. Each boiler supplies 8 steam at a coal cost of 2 per 32 working burn ticks. Payroll charges 4 per 96 working crew ticks. Lift and crane each ask for 2, a standard drill or turret asks for 2, and a heavy drill or arc turret asks for 3. Steam goes to lift, crane, eligible defences and drills in that order, with a drill allowance held back during defence allocation.
- Essential fuel, payroll and eligible repairs can draw from the 48-unit working credit limit. Extra boiler fuel requires cash above the reserve. A truck sale settles wages, coal and repairs in that order. Repair costs `2 + floor(missing HP / 2)` and restores full condition. Lift and other non-defence repairs can use operating credit. Turret and arc repairs follow the discretionary reserve rule. After the starter seam is depleted, the reserve can fund the two eastern cuts, a lamp, one rail and a standard drill at x11–12, y8. The complete reserve route costs $23. If a shift remains stranded, the player can start a new seed from pause.

[Freight code](mine/src/sim_freight.c) · [Economy and repairs](mine/src/sim.c) · [Freight gate](gates/MINE-FREIGHT.md)

### Waves and research

The first threat becomes due at tick 240. While the shaft is shallower than row 24, the first admission is deferred until tick 450. The entrance moves with the excavated shaft bottom. Subsequent admissions use a base interval of 164 ticks plus seeded jitter of 0–15, with the base interval decreasing by 12 per admission to a floor of 64. A 16-bit xorshift uses the world seed, with zero mapped to one for this stream. Every trio starts with fungus and shuffles vine and ooze. Three threat slots cap active occupancy, including entering, retreating and destroyed markers. If all slots are occupied, an overdue wave retries on the next tick after updating existing slots. Enemies enter and retreat along the developed shaft. They use the shaft for vertical movement and approach within Manhattan distance one of the deepest live drill or turret. Same-depth ties prefer the equipment nearer the shaft. If neither is live, they target the surface lift. Damage disables at zero HP. Threats withdraw after disabling their target or finding no target. Destroyed threats release their slot after six ticks.

| Threat | HP | Ticks per move | Ticks per attack | Damage |
| --- | ---: | ---: | ---: | ---: |
| Fungus | 6 | 4 | 12 | 2 |
| Vine | 5 | 3 | 8 | 1 |
| Ooze | 12 | 6 | 16 | 4 |

Powered turrets hit the nearest threat by Manhattan distance. Basic turrets have range 5 and deal 2 damage every 12 ticks. Arc turrets have range 8 and deal 4 damage every 8 ticks before research bonuses. Armour reduces eligible incoming damage by one with a minimum of one. The installed armoured lift reduces eligible lift damage by a further one, raises maximum lift HP from 20 to 32, and moves one row per tick.

| Research | Cost | Prerequisite | Immediate effect and build unlock |
| --- | ---: | --- | --- |
| Haulage | 18 | Initial | Carts step every three ticks. Installing Fast Cart on the route makes that two ticks per cell. |
| Extraction | 24 | Initial | Reduces drill cycle from 18 ticks to 14. Unlocks Heavy Drill and drilling higher grades at 3 ore per cycle. |
| Armour | 34 | Haulage | Reduces eligible damage. Unlocks Armoured Lift. |
| Gunnery | 32 | Extraction | Adds one damage to powered turret shots. Unlocks the two-cell Arc Turret upgrade. |

Research flags are applied only after prerequisite, price and duplicate checks. The running state and its cooldowns stay with their owning subsystem. [Combat implementation](mine/src/sim_combat.c) · [Research implementation](mine/src/sim_research.c) · [Research gate](gates/MINE-RESEARCH.md)

## Native renderer and cartridge budgets

The renderer streams 20-cell rows with tile indices and CGB palette attributes into a 32-row BG ring. It caches the first 16 world rows in WRAM to reuse their converted tile and palette data on a return to the surface. World revisions invalidate mutable footprint and ore rows on redraw. Starting a new seed clears cached rows that can change across sessions and keeps the seed-independent skyline and shaft entrance. The field camera exposes 20 × 16 world cells with offsets 0–48, following the cursor one row at a time beyond the viewport edge. The hardware window anchors two HUD rows below the field. A opens a site-specific palette and Select opens the Mine Office. The window overlays the lower field above the two HUD rows. It uses a title, highlighted choice, a scroll indicator on longer lists and a short instruction or denial. The camera reframes the selected site above the overlay; accounts use pages. Row revision counters and window tile/attribute differences limit redraws when an order or selection changes.

`hal_boot` enables CGB double-speed through GBDK's `cpu_fast()` and installs the VBlank view handler. After writing the terrain, menu, HUD and sprite data, the renderer stages the background scroll and window position together in a critical section. The handler applies both positions during VBlank. Boot can apply them immediately while the LCD is off. The renderer submits the cursor first, threats next, then freight, machine sprites and smoke. Cell-aligned 8 × 8 sprites and a per-row counter bound scanline occupancy. Site and menu views use the same reason functions as paid confirmation.

| Budget | Working acceptance threshold and method |
| --- | --- |
| ROM and cartridge | 32 KiB fixed CGB-only ROM, ROM-only header and no external save RAM. Capture byte count, header, toolchain, source manifest and SHA-256 from the exact candidate. |
| Work RAM | Fit static data and the GBDK OAM shadow in the 4 KiB fixed bank at `0xC000–0xCFFF`. The surface cache stores tile, attribute, validity and revision data. The stock linker sets the stack top at `0xE000`, and pushes descend into the selected 4 KiB bank at `0xD000–0xDFFF`. Record linker allocations, observed stack usage and positive margin to the bank boundary. |
| World and live entities | 1,280 terrain cells, 100 fixed footprint entries, ore counters for both candidate horizons, four landing choices and independent light cells. Maximum 24 machine records, 4 carts, 1 lift, surface crane buffer and truck, and 3 threat slots. No live allocation or unbounded queues. |
| Tiles, palettes and objects | 8 × 8 2bpp tiles. The native payload uses 128 nonnegative signed BG indices and 42 OBJ tiles, or 2,720 tile bytes. It uses eight BG and six OBJ four-entry RGB555 palettes, or 112 bytes. Frame submission stays within 40 objects and 10 per scanline. |
| Timing | In typical and stress field play, visible response to a sampled active input is at most 6 LCD frames. The steady simulation tick p95 is at most 24 LCD frames. Camera changes complete by the next VBlank after the renderer finishes the update. Record actual timing and sample counts. |

Use the same workload for frame time, responsiveness and memory capture. Exercise offsets 0 and 48 and a crowded gallery with active freight, three threat slots occupied, powered defence, and the 24-entry machine registry under load. Record the actual occupancy reached, missing stress cases, sprite occupancy and safe writes. The emulator replay samples settled WRAM and OAM at the cartridge's VBlank wait. Its stack pointer minimum is sampled across frames and may miss a transient peak. Its cadence measurement counts LCD frames between successive tick observations during uninterrupted field play. The camera check compares the native scroll register with the expected ring offset at the first settled frame and subsequent frames. The HAL fixture checks that scroll and window positions latch together. [Renderer](mine/src/render.c) · [Native replay method](mine/tools/replay/README.md) · [HAL fixture](mine/tests/host/hal_test.c) · [ROM gate](gates/MINE-ROM.md) · [Device gate](gates/MINE-CHROMATIC.md)

For responsiveness, count LCD frames from the pad press. Record the first rendered framebuffer change as the initial response, and the first frame in the sustained sequence matching the final complete image as the completion time. A first change can occur during a partial redraw. An unrelated update can extend the full-frame measurement. Report both timings, distinguish taps without a visible change, and show all values above the six-frame target. In the archived `b30ee196` baseline, 103 of 107 measured taps produced a visible change. Two surface returns took 15 frames to first change and a confirmed restart took 12. Fifty-two completed-image samples exceeded six frames, with a maximum of 19 at restart. The p95 tick interval was 16 LCD frames in every observed group. The run reached five machines and three threats. These results describe the earlier binary from before the frame-divider fix. [Baseline replay measurements](acceptance/mine-v1/integration/baseline-b30ee196/native-replay.json)

## Shared interfaces and state model

| Boundary | Runtime owners and contract |
| --- | --- |
| World and placement | ONO-004 owns `world.c` and its seed fixtures. ONO-005 owns `placement.c` and footprint checks. `world.h` defines byte coordinates, terrain, footprints, ore and route queries, and stable rejection codes. |
| Simulation | ONO-006 owns `sim.c` and freight. ONO-007 owns combat and ONO-008 owns research. `sim.h` exposes shared bounds, read-only state snapshots, paid operations and service inputs. `sim_internal.h` exposes subsystem tick stages and the sale boundary. |
| Presentation | ONO-009 owns editable tile and sprite art and its generated payload. ONO-010 owns `ui.c` and `render.c`. `ui.h` defines GBDK-compatible press masks and viewport state. `hal.h` accepts byte-sized coordinates, tile/palette data, sprite submissions, pad and VBlank operations; `hal.c` translates them into GBDK device operations. |
| Model, harness and integration | ONO-013 owns the declaration and generator. Subsystems coordinate changes to their transition fragments with that owner. ONO-014 owns host boundary doubles and the coverage runner. ONO-011 binds the runtime, executes release-candidate replay and collects measurements. ONO-012 owns exact-binary physical qualification. |

The [generated state graph](references/mine-works-state-machine.md) is a checked projection of [fsm.def](mine/src/fsm.def), which also compiles the runtime transition table. It contains Freight, Surface Truck, Threat, Drill, Session Mode, Player Interaction, Viewport, Construction and Research machines, their initial states, events and stable transition IDs. Runtime callers enforce guards involving positions, resources and timers, then request modeled transitions. A table miss retains the current state. The declaration also links cart unloading and lift loading, paid construction and menu outcomes, research and confirmation, and surface return and viewport reset.

The snapshot inspector runs the production host build through `game_frame` with a chosen seed and frame or tick. An optional pad schedule drives orders, menus and restarts. It exports JSON and a graph keyed by individual machine instances such as the cart at row 8 and the drill at (7, 8). The JSON records cargo, timers, ledgers and current session. A construction attempt resolves within a frame, so the snapshot can show its latest result as session history. The active and seed-editor examples show two reproducible live states. [Inspector guide](mine/tools/inspect/README.md) · [Active mine example](acceptance/mine-v1/model-snapshots/active.md) · [Seed editor example](acceptance/mine-v1/model-snapshots/seed-editor.md)

Host trace builds emit machine, prior state, event, result and transition ID. The host evidence archives runtime test traces and systematic transition-table fixtures separately. The native replay observes live state pairs using read-only WRAM and the exact binary's symbols, then classifies transitions against the manifest. The archived live baseline matched 59 of the model's 98 edges. Test traces and systematic table queries have separate edge counts. For each replay, report unmatched or unobserved edges and fail on unknown transition IDs or model state mismatches. [Host trace evidence](acceptance/mine-v1/model/README.md) · [Native baseline model check](acceptance/mine-v1/integration/baseline-b30ee196/model-check.txt)

```sh
make -C mine model
python3 mine/tools/fsm_graph.py --write
python3 mine/tools/fsm_graph.py --check --manifest /tmp/mine-model.json
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 250 --json /tmp/mine-state.json --graph /tmp/mine-state.md
```

## Verification and record custody

### Browser freight observer

ONO-015 adds a read-only observer to the playable preview. The bridge checks the bytes passed to the Binjgb emulator against the qualified ROM. The local server verifies the matching linker symbols against the native replay receipt. At a settled VBlank boundary, the bridge reads machine positions, phases, cargo, shift identity and the ledger from that emulator. Open menus hold the simulation tick.

The browser follows an observed drill batch into its assigned gallery cart, the shaft lift, the crane buffer and the truck. It compares consecutive ticks, including transfers and sales occurring in the same tick. When same-grade cargo mixes, the observer retains the range of quantities consistent with the two buffers. A settlement uses the difference in sold units and gross revenue. A new shift starts a new trace. The expandable machine diagram reads its state and edge names from the accepted FSM manifest. [Feature packet](FEATURES/ONO-015-follow-a-live-ore-shipment-alongside-the-cartridge.md) · [Live freight gate](gates/MINE-LIVE-FREIGHT.md)

ONO-016 gives each displayed freight view a matching cartridge snapshot. The mine overlay uses the selected drill coordinates, the cart on that gallery, the lift in the shaft, the surface crane hook and the docked truck as its anchors. Only physical holders of the tracked ore receive markers. Each marker uses the same quantity, or quantity range, as its graph node.

Handoff playback stops the browser emulator and advances it to an observed change of custody. Multiple transfers can resolve before the next LCD image. For those transfers, the inspector presents the individual reconciled custody states on the shared frame and identifies their common tick. Resume continues the same cartridge instance. [Handoff playback gate](gates/MINE-HANDOFF-STEP.md)

The previous mine-v1 candidate was a 32,768-byte CGB ROM. JC subsequently confirmed that cartridge booted on Player 01. A clean rebuild reproduced it byte for byte. Pad-only stress play filled all 24 machinery slots with three live hostiles, a powered turret and a loaded lift. At that point the tick interval was 18 LCD frames at p95 and cursor response was at most five. Static allocations left 756 bytes in fixed WRAM. A confirmed new seed first changed the display after four frames and finished drawing after eight. The evidence contains the SHA, limits, native checkpoints and measured host coverage. [Candidate acceptance](acceptance/mine-v1/ONO-011.json) · [Native replay](acceptance/mine-v1/integration/native-review.md) · [Full-load measurements](acceptance/mine-v1/stress/stress-results.json)

The `mine-works@r1` revision also fits a 32,768-byte CGB cartridge, with 551 bytes of fixed WRAM headroom. At the same shaft tip, opening either the Mine Office or site orders changed pixels in two LCD frames and finished in four. Across the functional replay, all 131 panel taps that changed the screen finished within five frames. Two same-seed restarts measured in that replay completed within six. At full capacity, the loaded mine sustained an 18-frame p95 tick interval and cursor movement appeared within four frames. [Menu measurements](acceptance/mine-works/interface/README.md) · [Capacity and timing](acceptance/mine-works/stress/README.md) · [Qualified ROM](acceptance/mine-works/ONO-019.json)

Use the installed GBDK toolchain through `make -C mine rom`, with `GBDK_HOME` selecting the SDK when needed. The build uses CGB-only mode and retains linker map and symbols. Capture the toolchain and emulator versions, exact linker flags, source and asset hashes, cartridge header, ROM hash, fixed seeds, pad input sequence and observed verdicts in the named acceptance record.

Run `make -C mine test` and `make -C mine coverage` against the same first-party source inputs. The [coverage inventory](mine/tools/coverage/inventory.json) binds production files and generated tile data. Host Clang uses `-fprofile-instr-generate -fcoverage-mapping`; GBDK calls reach device doubles through the production HAL. Source-level true and false branch outcomes count independently, including short-circuit conditions. The aggregate thresholds are **90% executable lines** and **90% branches taken**. Fail the gate for missing or unlisted runtime sources, a missing profile, failed scenarios or either percentage below threshold. Preserve source input hashes, compiler settings, exact numerators and denominators, LLVM raw and merged profiles, JSON and LCOV. The SDK, fixture and authoring sources sit outside the denominator. [Coverage method and commands](mine/tools/coverage/README.md)

The scenarios assert state before and after a command or fault. During active traffic, an invalid build leaves the footprint, equipment roster, cash and loaded lift unchanged. A steam or carrier interruption holds the same load and shows the expected operating costs. After service resumes, that cargo passes through the crane and truck and credits the sale once. A separate deep run reaches the threat cap, sees damage to freight-producing equipment, repairs it, sells the recovered high-grade load, buys research and commissions a protected route with both arc cells installed. Stress replays reconcile mined, stored and sold ore, debt and charges across repeat seeds. Pad fixtures assert focus, viewport and window state through menu, cancellation and surface return. Harness negative checks demonstrate an actual failed scenario on a known transition mutation and fail independently for low lines, low branches and inventory omissions.

The first playable, emulator-qualified candidate and authorization for a physical test each have their own evidence. Record per-feature reviewer and test verdict, using [the named build](dispatch/build-scopes.json) for membership and [acceptance](acceptance/) for observations. An implementation budget or host fixture verdict alone provides no emulator or physical verdict. Later changes to material decisions record the owner, status, rationale, linked evidence and affected features here. Keep player-facing consequences in the [PRD](PRD.md).

