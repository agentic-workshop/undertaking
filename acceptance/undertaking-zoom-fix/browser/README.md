# Undertaking 3× browser retest

The fixtures load the shipped preview and Binjgb WebAssembly on a private loopback listener. The test host provides the DOM and an animation clock that advances by one emulated LCD period per frame. It exercises the same keyboard, freight tracker, state graph and handoff controls as the playable preview.

## Field motion and on-screen markers

The field replay takes the west-side Down step from (4,6) to (4,7). It counts uniform 160 × 128 field frames, checks the gauge rows, and looks for the full reticle at the destination. It compares the overlapping terrain after aligning the possible camera offsets. The destination check requires the shifted terrain because the old and new reticles project to the same screen coordinates on this pan. The settled camera and site readback has its own timestamp. A separate held Down+Right crosses the same threshold before a held Up+Left reverses course. Deliberate zoom entry has its own timeline.

The freight replays verify the cart and lift markers against native OAM in the overview, detail and mixed routes. The surface replay keeps the crane hook and truck visible at 3× and verifies their markers in live and stepped playback. The test also checks matching symbol, model and replay hashes and counts emulator memory writes.

The flashed `18b33391` baseline failed the field replay. The single Down tap produced 18 consecutive uniform field frames before the destination on frame 22. Holding Down+Right through the same threshold produced 15 uniform frames. The earlier Field Guide and Undertaking opening builds passed their live and stepped compatibility routes with zero memory writes. [Baseline field trace](baseline-regression.json) · [Legacy compatibility](legacy-compatibility.json)

The archived `bf573055` build showed a complete directional cue on frame 3 and the complete destination with matching camera and site readback on frame 7. The tap and both held directions retained the field and gauges throughout. During the tap, the old and moved views retained at least 99.3% of aligned field pixels and 98.8% of aligned subsurface pixels. [Exact motion and marker trace](field-motion.json)

## Freight, Codex and continuous playtest

The six overview, detail and mixed replays matched 110 starter ticks across live and stepped playback. Every starter and paid-gallery shipment sold six ore for $30. The title and pause Codex opened in both modes. Prime completed three routes, and the separate continuous runner completed one real-time cycle with 24 checkpoints and a return from seed 51A8 to 51A7. The normal preview resolved the archive by digest and served matching ROM, symbols, replay and model metadata. [Browser qualification](browser-qualification.json) · [Private cycle journal](continuous-playtest.json) · [Preview HTTP readback](public-preview.json)

## Reproduce

Run from the project root against the archived cartridge and its matching linker symbols, native record and state model.

```sh
archive=acceptance/undertaking-zoom-fix
export MINE_PREVIEW_REPLAY_ROM="$archive/cartridge/ono-sendai-mine.gbc"
export MINE_PREVIEW_REPLAY_ACCEPTANCE="$archive"
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/zoom-field-replay.mjs
for route in overview detail mixed; do
  node mine/tests/preview/zoom-replay.mjs "$route"
  node mine/tests/preview/zoom-replay.mjs "$route" --step
done
node mine/tests/preview/zoom-replay.mjs --compare "$archive"/browser/{overview,detail,mixed}-{live,step}.json
node mine/tests/preview/enrichment-replay.mjs --undertaking
node mine/tests/preview/enrichment-replay.mjs --undertaking --step
node --test mine/tests/preview/prime-playtester-replay.mjs
```

The normal preview entry point can select the archived evidence by ROM hash. The continuous runner uses the same archive and a separate private clock and journal.

```sh
python3 mine/tools/preview/serve.py --port 0 --rom "$archive/cartridge/ono-sendai-mine.gbc"
```

```sh
expected=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["rom"]["sha256"])' "$archive/integration/native-replay.json")
node mine/tools/preview/continuous-playtest.mjs --rom "$archive/cartridge/ono-sendai-mine.gbc" \
  --expected-sha256 "$expected" --cycles 1 --journal mine/build/playtest/continuous-zoom-fix.json
```
