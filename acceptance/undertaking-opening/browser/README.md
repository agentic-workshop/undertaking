# Undertaking browser replay

The live and stepped replays use the shipped preview and Binjgb WebAssembly. They verify the ROM, linker symbols and state model against the passing native replay. The Node harness supplies DOM and animation-clock shims and captures the emulator framebuffer. The in-app browser uses the same preview assets and a separate cartridge session.

Both replays exercise the cold cartridge title, all nine pages in the title and pause Codex, and the first seeded shift through the keyboard handler. They assert that title and title Codex report session zero with an empty freight graph and that the stepped URL waits for a pad press. They also verify the first sale, the paid row-9 freight route, marker alignment, held custody through the pause Codex and a same-seed reset.

Both runs hold the six-ore cart at tick 267 while the pause reader is open. The starter and row-9 shipments each sell six ore for $30 at ticks 109 and 313. The stepped run stops at 16 handoffs and verifies that transfers which share an LCD frame leave the emulator clock and framebuffer fixed. Both runs observe zero emulator memory writes. [Live replay](live-replay.json) · [Stepped replay](handoff-replay.json)

Prime visits the title reader and starts the first shift through native input. It then runs three routes, including the pause reader, and plays the seed sequence 51A7, 51A7, 51A8, 51A7. [Prime replay](playtester-replay.json)

The independent playtester is running the frozen cartridge in a private Binjgb session. The manual preview serves the same frozen cartridge on port 8772. Port 8771 still serves the Mine Field Guide release. [Continuous playtester handoff](continuous-playtester-handoff.json)

Run from the project root with the qualified ROM in `mine/build`.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
node mine/tests/preview/enrichment-replay.mjs --undertaking
node mine/tests/preview/enrichment-replay.mjs --undertaking --step
node --test mine/tests/preview/prime-playtester-replay.mjs
```

Set `MINE_PREVIEW_REPLAY_ROM` and `MINE_PREVIEW_REPLAY_ACCEPTANCE` to select a frozen ROM and its native qualification directory. Omit `--undertaking` when replaying the previous 64 KiB Mine Field Guide release.

The current bridge also passed both freight replays and all three Prime routes on that 64 KiB release. [Previous release compatibility](previous-release-compatibility.json)
