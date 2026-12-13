# ONO-156 · Standing orders at Physic Row

A serviced standing order earned **$310 more than raw liquidation** at shift 42 on the median matched deed and beat it on all 263 deeds. Fitted hand production earned **$49 more than delegation** on the median matched deed. Delegation saved **18 signed orders** at the median, with the same median eight visits for buying, selling or servicing. A stocked standing order left alone made a median of only three batches before inputs or damage interrupted it. [Matched results](results.json)

On the larger 1,031-deed run, standing orders earned $300 more than selling raw stock on the median matched deed and trailed it on seven deeds. The median cash gap to hand production was $50, with the same median 18 orders saved.

| Shift-22 to shift-42 policy | House cash at 42 | Tonic batches | Signed orders | Visits for trade or service |
| --- | ---: | ---: | ---: | ---: |
| Hold mining samples | $424 | 0 | 7 | 0 |
| Sell raw samples | $903 | 0 | 12 | 4 |
| Sell raw samples and WORK | $1,083 | 0 | 25 | 4 |
| Guest hand batches | $903 | 3 | 16 | 2 |
| Fitted hand batches | $1,249 | 20 | 47 | 8 |
| Fitted standing order, serviced | $1,202 | 19 | 29 | 8 |
| Fitted standing order, stocked once | $956 | 3 | 17 | 2 |

Figures are medians. Cash is the posted House purse after the final legal sale. It includes mine remittances and rent already received. Opening cash, pending mine remittances, the remaining Growth Note, and unsold stock have separate fields in the data. The median opening mine mail was $47. Tonic and workshop rent posted the shift they were produced while the owner remained in Saint Orra. Town rent could continue after the ingredients ran out. [Seven reference deeds](references.csv)

## What the hired officer changes

- The hand and staffed shops both buy the Physic Row lease, one Glass part and the Twin Phial. The fitted hand shop spent a median $72 up front, against $88 for the staffed shop. The selected officer is the strongest living, unhired candidate for the ward. Fee and roster order break ties. The appointment leaves the original mine postings alone.
- The Twin Phial gives two bottles per batch. Each uses one Salt and one Ichor. A leased hand batch takes zero shifts and has no processing fee. The staffed shop attempts a batch during each shift for $1. Its officer can prevent some shutdowns by paying for service from House cash. Staffed shops paid a median $19 in processing fees, $9 in officer-initiated repairs and $11 in owner repairs. The hand shops paid a median $13 in owner repairs.
- Hand production used the full allowance of 20 batches on every deed. The serviced standing orders ran on 4,996 of 5,260 shifts. Workshop damage accounted for the 264 missed shifts, and service at the next visit could resume the order. Staffed production matched hand volume on 105 deeds and beat hand cash on 41. It saved 16–20 signed orders per deed. The order count includes leases, hiring, appointment, standing instructions, paid repairs, trades, hand batches and time advances. A legal lot counts as one order. Actual button presses and menu time were outside the measurement.
- The stocked route returned only to sell at the deadline. It ran on 1,783 shifts. Missing Salt explained 1,218 idle shifts, missing Ichor 1,161 and workshop damage 1,098, using the first applicable blocker. The median unattended purse was $336 before its final sales, with six bottles on the shelf. It earned $43 more than raw liquidation at the median matched deed and $257 less than serviced delegation. One opening stock check saves visits, but unattended production still depends on arriving ingredients and the condition of the shop.

## When the warehouse Ichor falls

For a city WAIT with no other signed transactions, the change in stored Ichor equals **Ichor posted by mine reports minus successful Tonic batches** in the order. A one-shift order consumes at most one Ichor, and a three-shift order at most three. Mine shipments can contain several samples and can arrive on any intervening shift. If a report posts as much as the shop uses, the warehouse count holds. It rises if more arrives. Underground reserves and the ore count on a signed pit report follow different events. [Mine mail and warehouse receipt](../../../mine/campaign/letters.c) · [Production and shift sequence](../../../mine/campaign/trade.c) · [Shift execution](../../../mine/campaign/shifts.c)

| Deed and staffed order | Ichor before → after | Ichor posted | Salt before → after | Tonic before → after | Batches |
| --- | ---: | ---: | ---: | ---: | ---: |
| 51A7 WAIT 1, shift 22 → 23 | 12 → 11 | 0 | 3 → 2 | 0 → 2 | 1 |
| 51A7 WAIT 3, shift 22 → 25 | 12 → 9 | 0 | 3 → 0 | 0 → 6 | 3 |
| 51A7 WAIT 3, shift 25 → 28 | 9 → 9 | 0 | 0 → 0 | 6 → 6 | 0 |
| FD10 WAIT 1, shift 23 → 24 | 26 → 29 | 4 | 11 → 10 | 2 → 4 | 1 |
| FD10 WAIT 3, shift 22 → 25 | 27 → 28 | 4 | 12 → 9 | 0 → 6 | 3 |

The one-shift row on 51A7 begins at the same stocked state as its three-shift row. The Home signed report stayed at 61 ore while warehouse Ichor fell. The whole two-mine campaign sold nine underground units during the three shifts and posted zero Ichor samples. At FD10, mine post outweighed consumption on both order lengths. In the serviced route Ichor fell in 4,707 of the 4,996 one-shift observations that produced Tonic. It held in 33 and rose in 256. The six native three-shift windows per deed gave 1,561 production windows, with 1,387 falls, 53 unchanged counts and 121 rises. [51A7 stock trace](stock-51A7.csv) · [Cohort counts](results.json)

On 51A7, hand and serviced standing orders both made 40 bottles. Hand paid $73 up front, $294 for later ingredients and $11 for repair, then closed at $1,031. Staff paid $92 up front, $314 for ingredients, $20 in tariffs and $11 in officer repairs, closing at $978. The stocked order’s six bottles sold for $126. It closed at $753 after also selling its remaining raw samples, compared with $756 for raw sales alone. The fresh opening here is the ordinary two-gallery host route and begins the study at $318, with 12 Ichor and no Salt at shift 22. [51A7 ledger](references.csv)

## Replay and checks

Every arm opens with the same native Growth Note, Home East gallery and Shaw appointment, then the Red lease, East gallery and pit steward. The owner is already in Saint Orra before the shift-22 fork. Service visits occur at shift 22 and after each three-shift interval, with a final two-shift interval to 42. At each visit the fitted routes target enough warehouse inputs for the upcoming interval. Hand performs the planned batches at the visit. The standing order produces over the interval and sells its posted bottles at the next visit. The guest makes up to the same planned batch count only when the current Tonic bid covers purchases, the posted bid for consumed stock and the $4 fee. Raw-sale controls sell the legal lots at every visit. The fitted routes sell unused raw stock at the deadline. The stocked route tops up to three of each ingredient at the opening, preserves any excess already held, then advances time without any trade, repair or restocking until the closing sale. All routes except the explicit wage control pass time without taking paid jobs.

The settlements use native market prices, bid spread, scheduling and incidents. An order can change the later sequence of incidents and quotations. The harness therefore pairs on the deed and common starting state, records mine and shop cash separately, and checks each signed order using its actual receipt. It reconciles mine freight, sample packets and warehouse stock separately from Ichor and Salt consumption and Tonic output. It verifies refusals for a missing lease, officer, or ingredients, a damaged shop, and invalid wait length. Each native packed wait is replayed as individual one-shift orders and checked against the same final campaign state and installed ore. This qualifies the native host model running R8 from commit `f70fa077efb3a06794d846ba279b871b59012aa1`. Cartridge controls and LCD presentation require separate play.

Run from the repository root with Python 3.10+, Git, tar, Make and a C99 compiler.

```sh
python3 -B acceptance/undertaking-balance/physic/run.py
python3 -B acceptance/undertaking-balance/physic/run.py --sample 1024
python3 -B acceptance/undertaking-balance/physic/run.py --trace 51A7
python3 -B acceptance/undertaking-balance/physic/run.py --trace FD10
```

The runner exports the committed R8 mine tree into temporary storage and compiles the audit with the native flags. The default replay checks all published files and the hash of the 1,841 case rows. It covers 51A7, EC1C, FD10, 0045, 66D5, 0000 and FFFF plus 256 unique deeds selected by stride 40,503 in the 16-bit seed space. `--sample 0` summarizes the reference deeds alone. `--trace` writes per-policy receipts to standard output and the stock trace to standard error. `--write` regenerates the checked evidence. [Driver](run.py) · [Native-order harness](physic.c)
