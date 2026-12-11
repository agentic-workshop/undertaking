# Native mine replay

Run `make -C mine playtest` to build and qualify the cartridge. The runner writes new functional and stress records to `mine/build/playtest/`. It requires GBDK and the project's PyBoy runtime. Set `GBDK_HOME` and `REPLAY_PYTHON` to override their locations.

To record the functional gate separately, supply the expected SHA-256 from the candidate build and keep the same-build GBDK `.noi` adjacent to the cartridge.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/native.py --expected-sha256 <sha256> \
  --out mine/build/playtest/integration
```

Each run starts a fresh PyBoy instance. The runner sends pad presses and releases, reads native state from the exact build's linker symbols, and polls video and CPU registers. It stops without saving SRAM. The receipt includes both build hashes, test inputs, screenshots and state checkpoints. Use a fresh evidence directory for a different candidate.

The Undertaking build starts at the title. Gameplay replays explicitly choose New Game with A. The matching linker symbols select this entry path and the full-screen reader checks. Earlier builds still use their original boot and panel layouts.

The first shift checks the starter shipment through the drill, cart, lift, crane and truck. It resolves a paid shaft extension, tunnel excavation, lamp, rail and drill at selected cells and checks both the quote and actual debit. Denied and cancelled orders are compared against the preceding world, equipment and ledger state. The player-built gallery ships a second tracked batch. The pad buys research, witnesses an attack, builds a powered turret and repairs the drill. Subsequent shifts copy the same seed through the editor, verify the starting topology digest and make different paid station choices at depths 20 and 24.

The script checks ore and cash conservation at settled WRAM observations. Steady cadence counts LCD frames between updates during unattended field play. The camera probe compares scroll registers with the expected ring offset after render settlement. Screenshots check that the two fixed HUD rows include the inspected depth and that the selected cell's reticle is visible outside the floating panel. The animation replay checks the panel's site coordinates when it covers the reticle. The stress script tests hardware limits and reopens a panel while three threats, powered defence, a loaded cart and a loaded returning lift are active.

For measured taps, the emulator renders each LCD frame from the press through settlement. The receipt distinguishes the first changed pixel from the first sustained match for the final framebuffer. It also measures the first change inside the panel rectangle and labels each tap as opening, closing, focus or redraw. The animation script records every complete native LCD image from A or Select through settlement, verifies the centred frame bounds for each phase and compares compact text in the final menu and HUD against their live CGB tile patterns. It saves a two-times nearest-neighbour contact sheet and tests B during the reveal.

Undertaking field movement is timed at the first native frame in which the reticle appears at the destination and leaves the previous cell. The timing stays tied to the button response while sky or wildlife pixels change elsewhere on the screen.

Cross-check the observed native state edges against the project model.

```sh
python3 mine/tools/fsm_graph.py --check \
  --manifest mine/build/playtest/integration/transition-manifest.json \
  --trace mine/build/playtest/integration/observed-model.trace
```

The trace contains one example per classified edge. The replay records first observation and count, and reports sampled state pairs it could not classify. The button distinguishes ambiguous transitions. A preflight refusal can leave the interaction state unchanged. A confirmed restart can complete its restart and start transitions within one sample.

Use a second cold boot to replay the recorded input timeline. This verifier never adapts the inputs to game reads. It checks every archived state, topology digest and native framebuffer at its recorded frame.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/verify_input.py mine/build/playtest/integration/native-replay.json \
  --report mine/build/playtest/integration/independent-input-verification.json
```

Historical Mine v1 receipts remain in `acceptance/mine-v1/`. Their fixed input and checkpoint format is still supported by the verifier when given the matching cartridge and symbols.

The enrichment cartridge adds five cold-boot replays under `build/playtest/features/`. Each replay records the capture and state checkpoints, then a second cold boot reproduces their exact LCD pixels, OAM and settled state from the archived pad timeline. The replay checks the same-build symbol file and transition manifest hashes.

- `living-strata` compares two seeds and a same-seed revisit, verifies movement in the native ambient sprites and checks that a panel freezes the field.
- `defence` uses paid turret and Arc orders to record aim, visible shot travel, impact, target damage and return to rest.
- `minerals` surveys and ships both distinctive deposits, measures their cutting behaviour and samples LCD-safe Foxfire pattern writes.
- `steam-and-investment` checks operating accounts, research, installation, salvage and the player-paid recovery of damaged exposed steam plant.
- `track-and-tunnels` follows both drills on the shared track to paid sales, then uses staggered excavation and a second shipment at an arbitrary depth.

For one enrichment fixture, call `enrichment.py --expected-sha256 <sha256> --feature <name> --out <directory>` using the same PyBoy interpreter. Without `--feature`, it runs all five fixtures. To check a saved qualification directory against its cartridge use `playtest.py --rom <cartridge> --evidence <directory> --check-existing`.

The Undertaking build adds two probes. `undertaking.py` covers both title choices, both reader paths, page turns, reader exits, and the first active shift. `undertaking_sky.py` follows the native sky and wildlife through their animation. The full qualification writes their receipts, independently replayed pad inputs, and LCD captures to `build/playtest/features/undertaking/` and `build/playtest/features/undertaking-sky/`.
