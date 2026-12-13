# UNDERTAKING

**[Current Chromatic campaign · 1d7fb4c5](../acceptance/undertaking-exchange/README.md)** · [Download the reviewed ROM](../acceptance/undertaking-exchange/release/1d7fb4c5/undertaking.gbc?raw=1) · [Campaign controls](campaign/README.md)

## Standalone mine and local preview

Operate a Victorian steam mine from the surface to the deepest workings. The reticle is yours. The workers, carts, lift and defences run on the shift clock.

[Play the local cartridge](http://127.0.0.1:8773/) · [Cartridge ROM](build/ono-sendai-mine.gbc) · [Product brief](../PRD.md) · [Architecture and tuning](../ARCHITECTURE.md)

**The House campaign** takes a lease through three mines, a regional survey, Saint Orra and the mountain ending. Run `make -C mine campaign-player` and open `mine/build/campaign/Undertaking.html`. [Controls, play route and tests](campaign/README.md) · [Hardware notes](../references/undertaking/codex-cartridge.md)

**The first journey to town** is a [separate cartridge playtest](house/README.md). Run `make -C mine house-player` from the repository root to package it for offline play. The normal targets below still use the qualified release.

**Follow an ore load.** The [live freight preview](http://127.0.0.1:8773/) opens on the colliery title screen. Choose **New Game** and leave the field running to watch the first load. Open **Transition history** for the observed game ticks, or **Machine state graph** for the underlying machine states. The sale receipt stays visible until you choose **Follow next load**. Start this view locally with `python3 tools/preview/serve.py --port 8773` from the mine directory.

**Step through the shipment.** Open [handoff playback](http://127.0.0.1:8773/?step=1) or choose **Step mode** during live play. Press **Next handoff** to advance to the next transfer. The highlight follows the load on the mine screen, including both holders while the crane loads the truck. **Resume live** continues the same shift. Some transfers share one cartridge tick and one picture. Each press reveals the next custody change within that picture.

**Watch the playtester.** Choose **Start playtester** below the mine view. It can start a new shift and runs repeated commerce, construction and seed-replay routes using the cartridge controls. Expand **Playtest log** to see the seed, frame, tick and inputs for each result. Choose **Take control**, use the keyboard, or touch the game to resume manual play. The playtester stops when the tab is hidden.

**Play independently.** From the project root, run `node mine/tools/preview/continuous-playtest.mjs --expected-sha256 <qualified-ROM-digest>`. This uses a private Binjgb session and writes its recent route results to `mine/build/playtest/continuous.json`. Run `node mine/tools/preview/continuous-playtest.mjs --stop` to release the controller and close that session. Pass `--rom`, `--acceptance-dir` and `--journal` to select a frozen copy or a different journal.

## Inspect a site at 3×

Press **Select** in the field to open the Mine Office. Move the highlight to **Zoom to 3X** and press **A**. From the field, the button sequence is **Select → Up → Down → A**. The camera centres the selected site as far as the map edges allow. Each D-pad press moves one mine cell. The field pans sideways and vertically as the reticle approaches its edge. The brass gauges and menu lettering keep their original size. Use the same route to choose **Zoom to 1X** and return to the overview at the selected site. On the browser keyboard use **Shift**, the **arrow keys**, and **Z**.

## First shift

The title opens on **New Game**. Use Up or Down to choose **Read Codex** and A or Start to confirm either choice. Left and Right turn the nine pages. B closes the reader. The compact type on the instruments and orders is retained while the book uses larger lettering.

The default seed is **51A7**. Start at the shaft head and move four cells down to the first working gallery. Three cells left of the shaft, a miner drills the first seam. Let the field run. A six-unit cart returns to the shaft, the cage rises, and the surface crane loads the truck. Cash arrives on dispatch. The first truck earns **$30**. Fuel and wages are already coming out of the till.

| Cartridge control | Browser key | Use |
| --- | --- | --- |
| D-pad | Arrow keys or WASD | Move the reticle, scroll the section, choose a menu item or edit a seed digit. |
| A | Z or J | Open the selected site’s actions. Choose an order and confirm its price. |
| B | X or K | Cancel the current order or return one menu level. |
| Select | Shift | Open the Mine Office. Choose Economy, Research, Surface or zoom. |
| Start | Enter | Pause. Choose Info / Codex for the field guide, Resume to return, or New Shift to edit a four-digit seed. |

Press **A** on a shaft tip to open its framed site menu. **Select** takes you to the Mine Office from the same spot. The frame opens in the centre of the screen, with the mine and HUD visible around it. The panel and the two HUD rows use the same compact lettering. Research shows the technology, equipment unlock and price together. Economy has two pages, selected with Left and Right. Menus hold the shift clock. **Info** shows the selected cell. **Surface** in the Mine Office returns the reticle to the shaft head. **Start → Info / Codex** opens the illustrated instrument guide. Use Left and Right to change pages, B to return to the pause menu and Start to resume.

**What can I spend?** The till shows all cash on hand. Ordinary construction, research and defence repairs leave $24 for operations and require zero outstanding debt. At the opening $44 till, you can spend $20. A $24 Extraction order needs another $4. The operating reserve stays fixed through the wage and fuel cycles. Wages cost $4 per 96 active crew ticks. Each boiler's $2 coal charge lasts 32 ticks of firing. Essential repairs and the backup route after the starter seam runs dry have their own funding rules.

| Brass instrument | What to read |
| --- | --- |
| Till and ore | Cash on hand and total ore extracted during the shift. Ore still in a drill or travelling to the truck is included in extraction. |
| Crew and threats | Crew activity is 1 while working and 0 while idle. The threat count is the number of live attackers. |
| Steam and fuel | Steam shows available output over requested output this tick. **8/2** means eight units available and two requested. **8/10** means demand exceeds supply by two. Fuel shows the longest remaining coal charge among boilers firing this tick. |
| Depth and truck | The downward arrow is the reticle's map row. **6/8** beside the truck means six ore aboard its eight-unit bed. The truck sells when full or when its loading timer expires. |


**Extend the opening.** After the first sale, go to row 8, one cell right of the shaft. Press A and choose **Tunnel**. Cut one more cell to the right. Hang a **Lamp** in the first cut, install **Rail** there, and fit a **Drill** in the second cut over the seam. The five orders cost $23 in total. The cart must bring this ore back to the shaft before it can earn money.

**Choose a gallery.** Select the bottom of the shaft. A → **Sink** extends it four cells; the first extension costs $8. Cut a reachable gallery at your chosen row, leaving rock above and below its two-cell opening. Inspect the ore and plan the rail and lamp before fitting a drill.

**Retire an exhausted drill.** Open its A menu and choose **Sell Drill**. The refund is half its actual installation cost, including its paid upgrade. The starter drill has a $12 base value. Its assigned cart finishes final service before the drill is released. Its rail, lamp and cargo already downstream remain in place.

**Watch the surface.** A workshop appears after $30 gross sales and any research. A town follows at $120 gross, two research flags and a second installed boiler. The sky changes through four 64-tick phases. Smoke and smog show the working plant.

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
| `make art` | Checks that the authored art reproduces the generated cartridge assets. |
| `make check` | Builds the ROM and checks the art, model, interlocking game scenarios, coverage gates and deliberately failing fixtures. |
| `make playtest` | Drives the native ROM from reset in PyBoy, replays fixed button inputs and runs the fully occupied mine under load. Evidence goes into `build/playtest/`. Set `REPLAY_PYTHON` to another interpreter with PyBoy and Pillow if needed. |
| `make zoom-playtest` | Runs native pad, loaded stress, fallback and paid equivalence probes against the same ROM and symbols. Writes a fresh evidence directory beneath `build/playtest/`. |
| `make qualify` | Runs the host gates, overview regression and all native zoom probes on the current cartridge. |
| `python3 tools/model/replay.py --check` | Replays integrated transitions and compares their compressed traces and model to the archived evidence. |
| `python3 tools/replay/qualify_rom.py` | Rebuilds from an empty directory, checks ROM bytes, header and link limits, and records source hashes. |

Use the linked map when changing behavior. Edit `src/fsm.def` or its included `src/zoom_fsm.def`, apply the event guards and effects in the owning module, regenerate with `python3 tools/fsm_graph.py --write`, then run the model and scenario checks. Ordinary builds reject a stale graph. Each cart, drill and threat uses its own instance of its declared machine.

To see a particular mine, run `python3 tools/inspect/snapshot.py --seed 0x51a7 --tick 250 --json build/shift.json --graph build/shift.md`. You can supply a frame number and button presses to inspect a paused menu, a construction order or a new shift. The output identifies the individual cart, drill, lift and threat slots in their current states and includes the cargo, money and timer values that explain them.

[State diagrams](../references/undertaking-zoom-state-machine.md) · [Native menu captures](../acceptance/mine-panels/art/README.md) · [Inspect the opening animation](../acceptance/mine-panels/model-snapshots/README.md) · [Inspector guide](tools/inspect/README.md) · [Scenario definitions and coverage method](tools/coverage/README.md) · [Editable cartridge art](assets/README.md) · [Notespike build backlog](../FEATURE_DECOMPOSITION.md)
