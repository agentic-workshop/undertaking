# Pit Books saved shifts

Open [Saved-shifts.html](Saved-shifts.html) in a browser. The file contains the cartridge, player and seven signed journals and works offline.

Move Left or Right to browse. Press **B** to see the objective and **A** to take a copy of that visit. At the title choose **Enter**, then **Resume**. On a keyboard use the arrow keys, **Z** for A and **X** for B. The book icon has directions, controls and an optional expected result. Save in the game, then export from the book to keep your progress. Reload the file to choose a different signed shift.

| Visit | Decision |
| --- | --- |
| **0 · Nine Bells** | Run one shift and then three. Compare the two order receipts with the dated pit statement and the Ichor in the warehouse. |
| **11 · Two pit accounts** | Compare the signed statements for Red Abbey and Nine Bells. Ride to Saint Orra and use the House balance to judge what you can afford. |
| **22 · The Council bid** | Open the late campaign visit to buy the Seal, check which wards still count and restore the third vote. |
| **23 · Physic Row idle** | Run one shift and then three at dry Nine Bells while Physic Row has no steward. Check the receipts and warehouse stock. |
| **23 · Physic Row at work** | Repeat those orders with Miss Finch in charge. Follow the Ichor she uses and the Tonic that arrives. |
| **24 · Mount Orra** | Open the optional ending visit to compare the three paths using the goods your House has acquired. |
| **145 · The full register** | Open the optional late campaign visit and press A+B to inspect all 126 held addresses. Restore three ward votes, then review the Council's surety. |

The shift 0 account comparison covers reserves and warehouse stock on Pit Books and Surveyor's R8. The saves at shifts 11, 22, 24 and 145 came from the R8 two-mine campaign. At shift 145, the signed House holds all 126 purchasable addresses in the 143-address city and starts with zero live Council votes. [Ore and cargo through one and three shifts](../../shifts/README.md) · [R8 controller ledger](../../../undertaking-balance/pad/ledger.json) · [Full city campaign](../../../undertaking-balance/pad/land/README.md) · [Two-mine returns](../../../undertaking-balance/returns/README.md) · [Working capital](../../../undertaking-balance/capital/README.md) · [Council and ending costs](../../../undertaking-balance/power/README.md)

## Read the Nine Bells receipts

After one shift, the pit shows `Pit statement  Sold 3  Ichor +1`. After three more shifts, the order screen shows `3 shifts  Sold 9 ore  Ichor +3`. **Sold** totals ore sold during the order. The signed number beside Ichor is the net change in warehouse stock after any automatic workshop use, overflow sales and mail deliveries during the order.

The separate **Pit statement** is dated for the last signed shift. At shift 4 it shows **Sold 3** and **Brought 1 Ichor** for that shift. **Warehouse now** shows the current stock of four Ichor. **Ore at drills** has fallen from 46 to 34 across both orders. [Verified receipt and statement text](native.json)

## How warehouse Ichor declines

Both shift 23 journals start at dry Nine Bells with $541, five Salt, five Ichor and no Tonic. Run one shift and then three in each visit. The mine sells zero ore in both cases. With Physic Row idle, the Ichor delta is `+0` on both receipts and the warehouse still holds five Ichor at shift 27. With Finch on duty, the receipts show `Ichor -1` and `Ichor -3`. Each batch of Tonic uses one Salt and one Ichor. At shift 27 the warehouse holds one of each ingredient. Finch made four Tonics. One reached the warehouse, two are in a letter and one is waiting for dispatch. [Paired receipt and dispatch evidence](../../orders/tonic/README.md)

Both Tonic journals were earned from the R8 deed 51A7 shift 22 save by playing the unchanged Pit Books ROM `6de07564`. Purchases, appointments, travel and signing used the cartridge controls. Finch's appointment is the only difference in the recorded opening accounts, with the same shift, cash and goods in both copies. [Starting save and routes](../../orders/tonic/README.md)

## Emulator checks

Offline Chromium reproduced all 46 native 160 × 144 LCD captures at their original controller timings. The check exported all seven original saves and played each route. The shift 4 export matched the native signed journal byte for byte. The ordinary player's journal and backup recorded zero writes. The direct-file touch check resumed every visit with its native LCD image and verified the distinct first receipts in both shift 23 visits. A second build produced an identical player. [Browser results](browser.json) · [Native controller routes](native.json)

The player contains exactly one copy of the candidate ROM. Its signed visits are ordinary 8 KiB version 5 battery journals. The browser loads them in a private per-tab store using the existing cartridge boot and save controls. [Cartridge and source hashes](browser.json) · [Journal hashes and sources](scenes.json)

## Reproduce

Use the final Pit Books ROM, symbol file, pixel face and offline player in `mine/build/campaign/`. With Node 22.24.0, PyBoy 2.9.0, Pillow and Playwright Chromium installed, run the following from the repository root.

```sh
v=acceptance/undertaking-pit-books/release/visit
out=$(mktemp -d)
python3 -B "$v/native.py" --out "$out/native"
node "$v/build.mjs" --native "$out/native" --output "$out/Saved-shifts.html"
cmp "$out/Saved-shifts.html" "$v/Saved-shifts.html"
cmp "$out/native/native.json" "$v/native.json"
python3 -B "$v/check.py" --player "$out/Saved-shifts.html" --native "$out/native" --out "$out/browser"
```
