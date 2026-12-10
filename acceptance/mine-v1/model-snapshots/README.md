# Mine state snapshot evidence

| Capture | Observed state | Exports |
| --- | --- | --- |
| Seed `0x51a7`, tick 250 | The lift is returning and threat slot 0 is advancing. The rail order at (11, 8) committed on frame 15. | [Graph](active.md) · [JSON](active.json) |
| Seed `0xbeef`, frame 4 | The seed editor holds the simulation at tick 0. | [Graph](seed-editor.md) · [JSON](seed-editor.json) |

Run from the project root.

```sh
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 250 \
  --input 1:RIGHT+DOWN --input 3:DOWN --input 5:DOWN --input 7:DOWN \
  --input 9:A --input 10:DOWN --input 11:A --input 12:DOWN --input 13:A --input 15:A \
  --json acceptance/mine-v1/model-snapshots/active.json \
  --graph acceptance/mine-v1/model-snapshots/active.md

python3 mine/tools/inspect/snapshot.py --seed 0xbeef --frame 4 \
  --input 1:START --input 2:DOWN --input 3:A \
  --json acceptance/mine-v1/model-snapshots/seed-editor.json \
  --graph acceptance/mine-v1/model-snapshots/seed-editor.md
```

The [inspector guide](../../../mine/tools/inspect/README.md) describes the
runtime fields and how to capture other seeds, ticks and joypad sequences.

Both commands reproduced all four exports byte-for-byte. A seeded restart
through joypad input changed the effective seed from `0x51a7` to `0x61a7`,
advanced the session ordinal to 2, and cleared the previous rail order.
The inspector failed on an unknown captured state and on a requested future
tick after the final input paused play. A host build with AddressSanitizer and
UndefinedBehaviorSanitizer captured seed zero at tick 65,535 on frame 983,025.
