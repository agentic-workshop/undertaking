# Council, workshop, forecast and summit controls

Run the host checks and the native replay from an isolated checkout.

```sh
make -C mine campaign-hours-check
sh acceptance/undertaking-shift-clock/controls/decisions/check.sh
sh acceptance/undertaking-shift-clock/controls/decisions/check.sh ../surveys/check.c
python3 -B acceptance/undertaking-shift-clock/controls/decisions/verify.py /tmp/undertaking-decisions
```

The native replay uses released v7 journals from First Shift and drives the game with ordinary pad presses. It checks the journal records after each route. The linked symbols allow assertions on the active game without writing its state.

The Clock Edition candidate includes the pit dial and the Council changes. The Hours linker verified 128 banks, 161 objects and 1,742 cross-bank calls. The restored journals were unchanged after all six native routes. [Host verdict](host.txt) · [Native trace](native.json) · [LCD captures](lcd/)

| Decision | Evidence checked |
| --- | --- |
| Glassworks canvass | At Shift 49 with $125 and Tremors 94, A opens the $14 quote. B preserves the ward, cursor, money, time and support. Signing moves support from 2/5 to 3/5 and closes one shift. A $9 receipt leaves $120 and awakening starts the 28-shift countdown. |
| Warden | Highlighting tribute and defiance changes the projected resolve. Glass, Coil and Seal cost 0, 1 and 2 resolve in the tested rite. The first two answers use one shift each. The third uses no shift. A separate run with one shift left shows the expiry warning and ends at zero time despite positive resolve. |
| Red Abbey | The owner supplies $24 for wages before the second check. The local forecast at Shift 32 has 52 quiet tickets in 64. New patrols quote 62. Recalling Miss Cato quotes 34, with zero repair authority. B leaves both orders unsigned. From Saint Orra, the forecast notes that patrol use can vary and hides the active patrol count and quiet total. |
| Glassworks batches | Two units of Salt bought in one lot supply two batches. After the first signature, the mill reports the finished batch and keeps the next batch highlighted. A opens its quote and the following A signs it. |

## Clock Edition routes

The [complete campaign](../../playtest/journeys/README.md) now includes a separate press on **Sign** after the Canvass quote. Holding A keeps the quote open. B returns to the selected row. The [worked campaign](../../playtest/first-shift/README.md) also covers the acknowledgement at awakening and a highlighted follow-up batch at the mill. The Guide covers the quote on pages 100, 105–106 and 111–112, repeated production on page 104, the time budget on page 119 and individual trials on pages 120–123.
