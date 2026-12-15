# ONO-232 · Standing coal bids and strike restoration

The controller replay used the House of Hours battery cartridge, candidate03, SHA-256 `187d1f27d3e969b6afba408494f3d19f46f73347c74b49ab2e47aa4f8c1ed2af`. Every order and time advance used the controller. The separate host matrix ran against the current production source with the lift and crane eligibility checks added after that cartridge was built.

## Cartridge observations

| Check | Observed result on deed `51A7` |
| --- | --- |
| Cancel, set and revise | Back closed the unsigned review without changing cash, time, stock or authorization. Signing $1 and replacing it with $2 each used one quarter and spent nothing. The $1 ceiling displayed “Too high” against the $2 quote. |
| Withdraw, then sign | Withdrawal cost no time and kept the coal already on hand. Signing a $4 ceiling then closed the accumulated quarter. The bid waited for a low bunker. |
| Selected pit delivery | At shift 8 the bunker opened with one sack. The bid bought four at $2 each from the House purse. Away work burned two, paid $2 in wages, sold ore and left three sacks. The field clock held steady. |
| Cold load | A fresh emulator instance loaded the saved cartridge journal. It restored the $4 ceiling, three sacks, one fill, last price $2 and automatic spend of $8. At shift 10 the restored bid bought four more at $3, taking the register to two fills and $20 total. The owner withdrew the bid and subsequent shifts emptied the bunker without another purchase. |
| Archived pit delivery | With Red Abbey selected, Nine Bells drew its four sacks from a $4 House payment at shift 8. Its away payroll recorded $2. The active pit stayed Red Abbey and its own bid stayed off. |
| Joint strike order | Seven retained hands reduced the till to zero and left $4 in wages owed. The $28 combined order was refused with $16 in the House. After public works lifted the purse to $40, the order settled the $4 wages and put $24 in the mine. It advanced one quarter, left the House $12, and recorded no ore sale at signature. The next away shift paid its $8 payroll and sold ore. |

[Controller trace](native.json) · [Unsigned quote](unsigned-bid.png) · [First delivery](first-order-filled.png) · [Reloaded bid](restored-standing-bid.png) · [Joint restoration quote](joint-restoration-quote.png)

## Model checks

The same guard matrix ran for the selected claim and a claim in the archive. A staffed, connected rig over stock received coal with an empty bunker, an unfaulted boiler, lift and crane, exactly $2 in pit cash for payroll, and enough House cash to leave $12 after the bill. The clerk skipped a bunker with three sacks, a price above the ceiling, a $1 shortfall in either the local payroll or the protected House reserve, debt, vacancy, spent ore, a lost route, damaged equipment and a filed fault. Command and summit state suppressed bids. Two claims due at once shared the same House ceiling, so the first fill left $12 and the second skipped. The matrix isolated the delivery from production and checked that delivery left pit cash, wages, burn time and the current player receipt unchanged.

The combined strike order refused a $27 purse against its $28 quote without a partial settlement. A purse of exactly $28 cleared the $4 wage liability and transferred $24 to working cash. [Host measurements](host.txt)

## Paired balance study

The integrated balance rerun paired 1,031 manual and standing-bid routes. All 1,031 manual rows matched the archived baseline. In 512 held-out deeds, the signed $2 standing bids removed a median 17 manual fuel orders and 14 interventions. The paired median gained two ore and $12 in operating margin with $4 more fuel spend. Arrears fell from 41 deeds to three. At the final checkpoint, two pits remained productive on 139 bid runs and 170 manual runs. More pits were marked dry with bids. These are model results from the archived rerun. [Cohort results and method](../balance/README.md#standing-bid-in-the-game) · [Raw paired rows](../balance/standing-bid.csv.gz)

## Reproduction

Run from the repository root. The host compiles the model in a temporary directory using Node and a C99 compiler. The cartridge replay uses PyBoy 2.9 and requires the ROM's matching `.noi` file.

```sh
sh acceptance/undertaking-hours/colliery/host.sh
python3 -B acceptance/undertaking-hours/colliery/replay.py --rom "$HOURS_ROM" --out "$COLLIERY_OUTPUT"
```

The cartridge checks used an emulator. Browser and physical handheld checks were outside this evidence.
