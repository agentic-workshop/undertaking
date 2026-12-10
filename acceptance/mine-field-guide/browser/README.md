# Mine Field Guide browser replay

The live and stepped replays use the shipped preview in Binjgb WebAssembly. Both verify the loaded ROM, linked symbols and exact state model against the passing native replay. The Node harness supplies the DOM and animation clock and captures the emulator framebuffer. [Native replay](../integration/native-replay.json) · [State model](../model/manifest.json)

Both runs pause at tick 267 while a cart holds six ore from depth 9. Start → Up → A opens Info. Right and Left produce nine distinct page images and stop at the first and last pages. Every page preserves the simulation ledger and cart cargo, and the browser continues to show held custody with the handoff controls disabled. B returns to Pause, A reopens page one and Start resumes the same shift at tick 267 with the same reticle and camera.

Both runs sell six starter ore for $30 at tick 109 and six depth-9 ore for $30 at tick 313. The stepped run holds 16 custody stops, including transfers sharing one native frame. The live run records 7,246 settled samples and the stepped run records 7,216. Both observe zero emulator memory writes. [Live replay](live-replay.json) · [Stepped replay](handoff-replay.json)

Prime Playtester checks Start Info in each of its three routes and plays through the two seed changes back to 51A7. The final reset reaches shift 4 with zero emulator memory writes. [Playtester replay](playtester-replay.json)

The independent playtester completed its first cycle on the field-guide ROM and started a second. The enrichment loop stopped after six completed cycles and its 64 recent entries were saved locally in `mine/build/playtest/continuous.bfeb1caedf37.json`. [Continuous playtester handoff](continuous-playtester-handoff.json)

From the project root, run the checks below. To replay the prior enrichment release, set `MINE_PREVIEW_REPLAY_ROM` to its frozen ROM with matching `.noi` beside it and `MINE_PREVIEW_REPLAY_ACCEPTANCE` to `acceptance/mine-enrichment`.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/enrichment-replay.mjs
node mine/tests/preview/enrichment-replay.mjs --step
node --test mine/tests/preview/prime-playtester-replay.mjs
```
