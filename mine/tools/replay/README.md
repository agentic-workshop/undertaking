# Native mine replay

Build the cartridge through `make -C mine rom` before starting. Keep the generated GBDK `.noi` next to the inspected `.gbc`. Run the independent replay with the expected checksum from the build record.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/native.py --expected-sha256 <sha256> \
  --out acceptance/mine-v1/integration
```

`--rom` selects an archived build if its adjacent `.noi` is available. Every run boots a new PyBoy instance and operates the cartridge with pad presses and releases. It leaves SRAM untouched. It uses read-only WRAM, VRAM, OAM, PPU register and CPU register observations. The script checks the expected ROM hash before starting and reports the actual ROM and symbol hashes, header, runtime version, screenshots and input steps. Each replay should have its own evidence directory.

The first shift follows the starter ore from drill to cart to lift to crane to truck. It checks sale credit at departure, the cost ledger, inspected tiles, rejection and cancellation, and every camera offset through 48. It records three concurrent threats in the starter shift. The pad enters seed 0002 and confirms a new shift. The second shift derives funds from sales, builds and inspects a deep line, confirms damage and disablement, repairs the drill, funds a turret and its arc upgrade, clears a wave and confirms another deep sale. It purchases the other research branches and finally upgrades the surface lift.

The script audits ore conservation and the cash ledger from settled native state. Once GBDK is back inside its VBlank wait, the read-only state captures have finished their update. Cadence counts the LCD frames between such observations during uninterrupted field play. The camera probe compares the native scroll register with the ring offset at the first settled frame and subsequent frames. OAM readings concern settled frames and sampled SP is an observation of the stack pointer at frame boundaries.

For selected pad taps, the emulator renders every frame from immediately before the press until the display settles. The trace records the first changed framebuffer as well as the first frame in the sustained sequence that matches the completed image. A first pixel change may reflect partially drawn output. The completed-image measurement can include unrelated updates that change the same frame. The timing results identify both values explicitly. These readings use the emulator's LCD frame count.

Use the manifest checker to cross-reference the observed state transitions with the project model.

```sh
python3 mine/tools/fsm_graph.py --check \
  --manifest acceptance/mine-v1/integration/transition-manifest.json \
  --trace acceptance/mine-v1/integration/observed-model.trace
```

The model trace contains one example of each classified transition. The replay JSON records first observations and counts. The script classifies the native state pairs from the manifest. It resolves duplicate UI edges from the pressed button. For shift replacement, the confirmed increment of the native session and reset state indicate the modeled restart/start pair, which can complete within a single sample. A disabled choice rejected by UI preflight can leave the interaction state unchanged and is recorded as the corresponding menu edge. The cartridge executes its own state machines during the replay.

Verify the archived trace from a second boot with the recorded buttons and exact frame counts. This verification never uses game reads to decide which buttons to send. It compares all recorded state checkpoints and pixel buffers against the archive.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/verify_input.py acceptance/mine-v1/integration/native-replay.json \
  --report acceptance/mine-v1/integration/independent-input-verification.json
```

The `baseline-b30ee196` evidence predates the shift-clock fix. Reproducing that build with the current replay requires `--allow-legacy-restart`.
