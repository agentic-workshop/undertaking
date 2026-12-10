# Floating panel browser replay

The live and stepped runs exercise the preview with the same ROM, linker symbols and state-model definition as the native qualification. The bridge reads the panel geometry from the verified cartridge’s own table and observes the phase and camera row published at VBlank. Each recorded phase compares the panel bounds to changed Binjgb framebuffer pixels and checks the highlight against the view. The Node harness supplies DOM, audio and animation timing. The browser layout review uses the in-app browser. [Native replay](../integration/native-replay.json) · [State model](../model/manifest.json)

- **Live.** Select opens the Mine Office over the loaded lift. The highlight returns after closing, and Mine Status preserves the freight state through 90 animation frames. A opens Site Orders, where the reveal preserves the selected camera. The order quotes and charges agree, the new cart appears at row 20, and the first six ore sell for $30 at tick 109. The replay checks that the same-seed restart clears the receipt and the next New Shift offers a different seed. [Live replay](live-replay.json)
- **Stepped.** The source drill remains marked above all four phases and beside the smallest phase. The marker disappears as the panel covers its location and returns after closing. Eight custody stops include the two tick-98 transfers on the same framebuffer. Resume, recovery after stale telemetry, and following the next load use the same emulator instance. [Handoff replay](handoff-replay.json)
- **Build verification.** Both cold runs for each mode produced byte-identical receipts against ROM `91df14a710e3…` with Node 25.9.0. Live recorded 1,952 settled samples and stepped recorded 3,602, with zero cartridge memory writes in either mode. Sixteen JavaScript checks and five symbol and HTTP checks passed, including rejection of both historical receipts and a stale model definition.

Run from the workspace root with Node 22 or later and Python 3. Each WASM replay starts its own loopback server on an available port.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/live-replay.mjs
node mine/tests/preview/handoff-replay.mjs
```
