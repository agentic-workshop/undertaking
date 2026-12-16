# Red Abbey lease and road replay

The baseline replay uses the integrated ROM `3e0a4c11` from [Navigation feedback and final reruns](../../README.md). It rechecks the two House paths left open in the [earlier study](../../../before/house/report.md). The [report](report.json) records the exact ROM, journal and capture hashes, the pad sequence, and the cash, clock and lease state.

## Baseline observations

On `a-second-mine`, Core → House → Campaign objective → Find Red Abbey opened the map on Red Abbey. The road took one shift and arrived at shift 10. On the arrival note, A opened the Holdings definition. B returned to the note and a second B returned to the selected lease row.

With $51 in the House, the $53 [lease review](lease-review.png) offered Sign. The review and Terms showed the price. They omitted the House balance and the $2 shortfall. B restored the selected lease row. Reopening and signing showed [Short of House funds](lease-refusal.png). One A opened the shift orders, where **Work a gang +$6** had a cancellable one-shift review. Back returned through the refusal to the selected lease row. Cash stayed $51, shift stayed 10, the quarter stayed 0 and Red Abbey remained unleased.

On `two-quiet-watches`, Select → Core Go → Region opened the map on the current mine. Both road quotes took one shift. Cancelling each quote from Terms returned to the destination marker and preserved the current location, cash and clock. The Journey and Terms showed the duration and arrival shift. Both omitted a fare line.

| Holding | Shift | Quarter used | House cash |
| --- | ---: | ---: | ---: |
| Red Abbey at resume | 16 | 2 | $88 |
| [Nine Bells](nine-bells-arrival.png) after the [outbound journey](nine-bells-journey.png) | 17 | 2 | $105 |
| [Red Abbey](red-abbey-arrival.png) on return | 18 | 2 | $105 |

## Corrected ROM

The replay passed on ROM `49d1a0f7`. With $51 on hand, the [lease review](fixed/lease-review.png) shows the $53 price, **House needs $2 more**, and **Find work $6 a shift**. A opens shift orders. Cancelling the job review and backing out restores the same lease review. B then restores the lease row. Cash, time and ownership stay unchanged throughout.

Taking the job raises House cash to $83 at shift 11. The [funded review](fixed/funded-review.png) shows $30 after payment. Signing spends $53 and one quarter of a shift. The replay returns to the owned Red Abbey with $30, both leases held and shift 11 still active.

Both directions show **No fare** in Journey and Terms. B returns to the selected map stop before departure. The completed route again reaches Nine Bells at shift 17 and Red Abbey at shift 18, with the same cash and quarter values as the baseline. [Journey](fixed/nine-bells-journey.png) · [Nine Bells arrival](fixed/nine-bells-arrival.png) · [Red Abbey arrival](fixed/red-abbey-arrival.png) · [Corrected report](fixed/report.json)

## Direct lease route

From Nine Bells, open Core → House → Campaign objective → Find Red Abbey. Open the [journey](fixed/direct/first-journey.png) and depart. On arrival, B closes **Another holding** and selects **Take the lease $53**. A opens the low-cash review.

1. On **Find work $6 a shift**, press A. Press Down twice to select **Work a gang +$6** and A to [review the job](fixed/direct/paid-job-review.png).
2. Press A to take the job. The [result](fixed/direct/work-paid.png) shows a $32 increase at shift 11. The $6 wage and a $26 remittance from Nine Bells take House cash from $51 to $83. The shift 10 statement carried the $26 and arrived during the job. House receipts rose from $161 to $193, with outlay steady at $110.
3. Press B once to return to **Take the lease $53**. Press A to [review](fixed/direct/funded-review.png) and A to [sign](fixed/direct/signed-lease.png). The lease price stays $53. The House has $30, both leases are held, and a quarter of shift 11 is used.

The [direct controller report](fixed/direct/report.json) records the state before and after payment, including the delivered Nine Bells statement.

## Repeat

Run from the repository root with PyBoy 2.9.0 and Pillow. Set `ROM` to the baseline ROM with its adjacent `.noi` and `OUT` to a new output directory. The replay loads the journals into memory and discards them on exit.

```sh
UNDERTAKING_HOURS=1 PYTHONPATH=mine/campaign:mine/tools/replay \
  python3 -B acceptance/undertaking-navigation/after/house/revisit/replay.py \
  --rom "$ROM" --out "$OUT"
```

Use `--expect-fix` with the corrected ROM to check the shortfall, the direct work link, a funded lease and the road fare label.
Add `--only lease` to replay the direct route on the corrected ROM. This writes under `OUT/direct` and preserves the cancellation and road replay evidence at `OUT`.
