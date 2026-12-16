# Build 001 steward baseline

Build 001 can carry out a signed construction order while the player works elsewhere. It finishes after the target is complete. The tested completed orders did not start a fresh project after a seam ran dry or repair a subsequent breakdown. An order that was still pending repaired damaged plant when it could pay for the work.

| Evidence | What it establishes |
| --- | --- |
| [Controller playtest](controller.md) | A player can hire an idle hand, sign Yield, travel, work paid jobs, and return to new workings. A matched no-hire trip stalls. Cartridge saves preserve the pending order, the away location and the finished workings. |
| [Controlled cartridge runs](simulation.md) | Unattended and in-person orders, paid and unpaid shifts, coal and labor controls, blocked work, exhausted faces, later failures, and a mine that builds while its state is archived. |
| [Build and debit ledger](build-ledger.md) | Construction coordinates, charges and results alongside physical changes. |
| [Player’s map changes](controller-map-diffs.json), [simulation maps](simulation-map-diffs.txt), and [simulation summary](simulation-summary.json) | Before and after mine arrays, machine condition, ore remaining, cash, and fault changes. |
| [Controller replay](controller-replay.zip) and [simulation replay](simulation-replay.zip) | Pad timing, native LCD images and observations. The simulation archive also contains the fixture runner and data checks. |
| [Independent verification](verify.py) and [receipt](replay-verification.json) | An emulator instance compares the replayed LCD pixels and the player’s cartridge save output. |

The [released ROM](../../undertaking-edition/release/undertaking.gbc) is the test target. The [Build 001 retail kit](../../undertaking-edition/release/Undertaking-Build-001-7ff2f4da.zip) supplies the player’s Practice 07 starting save. The controlled runs start from [First Shift lesson journals](../../undertaking-first-shift/lessons/checkpoints/). Read-only symbols decode the terrain, plant, ore and financial books. The recorded inputs advance the released cartridge. These observations establish results for these seeded journals and tested sequences.

From the repository root with PyBoy and Pillow installed:

```sh
python3 -B acceptance/undertaking-stewards/baseline/verify.py
```

## The player’s before and after

Both images use the same reticle position, column 11 at depth 8. The added drill is to the right. The result was already visible in Work Orders while the player was away.

| Nine Bells at shift 9 | Nine Bells at shift 15 |
| --- | --- |
| [![Mine before authorization](screens/gallery-before.png)](screens/gallery-before.png) | [![Mine after the return journey](screens/gallery-after.png)](screens/gallery-after.png) |

[Work order on return](screens/returned-completed.png) · [Gallery after cold resume](screens/gallery-after-restart.png)
