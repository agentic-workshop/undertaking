# From the Nine Bells accident to the Warden

I played the archived Surveyors cartridge from its title screen with Quill enabled. By shift 11 two pits had put **$277** in the House purse. From that point the same company could win quickly or stay in Saint Orra long enough to buy every available address.

| First journey | Keep buying, no Chapel | Keep buying, use the Chapel |
| --- | --- | --- |
| ![The first Warden ledger](lcd/score.png) | ![64 addresses on the plan](land/no-chapel/map-before-election.png) | ![All 126 purchasable addresses held](land/full/map-before-election.png) |
| Shift 27, $618 left | Shift 80, $849 left | Shift 151, $1,436 left |
| 4 workshops and 10 blocks | 4 workshops and 60 blocks | 4 workshops and 122 blocks |

The first journey was driven interactively through the LCD. I used the game’s controls, tutorial and existing test routes as a reference. I recorded the buttons before reading the accounts from memory. The two [long journeys](land/README.md) are scripted controller replays from the signed [shift 11 journal](visits/shift-11.sav). Their driver also reads campaign information to select legal orders. None of these runs edits RAM, uses paid work, injects cash or takes a second loan.

## How the first $277 was earned

| Point in play | House cash | What happened |
| --- | ---: | --- |
| [At the face](lcd/drill-info.png) | — | One crew, a boiler, a crane, a lift and a drill. Nine Bells starts with $44. The first fuel payment takes $2. There are 48 units of $5 Ironstone under the initial drill. |
| [Field tick 32](lcd/accident.png) | — | The lift fails before a sale. Two units have already been dug. The crew stops with $42, against a $52 drum and $12 fitting bill. |
| [Lady Vale’s repair note](lcd/terms.png) | $0 | Take $64 and owe $76, collected at one quarter of each sale. Sign and fit the replacement. The warehouse is empty. |
| [First truck](lcd/first-truck.png) | $0 | Six ore bring $30. The first collection takes $7, leaving $69 due. The pit has $55 after $8 fuel and $4 wages to date. |
| [Two drills](lcd/both.png) | $0 | Survey the eastern seam. It has 45 ore. Dig two $2 tunnels, then buy a $3 lamp, $4 rail and $12 drill. These $23 come from the mine till. |
| [First draw, shift 5](lcd/draw.png) | $99 | Nine Bells sold 36 ore for $180. The original $44 plus sales, less $24 fuel, $12 wages, $42 collected and $23 of construction, leaves $123. Draw $99 and retain $24. The [note](lcd/service.png) still has $34 due. |
| [Red Abbey, shift 6](lcd/red-abbey.png) | $38 | Hire Inez Shaw for $8 and post her at Nine Bells. Spend one shift travelling. The second lease costs $53. Its own till starts at $28. |
| [Red Abbey’s gallery](lcd/abbey-plan.png) | $19 | Sign the $23 gallery against House funds and draw $4 from the new pit. Enter the field and run both drills. |
| [Second draw, shift 11](lcd/red-draw.png) | $277 | The new crew sold 48 ore for $240. After $12 wages and $22 fuel its till has $230. Draw $206. Nine Bells has sent another $52, with $16 in the pipeline. |

The House’s first $361 in receipts is $99 + $4 + $206 in draws and $52 in delivered cash. It paid $8 for Shaw, $53 for Red Abbey and $23 for its gallery. The $277 is liquid cash. It excludes the two tills, outstanding remittances, seven Cinder and 14 Ichor. Nine Bells still owes $5. Opening a second gallery in person took 39 gestures between the [first truck series](lcd/truck.png) and the view of both faces. The second pit’s authorised East gallery took one quoted order.

## What the city asks of a rich House

| Shift | Decision | Cash afterwards |
| ---: | --- | ---: |
| 12 | Arrive with $277 and take the [Glassworks](lcd/glass-owned.png) for $32. | $245 |
| 17 | Sign five adjacent blocks for $47. The orders take five shifts and $142 arrives during them. | $340 |
| 17 | Buy the other three workshops for $124 without advancing the clock. Lend $26 to each of the other three families. | $138 |
| 22 | Buy five more blocks for $51. The advances mature. The [Council refuses](lcd/no-votes.png) two votes. Call in one favour and the [missing Seal](lcd/no-seal.png) becomes the obstacle. | $323 |
| 22 | [Sell 21 Ichor](lcd/sale.png) at $19 each in one order. | $722 |
| 24 | Study twice for $43. The Exchange now has a [Seal, Glass and Coil](lcd/wares.png). Buy all three for $103. | $626 |
| 24 | A [raid](lcd/ward-raids.png) has suspended the third vote. Restore service for $7. Pay the [Council bond](lcd/run-for-office.png) of $18. The Sleeper wakes. | $601 |
| 27 | Take the road to Mount Orra. Offer Glass, Coil and the same Seal in the three trials. Finish as [the Warden](lcd/resolution.png), with four resolve. | $618 |

The two crews sold 160 ore for $800 gross. The first pit earned $375, the second $425. Freight also brought samples that the House could sell separately. The [household accounts](ledger.json) close at $1,205 received and $587 paid. The House made no finished goods. The Council's requirements could be met through buying, lending and one service repair. The Exchange sale was the largest single receipt. The route would still have had positive cash at each subsequent decision if those $399 were withheld and all other outcomes stayed fixed.

The longer run exposes a different mechanism. **Ward rents supplied 94.6% of all new receipts after shift 11.** The pit statements eventually recorded a dry seam and a breach. By then, signing another block often increased the purse. The [comparison](land/README.md) isolates the extra time bought at Ash Chapel and counts purchases, votes, repairs and Tonics.

## Timing and verification

The game is the archived [R8 ROM](../../undertaking-survey/release/ce9aaf07/undertaking.gbc) and its paired symbol file, from commit `f70fa077efb3a06794d846ba279b871b59012aa1`. The first journey used PyBoy 2.9.0. [The tape](pad.tsv) records 434 gestures including ten A+B chords. Each gesture holds its buttons for four emulator frames. The 32,746 frames represent about 9 minutes 8 seconds of running machine time. The emulator stopped between batches for decisions. This is a measure of game time and inputs. The owner’s thinking time will differ.

The field runs one House shift per 64 eligible simulation ticks after fitting. Opening time precedes shift zero. Truck sales may precede their posting to the House. Travel and the shift menu run the remote crew model. Reading menus, buying workshop titles and signing loans can all take zero shifts. The active pit’s machine counters in the ledger are specific to the loaded pit. Its tick count therefore changes back to zero at Red Abbey. The House fields cover the whole campaign. Each pit's reserve and fault refer to its last signed statement. The pending cash column is an observer measurement.

Run from the repository root with PyBoy 2.9.0 and Pillow. The first command uses the archived files, checks 89 captured LCDs and three complete signed 8 KiB saves, and compares the ledger. The optional second command checks another build with the same R8 memory layout, allowing different pixels for the clarified books.

```sh
python3 -B acceptance/undertaking-balance/pad/replay.py
python3 -B acceptance/undertaking-balance/pad/replay.py --compare mine/build/campaign/undertaking.gbc
```

Use the [isolated player](../../undertaking-pit-books/release/visit/Saved-shifts.html) to try the decisions without disturbing an ordinary journal. The later saves contain the [city purchases](visits/shift-22.sav) and [election](visits/shift-24.sav).
