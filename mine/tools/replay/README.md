# Native mine replay

Run `make -C mine playtest` to build and qualify the cartridge. The runner writes new functional and stress records to `mine/build/playtest/`. It requires GBDK and the project's PyBoy runtime. Set `GBDK_HOME` and `REPLAY_PYTHON` to override their locations.

To record the functional gate separately, supply the expected SHA-256 from the candidate build and keep the same-build GBDK `.noi` adjacent to the cartridge.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/native.py --expected-sha256 <sha256> \
  --out acceptance/mine-works/integration
```

Each run starts a fresh PyBoy instance. The runner sends pad presses and releases, reads native state from the exact build's linker symbols, and polls video and CPU registers. It stops without saving SRAM. The receipt includes both build hashes, test inputs, screenshots and state checkpoints. Use a fresh evidence directory for a different candidate.

The first shift checks the starter shipment through the drill, cart, lift, crane and truck. It resolves a paid shaft extension, tunnel excavation, lamp, rail and drill at selected cells and checks both the quote and actual debit. Denied and cancelled orders are compared against the preceding world, equipment and ledger state. The player-built gallery ships a second tracked batch. The pad buys research, witnesses an attack, builds a powered turret and repairs the drill. Subsequent shifts copy the same seed through the editor, verify the starting topology digest and make different paid station choices at depths 20 and 24.

The script checks ore and cash conservation at settled WRAM observations. Steady cadence counts LCD frames between updates during unattended field play. The camera probe compares scroll registers with the expected ring offset after render settlement. Screenshots check that the selected cell remains visible above the overlay and that the field HUD agrees with the inspected depth. The stress script adds hardware-limit and simultaneous workload probes. Physical cartridge qualification is separate.

For measured taps, the emulator renders each LCD frame from the press through settlement. The receipt distinguishes the first changed pixel from the first sustained match for the final framebuffer. Either measurement can reflect changes elsewhere in the frame. Field, contextual panel and full shift replacement taps have separate groups. The panel group includes focus changes, opening and closing menus, and order reviews and commits.

Cross-check the observed native state edges against the project model.

```sh
python3 mine/tools/fsm_graph.py --check \
  --manifest acceptance/mine-works/integration/transition-manifest.json \
  --trace acceptance/mine-works/integration/observed-model.trace
```

The trace contains one example per classified edge. The replay records first observation and count, and reports sampled state pairs it could not classify. The button distinguishes ambiguous transitions. A preflight refusal can leave the interaction state unchanged. A confirmed restart can complete its restart and start transitions within one sample.

Use a second cold boot to replay the recorded input timeline. This verifier never adapts the inputs to game reads. It checks every archived state, topology digest and native framebuffer at its recorded frame.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/verify_input.py acceptance/mine-works/integration/native-replay.json \
  --report acceptance/mine-works/integration/independent-input-verification.json
```

Historical Mine v1 receipts remain in `acceptance/mine-v1/`. Their fixed input and checkpoint format is still supported by the verifier when given the matching cartridge and symbols.
