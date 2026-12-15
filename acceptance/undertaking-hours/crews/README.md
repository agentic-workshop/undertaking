# ONO-185 · Paid mine crews

**Edition** Undertaking, the House of Hours. The controller runs used deed `51A7`, PyBoy 2.9, and the battery cartridge with SHA-256 `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`.

| Check | Observed result |
| --- | --- |
| Hire and discharge | Back from the quote preserved the original accounts. Signing hired an idle hand for $3. Discharging that hand reduced the field bill from $8 to $4 and left the drill's post occupied. |
| Away shift, two idle hands | The pit paid $3. Its cash fell from $24 to $21. Ore, sales, coal and the field tick held steady. |
| Personal command, two hands | Reposting the drill restored extraction. Four units came out of the seam and the next payroll deducted $8 from the pit at its recorded deadline. |
| Two pits, one away shift | The original pit was in WRAM bank 3. Its idle hand cost $2, with no change in ore or coal. The staffed pit also paid $2 and sold three units of ore. Returning to the original pit restored its vacancy, and another 20 field ticks left its seam untouched. |
| Machine art | Moving the hand from the drill to the first tower changed that tower's machine tile from 140 to 141 at 1×. At 3× its pixels changed while the adjacent vacant tower matched its earlier appearance. The decoded cell pixels matched the LCD captures. |

[Controller trace](native.json) · [Camera checks](camera.json) · [Hire quote](hire-quote.png) · [Vacant drill](vacant-starter.png) · [Post at 1×](post-moved-1x.png) · [Post at 3×](post-moved-3x.png)

The [host fixture](test.c) ran the production simulation, crew and fuel models with a minimal campaign fixture. Relieving the drill held its two buffered ore and two elapsed drill ticks for 32 field ticks. Reposting resumed the partly completed cycle and extracted two more ore after 16 ticks. The tower left a nearby threat at 10 HP while vacant, hit it down to 8 HP with a posted hand, and stopped scoring hits after relief. A two-hand bill with $2 in the till posted $6 to wages owed. An ore sale settled the arrears. Claim tests also covered staffing inherited rigs and towers, and preserving the tower assignment when a retired drill compacted the machine list. Both crew tabs and the hire quote passed the letterpress width check.

## Reproduction

Run from the repository root. `HOURS_ROM` points to the candidate with its matching `.noi` sidecar.

```sh
sh acceptance/undertaking-hours/crews/run.sh
python3 -B acceptance/undertaking-hours/crews/replay.py --rom "$HOURS_ROM" --out "$CREW_EVIDENCE"
python3 -B acceptance/undertaking-hours/machines/replay.py --mine mine --scene surface --out "$CAMERA_EVIDENCE"
```

The legacy single-mine simulation and combat fixtures also passed with strict C99 warnings enabled. The crew controller runs changed state through normal orders. The camera fixture added setup cash to fit the full equipment yard, then moved the hand through the controller. Testing covered host code and a native cartridge emulator. Physical handheld and browser checks were outside these runs.
