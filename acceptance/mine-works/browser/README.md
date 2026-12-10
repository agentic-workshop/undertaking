# Mine Works browser freight replay

Both runs exercise the local preview with Binjgb WebAssembly and the same cartridge qualified by the [native replay](../integration/native-replay.json). They verify the ROM and linker symbol hashes against the cartridge loaded into WASM and use the [machine model](../model/manifest.json) from the same native replay. The Node harness supplies the DOM, audio and animation clock. It captures real emulator framebuffer pixels and reads native state and OAM. Browser layout and focus are separate observations.

- **Live.** The first cart delivers 6 Grade 1 ore. The truck leaves at tick 109 and credits $30 gross, leaving $62 cash. Mine Status holds the mine for 90 animation frames while native observation continues. The truck departure stays highlighted when the machine graph changes size. Pad-only purchases sink the shaft from row 8 to row 20 and open the west landing for $30 total. The new cart appears at row 20 in the machine picker and matches native RAM. A same-seed restart resets the workings and clears the receipt. The next New Shift offer starts a different seed at tick zero. [Live replay and asset hashes](live-replay.json)
- **Stepped.** Eight stops follow the drill, cart, lift, crane, truck and sale. The two transfers at tick 98 use the same framebuffer with no emulator execution between stops. Native camera motion and the compact Mine Status menu hide the marker when the drill leaves the viewport and retain it when the drill remains visible. Resume, interrupted seeking, stale-sample recovery and following a later load operate in the same cartridge instance. [Handoff replay and asset hashes](handoff-replay.json)
- **Build verification.** Both cold runs for each replay produced byte-identical results with Node 25.9.0. The live and stepped replays recorded 1,876 and 3,580 settled samples, respectively, and zero writes to emulator memory. Fourteen JavaScript checks and five symbol and HTTP checks passed. Expired native receipts, changed ROM or symbol files, a failed native replay and a state manifest from a different definition are rejected.

Run from the workspace root with Node 22 or later and Python 3. Each WASM replay starts its own loopback server on an available port.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/live-replay.mjs
node mine/tests/preview/handoff-replay.mjs
```
