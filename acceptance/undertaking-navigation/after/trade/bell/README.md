# Quay job and the shift bell

In the `coil_and_quay` practice route, the House has $8 at shift 20. The quay review states that the job pays $9 and takes one shift; it warns that other shift activity can change the balance. After signing, the Exchange displays `Quay +$9 House $18`. Reopening the review displays House $18, but does not itemize the extra dollar.

The ROM trace records $1 in the rail-fares field before and after the job. Receipts rise by $10, expenses are unchanged, and the shift advances to 21. The implementation credits the $9 job in `estates.c`, then `campaign_next` in `shifts.c` calls `rail_shift`, which credits those fares in `rail.c`. For this checkpoint, the arithmetic is $8 + $9 job + $1 fares = $18. Other shift activity can change the result in other games.

From the repository root, with the PyBoy environment and a ROM with its adjacent `.noi` symbols:

```sh
UNDERTAKING_HOURS=1 PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay" \
/path/to/venv/bin/python3 acceptance/undertaking-navigation/after/trade/bell/trace.py \
  --rom /path/to/undertaking.gbc --out /path/to/output
```

The script replays the full route, asserts the observed balances and writes `report.json` with the ROM and checkpoint SHA-256 hashes. Screenshots are saved under `screens/`. Its fare field is internal diagnostic evidence, not an item shown on the quay review.
