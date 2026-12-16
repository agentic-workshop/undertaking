# Finish the widow’s case before leasing Red Abbey

These three controller replays on the released Undertaking cartridge use deed 51A7. The coin routes start at the page 45 save with Haulage I. The bakehouse route starts at **Four ore sold**, reads the slate in town, buys one Cinder and opens the tally box without buying the patent. Both routes then finish **Bread on the Tally**, return to Nine Bells and rejoin pages 47–59.

## Finish the case and come home

At Nine Bells, check cash, coal and quarters used. Each road takes one shift. Nine Bells burns two sacks per working shift. **Compare the debt books** costs $3 and one quarter. The verdict costs $5 for coin or $3 for the bakehouse and uses another quarter. Allow fuel for another shift if those signatures ring the bell.

1. From Nine Bells, choose **Regional map**. Press Right once and Up once. Check **Saint Orra**, press A and choose **Set out**.
2. Press Select. Go to **Deed → Casebook & relics → Petitions → Bread on the Tally**. Choose **Compare the debt books → Sign → Return to the file**.
3. Read **Demand wages in coin** or **Guarantee the bakehouse** and sign one. Both award **Aster’s Blue Tally**. Choose **Inspect this heirloom** on the receipt to read the terms.
4. Press Select. Go to **Trade → Debts & advances → Opening agreement → Visit first pit**. Press A to review Nine Bells and choose **Set out**. At Nine Bells, **Mine works → Opening agreement** shows the current balance. Press B to leave the loan open. Rejoin page 47 and buy coal at **Hands, rigs and coal → Fuel locker → Buy coal x4**.

| Tested point | Haulage I and coin | No Haulage and bakehouse |
| --- | --- | --- |
| Leave after opening the box | Shift 7, 1/4, $39, five sacks | Shift 6, 3/4, $38, seven sacks |
| After signing the verdict | Shift 8, 3/4, $31, three sacks | Shift 8, 1/4, $44, three sacks |
| Arrive at Nine Bells | Shift 9, 3/4, $55, one sack | Shift 9, 1/4, $68, one sack |
| After the first $12 coal order | Shift 10, 0/4, $55, three sacks | Shift 9, 2/4, $56, five sacks |

Both return trips were affordable and the pit worked through them. The lift note was still $30 due on both arrivals. The coin route’s dated copy in town had shown $40. The early coin offer took the Pit Union from 50 to 57 and Eberl from 50 to 46. The bakehouse offer took them to 47 and 56 respectively. The coin route reached Union standing 65 after later paid work at Red Abbey.

## Lease Red Abbey and return directly

On the coin route, the first coal order closes the shift. Buy another four sacks before fitting the **FAST CART**, leaving seven sacks. The tested route sent $24 to the pit, fitted the cart, signed **Up to $3 per sack**, and chose **Work a gang**. The House saved at Shift 11, 3/4 with $51 and five sacks. On page 55, one refill and two more gangs gave $87 and three sacks before travel. The House paid $53 for Red Abbey at Shift 15. One gang there brought the first Cinder and $57 by Shift 16.

At Red Abbey, choose **Regional map**, press Right once and Down twice, then press A to review **Nine Bells**. Choose **Set out** for the one-shift road. The early verdict is already filed. Save at home before continuing.

| Return from Red Abbey | Nine Bells on departure | Nine Bells / Red Abbey on arrival | House on arrival |
| --- | ---: | ---: | --- |
| Coin after page 58 manual order | Seven sacks after paying $4 | Five / twelve | Shift 17, 2/4, $87 |
| Coin with the standing bid alone | Three sacks | One / twelve | Shift 17, 1/4, $91 |
| Bakehouse after page 59 Otto posting | One sack | Three / twelve | Shift 16, 3/4, $93 |

A standing bid checks the home bunker at the start of the shift. The coin route with three sacks made it home without replenishment. The bakehouse route hired Otto for $12 and posted him at Red Abbey with **Choose an appointment → Choose a working post → Red Abbey → Sign**. The signature left Shift 15 at 3/4. During the direct trip the standing bid bought four sacks at $1 each, and the boiler burned two. Keep enough House cash to buy four sacks at the quoted price and leave the $12 reserve. Check the bunker after every trip with low coal.

## Reproduce the runs

Run `python3 -B acceptance/undertaking-first-shift/lessons/early-widow/replay.py` with PyBoy 2.9.0. The replayer locates the ROM and both [starter journals](../checkpoints/) relative to itself. Use `--route coin-manual`, `--route coin-bid-only` or `--route bakehouse-otto` to run a single playthrough.

The [controller schedules](controller.json) include frame-stamped pad input, native LCD RGB checksums and the signed journal hashes. The [observations](observations.json) give the cash, fuel, standing and screen text at the recorded checkpoints. The replayer boots each signed result in a fresh emulator and uses **Enter → Resume the House**. The cold runs show the filing and heirloom intact and the lift note paid in full.
