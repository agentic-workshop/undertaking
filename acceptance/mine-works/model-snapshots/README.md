# Mine Works state snapshots

The inspector uses production `game_frame` with a host joypad driver. A scripted pad sequence opens a shaft order while the returning lift carries the first six units of Grade 1 ore. The confirmation, cancellation, and commit each land at simulation tick 91.

| Capture | Observed state | Exports |
| --- | --- | --- |
| Confirm, frame 1376 | The quote is $8. Cash is $38, recorded project spending is $0, and the shaft ends at row 8. | [Graph](sink-confirm.md) · [JSON](sink-confirm.json) |
| Cancel, frame 1380 | B backs out of the confirmation and a second press returns to the field. The full world record and lift state match the confirmation capture. | [Graph](sink-cancel.md) · [JSON](sink-cancel.json) |
| Commit, frame 1378 | A charges $8 once and extends the shaft to row 12. The lift still has the same six ore, grade, position, phase and timer. | [Graph](sink-commit.md) · [JSON](sink-commit.json) |
| First sale, tick 109 | The six ore sell for $30. Cash is $54 after $8 for construction, $8 for fuel and $4 for wages. | [Graph](first-sale.md) · [JSON](first-sale.json) |
| Seed editor, frame 4 | Seed `0xbeef` is held at tick 0. | [Graph](seed-editor.md) · [JSON](seed-editor.json) |

Run from the project root.

```sh
capture_sink() {
  name=$1
  shift
  python3 mine/tools/inspect/snapshot.py --seed 0x51a7 \
    --input 1366:DOWN --input 1368:DOWN --input 1370:DOWN --input 1372:DOWN \
    --input 1374:A --input 1376:A "$@" \
    --json "acceptance/mine-works/model-snapshots/$name.json" \
    --graph "acceptance/mine-works/model-snapshots/$name.md"
}

capture_sink sink-confirm --frame 1376
capture_sink sink-cancel --input 1378:B --input 1380:B --frame 1380
capture_sink sink-commit --input 1378:A --frame 1378
capture_sink first-sale --input 1378:A --tick 109

python3 mine/tools/inspect/snapshot.py --seed 0xbeef --frame 4 \
  --input 1:START --input 2:DOWN --input 3:A \
  --json acceptance/mine-works/model-snapshots/seed-editor.json \
  --graph acceptance/mine-works/model-snapshots/seed-editor.md
```

[Inspector guide](../../../mine/tools/inspect/README.md)

The native ROM independently reproduced the quote, cancellation, $8 charge and unchanged loaded lift at tick 91, followed by the $30 sale at tick 109. The second cold boot used the recorded button-to-frame schedule and compared all five settled native state checkpoints. [Native replay](charged-sink-native-replay.json) · [Second boot verification](charged-sink-native-verified.json)

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python" \
  mine/tools/replay/verify_input.py \
  acceptance/mine-works/model-snapshots/charged-sink-native-replay.json
```
