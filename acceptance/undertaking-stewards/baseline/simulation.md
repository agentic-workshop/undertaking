# Controlled Build 001 cartridge runs

These trials advance the released ROM with controller inputs, reading its mine and ledger arrays through release symbols. The in-person run commissions a single job at Nine Bells. The unattended comparisons advance the books with **Work a gang** for a $6 House wage or **Run one shift** with no job wage. The field’s clock stays fixed during the tested book shifts. A further trial changes the active mine and reads Red Abbey’s archived arrays while the owner works at Orphan Hill.

## Controls and starting conditions

- **Nine Bells.** The First Shift lesson `a-spare-hand.sav`, deed `51A7`, starts in shift 2 with Inez Shaw, $27 in the House, $28 in the pit, and ten sacks of coal. The lesson gives the steward and spare hand. The cold-deed probe begins without them. Paid plan comparisons use the same lesson, posted steward, crew and bunker.
- **Red Abbey.** The lesson `two-quiet-watches.sav` starts in shift 16 with Cato assigned, $88 in the House, 17 cumulative ore sold and an empty bunker. Funding adds a $3 idle hand and buys 12 sacks at $1 each. That signature closes a shift, leaving ten sacks, 19 cumulative ore sold and $94 in the House after the bell. The standing bid is a separate order. At a ceiling of $4 a sack, it can buy up to four sacks at two or fewer in the bunker before work. The bid review quotes $28 for a full lot at the ceiling plus the $12 reserve. The receipt gives a smaller requirement at the prevailing price.
- **Orphan Hill.** The owner travels from the Red Abbey lesson and buys the lease for $69. In the matched funded controls, Cato transfers from Red Abbey and the owner hires one idle hand and signs the same standing bid before varying the order.
- **Deposits and books.** Sales are cumulative within each pit. Remaining ore is read from the deposit under each drill. The House balance may include other pits, wages and bell payments. The mandate’s running spend identifies construction charges; fuel, hire and payroll have their own charges. No-wage trials still pay mine labor costs.

[Coal delivery receipt](screens/coal-delivery.png) · [Standing bid quote](screens/standing-coal-bid.png) · [Exposed pit review](screens/exposed-pit.png)

## Matched results

| Holding and input | Construction or repair | Operating result |
| --- | --- | --- |
| Nine Bells, no plan, paid | Three starter machines and depth 8 stayed in place. | 8 → 19 sold. Last sale shift 8, strike shift 13. |
| Nine Bells, Thrift, Yield or Protection, paid | Each built the same east gallery and staffed drill at (12,8). $23 by shift 7. | 8 → 22 sold. Last sale shift 8, strike shift 13. The two drills still held 44 and 64 ore. |
| Nine Bells, Fuel, no wage or bid | Shaft reached depth 12 and gained a staffed coal drill at (8,12), $31 by shift 8. | 8 → 40 sold. Last sale shift 29, strike shift 34. The coal face exhausted with 23 ore left at the starter drill. |
| Nine Bells, no wage, matched standing bid | Yield built the same $23 gallery. The no-plan branch kept the original drill. | Yield sold 8 → 130, went Dry at shift 41 and had $295 in the House at the last observation. The no-plan branch sold 8 → 63 and ran dry first. |
| Red Abbey, empty bunker, paid | Yield replied **Bunker empty**, followed by payroll trouble. No new working installation. | 17 sold throughout 30 paid shifts, strike shift 31. |
| Red Abbey, paid, hired hand and 12 sacks | Thrift, Yield and Protection built the same $21 staffed drill at (12,8) by shift 21. Fuel built a $31 coal drill at (8,12) by shift 23. | Shallow plans sold 19 → 33; Fuel sold 19 → 29. Each was in arrears by shift 27. The Fuel drill finished after the bunker went cold and ended with 22 coal still underground. |
| Red Abbey, funded Yield and bid, no wage | Same $21 east installation. A later lift fault persisted through shift 77. | 19 → 147 sold. Lift failed at shift 53. East was depleted and the West rig still held 11 ore. |
| Orphan Hill, funded and paid, Thrift, Yield or Fuel | **Pit too exposed** blocked expansion. The pending orders repaired a boiler for $10 after the shift 39 raid and the lift for $12 after the shift 48 fault. | Original drill sold 3 → 87, Dry at shift 64. The funded no-plan branch stopped with 41 sold after the raid. |
| Orphan Hill, funded Protection, paid | One staffed turret for $16 at (8,8), completed on shift 20. | The shift 39 raid disabled the boiler. It was still out at shift 89, with 41 sold and 46 ore underground. |
| Orphan Hill, funded Protection then a fresh Yield, paid | A second $3 idle hire let Cato complete the $23 gallery and staffed drill at (12,10) by shift 26. | 3 → 67 sold. The same raid disabled the boiler through shift 90 despite coal and cash. |

After both Nine Bells drills ran dry, the player signed a second Yield order. The steward reused a hand from an exhausted rig, laid rails, cut gallery, and installed a third drill at (13,8) for $19 across shifts 42–44. Sales resumed at shift 44 and reached 173. The standing coal bid stayed active.

## In person and archived

**Order one job yourself** in Mine Works uses the same survey at the active mine. In the Nine Bells lesson, it cut (11,8) for $2 immediately, before shift 2 ended. House cash fell from $27 to $25, the pit till stayed $28, and no machine was added. The work record logged $2 with no standing mode. The alternative Yield route in the matched lesson paid $2 for the same cut at the next bell, then completed the lamp, rail, second cut and drill under the signed mandate. [In-person evidence](in-person-nine-bells/) · [In-person reproduction](in_person.py)

For the archived comparison, the owner signed Yield at Red Abbey, travelled to Orphan Hill and bought its lease. At the transfer, active mine and player location were Orphan Hill, while archived Red Abbey held three machines and 23 cumulative sales. On the second Orphan Hill gang shift, Red Abbey gained its fourth machine at (12,8). The archived count reached 69 sold after twelve shifts. Returning to Red Abbey showed the completed order and intact equipment with 77 sold after travel. The archive includes the inactive bank snapshots in `dormant-red/archived-mine.json`.

## Rerun selected fixture trials

Extract [simulation-replay.zip](simulation-replay.zip) into a scratch directory and set `BASELINE_CASES` to that absolute directory. From the repository root:

```sh
export UNDERTAKING_HOURS=1
export PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay"
export STEWARD_RUN_OUTPUT="$BASELINE_CASES"
python3 -B "$BASELINE_CASES/steward.py" a-spare-hand 2 natural
python3 -B "$BASELINE_CASES/steward.py" a-spare-hand 4 no-wage-long
python3 -B "$BASELINE_CASES/steward.py" a-spare-hand 2 bid-no-wage-long
python3 -B "$BASELINE_CASES/steward.py" two-quiet-watches 2 funded-bid-no-wage-long
python3 -B "$BASELINE_CASES/third.py" 2
python3 -B "$BASELINE_CASES/third.py" 5
python3 -B "$BASELINE_CASES/third.py" 6
python3 -B "$BASELINE_CASES/dormant.py"
python3 -B "$BASELINE_CASES/renew.py"
python3 -B "$BASELINE_CASES/diffs.py"
python3 -B "$BASELINE_CASES/verify_readouts.py"
```

The modes are 0 for no order, 1 Thrift, 2 Yield, 3 Protection and 4 Fuel. For Orphan Hill, 5 is the funded no-plan control and 6 adds a fresh Yield order after Protection. The extracted readout verifier checks the recorded results, physical layouts, ore and ledgers. The [independent verifier](verify.py) reruns the archived button timing and matches LCDs without using symbols to navigate.
