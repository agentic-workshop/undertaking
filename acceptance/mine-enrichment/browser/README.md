# Mine Enrichment browser replay

The live and stepped replays load the same cartridge, linker symbols, native replay receipt, and state-model manifest. They execute the shipped preview against Binjgb WebAssembly under Node with DOM, audio, and animation timing shims. The harness observes cartridge memory at framebuffer boundaries and counts calls to Binjgb's memory-write API. [Native replay](../integration/native-replay.json) · [State model](../model/manifest.json)

Both modes finance a new east gallery from starter sales and use the normal pad controls to sink the shaft, excavate two columns at depth 9, add a lamp and rail, and place a drill. Memory readback verifies the two-cell cuts and surviving ore under the drill. The tracker follows that drill's load through an assigned cart, the lift, the crane, and the truck. The cart picker keeps the same slot selected when the cart unloads and releases its row. The ore markers agree with native sprite memory.

The stepped replay holds every transfer for the starter load and the depth-9 load. The starter crane and truck transfers occur on the same settled frame, so advancing to the second transfer preserves the framebuffer and makes no emulator calls. Both runs also check that Mine Status pauses the simulation, that restarting with the same seed clears the receipt, and that the selected turret graph follows the actual raising, flight, impact, and lowering phases with corresponding native sprites.

On ROM `bfeb1caedf37…`, the live and stepped reports each reproduced byte for byte across two cold runs. Live recorded 7,120 settled samples and stepped recorded 7,102, with zero Binjgb memory-write calls. Both followed six grade-one ore from (12, 9) to a $30 sale at tick 313. The stepped report records 16 custody stops, including the two starter transfers at tick 98. [Live report](live-replay.json) · [Stepped report](handoff-replay.json)

Run from the workspace root with Node 22 or later and Python 3. The preview server requires the qualified native evidence before either replay starts.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/enrichment-replay.mjs
node mine/tests/preview/enrichment-replay.mjs --step
```

The historical Mine Panels ROM and companion `.noi` can be selected explicitly with `MINE_PREVIEW_REPLAY_ROM` when running `live-replay.mjs` or `handoff-replay.mjs`. Its evidence remains available for comparison. [Mine Panels browser replay](../../mine-panels/browser/README.md)
