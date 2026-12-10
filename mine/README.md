# Ono Sendai Mine

Operate a Victorian steam mine from the surface down to the fourth gallery. The reticle is yours. The workers, carts, lift and defences run on the shift clock.

[Play the local cartridge](http://127.0.0.1:8766/) · [Cartridge ROM](build/ono-sendai-mine.gbc) · [Product brief](../PRD.md) · [Architecture and tuning](../ARCHITECTURE.md)

**Follow an ore load.** The [live freight preview](http://127.0.0.1:8767/) opens a fresh shift with the mine and its graph together. Leave the field running to watch the first load. Open **Transition history** for the observed game ticks, or **Machine state graph** for the underlying machine states. The sale receipt stays visible until you choose **Follow next load**. Start this view locally with `python3 tools/preview/serve.py --port 8767` from the mine directory.

**Step through the shipment.** Open [handoff playback](http://127.0.0.1:8767/?step=1) or choose **Step mode** during live play. Press **Next handoff** to advance to the next transfer. The highlight follows the load on the mine screen, including both holders while the crane loads the truck. **Resume live** continues the same shift. Some transfers share one cartridge tick and one picture. Each press reveals the next custody change within that picture.

## First shift

The default seed is **51A7**. Start at the shaft head and move four cells down to the first working gallery. Three cells left of the shaft, a miner drills the first seam. Let the field run. A six-unit cart returns to the shaft, the cage rises, and the surface crane loads the truck. Cash arrives on dispatch. The first truck earns **$30**. Fuel and wages are already coming out of the till.

| Cartridge control | Browser key | Use |
| --- | --- | --- |
| D-pad | Arrow keys or WASD | Move the reticle, scroll the section, choose a menu item or edit a seed digit. |
| A | Z or J | Open Site Orders, choose an order, then confirm a purchase or repair. |
| B | X or K | Cancel the current order or return one menu level. |
| Select | Shift | Open Site Orders with Mine Status selected. Press A to inspect the accounts. |
| Start | Enter | Pause. Resume the shift or choose New Shift to edit and confirm a four-digit seed. |

Menus hold the shift clock. **Inspect Site** shows the selected cell. **Return to Surface** takes the reticle back to the shaft head. The HUD shows cash, cumulative extraction, working crew, live threats, steam supply and demand, remaining fuel, selected depth and truck load.

**Extend the opening.** On the first gallery, place one rail immediately right of the shaft and a drill one cell farther right. This opens the reserve seam. Orders quote the price or explain what prevents construction. A two-cell arc emplacement also checks the capacitor site.

**Develop the lower works.** Research Haulage to move carts faster, then Armour for protection and the armoured lift. Research Extraction to reach richer ore with a heavy drill, then Gunnery for stronger shots and arc emplacements. Before committing to a deep seam, check the rail route, steam demand and turret coverage. Repairs can return a disabled machine and its waiting cargo to service.

## Build and verify

Run these commands from this directory. The Makefile defaults to the local ModRetro GBDK installation on macOS. Set `GBDK_HOME` to another GBDK 4.5.0 SDK root if needed. Host tests require Python 3, Clang and matching LLVM profiling tools. Asset checks use Pillow. The cartridge replay uses PyBoy.

| Command | Result |
| --- | --- |
| `make rom` | Validates graph freshness and builds the standalone CGB cartridge, linker map and symbols in `build/`. |
| `make preview` | Serves that cartridge on loopback with the local browser emulator. A second local GB Studio web runtime can be selected with `python3 tools/preview/serve.py --runtime PATH`. |
| `make model` | Exercises all declared transitions and rejected pairs and writes a machine-readable manifest. |
| `make model-replay` | Checks integrated runtime traces against the graph and lists any unobserved edges. |
| `make test` | Runs the model fixture and all host tests against the production C logic. |
| `make check` | Builds the ROM and checks the art, model, interlocking game scenarios, coverage gates and deliberately failing fixtures. |
| `make playtest` | Drives the native ROM from reset in PyBoy, replays fixed button inputs and runs the fully occupied mine under load. Evidence goes into `build/playtest/`. Set `REPLAY_PYTHON` to another interpreter with PyBoy and Pillow if needed. |
| `make qualify` | Runs both the host gates and native playtests on the current cartridge. |
| `python3 tools/model/replay.py --check` | Replays integrated transitions and compares their compressed traces and model to the archived evidence. |
| `python3 tools/replay/qualify_rom.py` | Rebuilds from an empty directory, checks ROM bytes, header and link limits, and records source hashes. |

Use the linked map when changing behavior. Edit `src/fsm.def`, apply the event guards and effects in the owning module, regenerate with `python3 tools/fsm_graph.py --write`, then run the model and scenario checks. Ordinary builds reject a stale graph. Each cart, drill and threat uses its own instance of its declared machine.

To see a particular mine, run `python3 tools/inspect/snapshot.py --seed 0x51a7 --tick 250 --json build/shift.json --graph build/shift.md`. You can supply a frame number and button presses to inspect a paused menu, a construction order or a new shift. The output identifies the individual cart, drill, lift and threat slots in their current states and includes the cargo, money and timer values that explain them.

[State diagrams](../references/mine-v1-state-machine.md) · [Example at tick 250](../acceptance/mine-v1/model-snapshots/active.md) · [Inspector guide](tools/inspect/README.md) · [Transition evidence](../acceptance/mine-v1/model/README.md) · [Scenario definitions and coverage method](tools/coverage/README.md) · [Editable cartridge art](assets/README.md) · [Notespike build backlog](../FEATURE_DECOMPOSITION.md)
