# Protecting Red Abbey

Start from the signed `leases` checkpoint on deed `51A7`. The House is in Saint Orra at shift 9 with $5, and Red Abbey has a vacant stewardship. The route hires a steward, orders two patrol checks and installs a shaft lamp rail.

## Play from the checkpoint

1. Press **Select**, open **Works**, and scroll down to **Mines and wards**. Open **Red Abbey**. The **State** tab shows the last delivered report. Open `[i] Report age` to learn how mail works. Press **B** to return to the same row.
2. Run paid quay jobs to raise cash. Open **Select → Staff → Search the hiring hall**, then **Rail → Miss Cato**. Her retainer is $9. In Red Abbey’s **Risk** tab, open **Compare chances and cover**, then **Defences → Choose a steward**. The [appointment quote](assignment-quote.png) gives the four odds and her repair authority. The [holding sheet](ordered-and-filed.png) records the order immediately and keeps the earlier filed steward until the report arrives.
3. Travel to Red Abbey. Open the holding sheet’s **Risk** tab, then **Compare chances and cover**. The forecast shows when the next check is due. Press **Right** for **Defences** and open `[i] With patrol`. The [patrol quote](patrol-quote.png) costs $12 and covers two checks, including quiet ones. At Red Abbey it takes Wilds from 9 in 64 to 0 and Crime from 3 in 64 to 0.
4. Return to **Forecast → Fit works or equipment**. With the patrol in service, Darkness is the remaining exposure. The [$22 shaft lamp rail quote](lamp-rail-quote.png) takes it from 14 in 64 to 0 and shows that the iron shaft grille will be blocked. Sign, then scroll down in the holding sheet’s **Risk** tab to see the installed guard and the patrols left.
5. From Saint Orra, the [remote forecast](remote-forecast.png) includes the rail but leaves out the active patrol. Visit the pit to see the live patrol count. After both checks, the [cold register](cold-register.png) shows 16 Darkness guard and zero patrols. Reopen **Defences** to quote another patrol as the odds change.

## Native evidence

| Checkpoint | Shift | Observed result |
| --- | ---: | --- |
| `protection-post` | 15 | Five quay jobs fund the route. The confirmed appointment reduces all four quoted odds. The order shows Miss Cato while the earlier report still shows a vacancy. |
| `protection-patrol` | 16 | Travel takes one shift and refreshes the filed steward. Both paid forecasts match their quotes at the same shift. At this point the four live odds are zero. |
| `protection-exhausted` | 32 | Cold resume starts with both patrol checks. Red Abbey spends them on two quiet checks, at shifts 19 and 32. A $24 transfer at shift 19 keeps the crew paid through the second check. |
| `protection-check` | 32 | The lamp rail is built, the iron grille is blocked, and another patrol can be ordered. With the patrol spent, Darkness is 4 in 64 with the rail and would be 20 in 64 without it. The v7 battery is byte-identical to the previous checkpoint. |

The script checks the native Codex’s Mail, Post, Patrol and Protection entries and their exact return positions. It starts each stage at power-on, sends controller inputs, and reads cartridge state to verify the receipts, incident checks and journal. It ran in PyBoy 2.9 on candidate11 ROM SHA-256 `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`.

Run [play_protection.py](play_protection.py) with matching `OUT/leases/{book.sav,trace.json}` and the `.noi` alongside the ROM. The run writes the controller traces, 160 × 144 LCD captures and signed battery books to the four checkpoint directories.

```sh
python3 -B acceptance/undertaking-hours/journeys/protection/play_protection.py OUT --rom /path/to/undertaking.gbc
```
