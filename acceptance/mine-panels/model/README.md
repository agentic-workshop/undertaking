# Mine Panels state-machine replay

Run `make -C mine model model-replay` from the project root to validate the transition table and replay the host tests against the production C code. Run `python3 mine/tools/model/replay.py --check` from the project root to compare with this archive. `MINE_HOST_CC` selects the host compiler and defaults to `clang`.

The menu panel begins Hidden and presents Seed, Unfold and Expand before it reaches Open. Returning to the field aborts any of the three intermediate states or closes the settled panel. The game applies session and interaction input guards during the reveal. A submenu continues the reveal or uses the settled frame. [Generated state-machine reference](../../../references/mine-panels-state-machine.md)

The host panel fixture drives the cartridge frame loop via the simulated joypad. It enters from the field with A and Select, cancels from every visible phase with B, and checks cursor, camera, shift time, cash and a loaded lift. It also checks that an imminent simulation tick waits for the first complete field frame after closure. The replay checks that the production traces observe every panel transition. [Panel fixture](../../../mine/tests/host/panel_model_test.c) · [Runtime inspector snapshots](../model-snapshots/README.md)

`manifest.json` contains the states, events, guards, and links and binds them to the transition definition by SHA-256. Rows in `runtime.tsv.gz` record the machine, prior state, event, result, and transition ID. The `table-fixture.tsv.gz` trace systematically exercises the entire model, including undefined state and event pairs. `summary.json` records the compiler, source and graph hashes, transition counts, and any remaining unobserved runtime edges from other machines. [Replay summary](summary.json)

Fourteen host tests produced 173,786 matching runtime records with zero undefined events. The runtime observed all eight panel edges and 110 of 123 edges overall. The table fixture observed all 123. The dedicated panel fixture also passed address and undefined-behavior sanitizers. [Model manifest](manifest.json)
