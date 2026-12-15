# ONO-224 · Mine operation on both clocks

The production model reconciled ore, coal, wages, mine cash, House receipts, and money still in transit. The native controller replay reproduced purchase and hand-hewing on the candidate02 battery cartridge, SHA-256 `eef7ce4a69220aec3b9f56cc071dd44d97395caa0c4bdd82c066a3b0ffdbe832`.

## Paired production model

Each pair shares deed `51A7`, the same route, standard ore rig, coal rig, surface boiler and tower, and $40 in pit cash. Command runs for 192 field ticks, long enough for two field payrolls. Away work runs for three 64-tick shift allowances. The model keeps rail service, political changes and random incidents out of the production comparison. It runs the actual field and away work, crew orders, freight, bank archives and receipts. With both rigs posted, another 12 units of saleable ore remained in freight after the command run.

| Crew and fuel state | 192 command ticks | Three away shifts |
| --- | --- | --- |
| One hand on the ore rig | $8 wages, 12 ore sold | $6 wages, 7 ore sold |
| Two hands on ore and coal rigs | $16 wages, 6 ore sold, 12 ore in freight | $9 wages, 6 ore sold |
| One ore post and three spare hands | $32 wages, 12 ore sold | $15 wages, 7 ore sold |
| Two hands, both posts vacant | $16 wages, no coal burned or ore cut | $9 wages, no coal burned or ore cut |
| Two posted hands, boiler cold and bunker empty | $16 wages, no ore cut | $9 wages, no ore cut |

In the two-post away run, the $40 opening till and $30 of ore sales settled as $28 in the pit, $9 in wages, $19 received by the House and $14 still in the post. The test checks physical ore in the seam, drill buffers, carts, lift, crane and truck. Coal is checked separately across the seam, its freight, the bunker and ignition debits. Coal never entered the crane or truck and produced no sales revenue.

With $1 in the till and $8 due under command, the crew drew $1 and booked $7 in arrears. A later truck sale cleared the arrears. With the same $1 till, the away shift paid $1 of a $3 bill, entered strike and drew no fuel. Four subsequent shifts added no debt. Paying the $2 arrears alone left the till empty and the next shift fell back into $3 arrears. Settling the arrears and moving $24 to the pit restored sales. Spare hands increased payroll even while the boilers were cold.

A vacant tower left a nearby threat at 10 HP under command. Posting a hand reduced it to 8 HP over the same 12 ticks. In the updated away model, a working posted tower with zero debt, $3 available for its two-hand payroll, and a working boiler lowered severity on 99 of 256 matched incident draws. Residual heat with an empty bunker gave the same protection as stored coal. A cold boiler, arrears, $2 in the till, a failed boiler, or a failed tower all gave the same incident severity as a vacant tower.

[Full model measurements](host.txt)

## Cartridge controller replay

The player earned and deposited working cash, opened the gallery at row 12, built its rail and coal drill, then hired and posted the second hand. The mine page showed 62 units of saleable ore with a separate coal seam of 21 units. The replay set the bunker and fire to empty and aligned the quarter count, then cloned that emulator state. The player used ordinary controls to buy and hew coal, take command and sign away shifts after the fixture.

- Four bought sacks cost the House $8 and one quarter. Four sacks hewn by the posted hand cost $0 and two quarters. Cancel from the purchase or hewing quote preserved the whole observed state. Neither signed order changed the pit till or saleable seam.
- After 150 ticks under command, either start sold six ore for $30 gross. The $8 payroll and $7 creditor payment left $15 of those proceeds in the pit. The bunker emptied with eight sacks still in freight. A second four-sack purchase restarted that freight, delivered 12 sacks to the bunker and sold six more ore.
- In one away shift, either start sold two ore for $10 gross. Three dollars paid wages and two paid the creditor. The House received $5 and the pit till stayed at $28. Two sacks burned and two were mined to replace them. The field tick did not advance.

[Native trace](native.json) · [Saleable reserve](saleable-ore.png) · [Cold bunker](cold-bunker.png) · [Buy quote](quote-buy.png) · [Hand-work quote](quote-hew.png) · [Cold with coal in freight](cold-freight.png)

## Reproduction

Run from the repository root. The host uses Node to generate the case tables in a scratch directory and a C99 compiler. The controller uses Python with PyBoy 2.9 and the battery ROM with its matching `.noi` sidecar.

```sh
sh acceptance/undertaking-hours/operation/host.sh
python3 -B acceptance/undertaking-hours/operation/replay.py --rom "$HOURS_ROM" --out "$OPERATION_OUTPUT"
```

The build emits Apple linker warnings for ROM-shaped packed tables when run on macOS. Physical cartridge and browser play were outside these checks.
