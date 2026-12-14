# A House short of repair cash

Deed `133E` reached shift 155 on the 2 / 2 trial cartridge with 125 of 126 addresses and $12. All four workshops were closed by raids. Both pits were faulted and no receipts were in transit. Repair quotes were $13, $17, $17 and $15. The Sleeper had yet to wake. [Playable 8 KiB journal](ordinary/cash-stall.sav) · [Glassworks repair card](ordinary/repair-at-stall.png)

The pad route starts a fresh deed with the Growth Note, opens both western and eastern faces at Home and Red, and builds the estate through ordinary leases, sales, provisioning, purchases and repairs. The native C census also reached 125 addresses, $12 and four closed workshops on this deed. It recorded different lifetime receipts. [Cartridge proof](ordinary/proof.json) · [Host study](../../council/census/README.md#following-unresolved-campaigns)

## Play both decisions

Open the saved journal with the 2 / 2 trial ROM. From the title, press **A**, then **A** for **Resume the House**. Saint Orra opens with Exchange at F7 selected.

1. Press **Select**, **Up** three times, then **A** for **Run the works**.
2. For the waiting route, press **A** twice on **Run one shift**. For the paid route, press **Down** twice, then **A** twice on **Work the quay +$9**. Start each route from a fresh copy of the same journal.
3. Press **Select**, then **A** to return to the city map. Press **Left** four times, **Up** twice, then **A** to enter Glassworks at D3. Press **Down**, then **A** for **Service & patrols**. Press **A** to issue **Restore service $13**.

| Orders | Cash at 155 | Cash at 156 | Cash at 157 | Glassworks order at 157 |
| --- | ---: | ---: | ---: | --- |
| Two ordinary shifts | $12 | $12 | $12 | Refused for short funds. [Return card](ordinary/wait-repair-returned.png) |
| Two paid quay shifts | $12 | $21 | $30 | $13 paid, Glassworks open, $17 left. [Open works](ordinary/work-repair-cleared.png) |

One paid shift makes the $13 repair affordable. Both recorded routes spend two shifts before attempting the order. The repair itself spends no shift. [Wait receipt](ordinary/wait-receipt.png) · [Work receipt](ordinary/work-receipt.png)

The secondary `0341` visit deliberately spends $158 at the Exchange after the workshops close. Its shift-24 journal has $4 and a $9 Engine Hall repair at C4. Two waits leave $4 and the repair is refused. Two paid shifts reach $22 and the repair leaves $13. [Staged journal](staged/cash-stall.sav) · [Staged proof](staged/proof.json)

## Reproduce

Run from the repository root with Python, PyBoy 2.9.0 and Pillow. Use the trial cartridge with SHA-256 `4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924` and its adjacent `.noi` for route generation. The optional `--rom` selects their location.

```sh
export UNDERTAKING_TRIAL=1
cash=acceptance/undertaking-trials/journeys/cash
python -B "$cash/play_cash.py" "$cash/replay-133e" --seed 133E
python -B "$cash/play_cash.py" "$cash/replay-0341" --seed 0341 --stage
python -B "$cash/verify_cash.py" "$cash/ordinary"
python -B "$cash/verify_cash.py" "$cash/staged"
```

The verifier uses only the ROM, saved battery and literal four-frame pad holds. It verifies every recorded LCD pixel and the exact 8,192 battery bytes. The two comparison routes each boot with a fresh copy of the visit. [Pad tape for 133E](ordinary/pad.json.gz)
