# ONO-153 · Exchange depth in Undertaking

On the recorded 51A7 journey, one order turned 21 retained Ichor into **$399** on shift 22. The Exchange already held eight. The House went from $323 to **$722** while the clock stood still. The mines had already supplied cash dividends, so the same excavation also delivered a sizeable second source of spending money. The shelf ceiling limited how many pieces the buyer could accept. Every accepted piece still received the first piece's $19 bid. [Before signing](ichor.png) · [R8 receipt](../pad/lcd/sale.png) · [Signed journal](../pad/visits/shift-22.sav)

Wider price bands for finished goods preserved the reason to keep samples. The four-unit raw and sixteen-unit finished case cut the recorded sale to **$208**. At shift 42 across 263 deeds, its median raw liquidation was **$655**, compared with **$604** for the same mines plus city wages and **$901** for a manual manufacturer. Applying four-unit bands to every good also cut the actual sale to $208, but pushed the manufacturer down to $552. The width for finished goods determined whether making goods remained worth an owner's time in this trial.

## Exact sale and capacity

| Rule | Recorded 21 Ichor | House after signing | Last Ichor bid | Prepared 91 Cinder |
| --- | ---: | ---: | ---: | ---: |
| R8 flat | $399 | $722 | $19 | $819 |
| Bands of 8 for all goods | $317 | $640 | $9 | $294 |
| Bands of 4 for all goods | $208 | $531 | $4 | $238 |
| Bands of 4 raw and 16 finished | $208 | $531 | $4 | $238 |

The 51A7 quote test transcribes the public stock, quantity, $21 ask, $19 bid and House cash from the actual play at the moment of sale. The host fixture runs that sale against native R8 first. The audit verifies the recorded cash and inventory against the tape ledger. It also verifies the archived journal's file hash and slot CRC, then checks the post-sale shelf of 29 on shift 22. The separate Cinder capacity fixture starts with eight on the public shelf, 99 held and a $9 R8 bid. A 92-piece sale is refused in full, 91 pieces fill the shelf, and a new order is refused with eight still held. Six normal shifts later that fixture still has 99 on its shelf. [Play ledger](../pad/ledger.json) · [Native Exchange](../../../mine/campaign/trade.c)

The candidates keep R8's ask and spread calculation. Each unit has a marginal bid based on the number of pieces already on the public shelf as that unit arrives. The usual raw restock level is eight, or eleven for the town's industry good. Finished goods use restock levels of three for Glass and Tonic, two for Coil, and one for Seal. The bid stays at the R8 level below this reference stock and through the first band above it. The following bands pay the base less its integer quarter, the integer half of the base, and the integer quarter of the base. Any positive bid pays at least $1. The last band extends up to the existing 99-piece ceiling. A zero R8 bid still closes the counter.

For a $19 base bid and eight pieces on the Ichor shelf, eight-unit bands pay eight at $19, eight at $15 and five at $9. Four-unit bands pay four at $19, four at $15, four at $9 and nine at $4. Round each marginal bid before multiplying by the number of pieces within its band. This gives the same total and final state for a signed lot and for repeated single sales on the same shift. A purchase can reduce the public shelf, but it pays the native ask, which remains above every marginal bid on that shift.

A quote can add at most four runs of equal-priced pieces with byte-sized counts and bids and a 16-bit total. The purse check uses the same calculation and needs division only if payout headroom cuts through a run. Shelf depth uses a field already saved in R8. A cartridge version would need to replace the current `Each × Quantity` preview with the first bid, last bid and exact proceeds. A receipt can reconstruct the opening shelf from the final shelf less the signed quantity, as the current UI reconstructs the holding and purse. This trial compiled and measured on the host. Cartridge fit and redraw cost remain unmeasured. [Candidate arithmetic](depth.inc) · [Current Exchange page](../../../mine/campaign/exchange.c)

## Matched campaigns

All seven reference deeds and 256 additional distinct deeds run through the same clock. The five two-pit policies use the ONO-143 Growth Note opening, the East gallery and Shaw at Home, then the Red lease, gallery and best available officer. They arrive in town and follow the same orders up to the decision at shift 22. The bare WORK control takes the original pit directly to town and takes paid shifts. The script matches R8's shift-24 hold and bare WORK cash with the prior results on all seven reference deeds. [Opening and control policy](../returns/README.md) · [Published checkpoint rows](../returns/reference.csv)

| Rule | First raw proceeds, shift 22 | Liquidate, shift 24 cash | Liquidate, shift 42 cash | Stagger, shift 42 cash | Maker, shift 42 cash | Maker batches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R8 flat | $382 | $781 | $905 | $905 | $1,062 | 20 |
| Bands of 8 for all goods | $292 | $669 | $746 | $749 | $709 | 12 |
| Bands of 4 for all goods | $203 | $576 | $655 | $665 | $552 | 6 |
| Bands of 4 raw and 16 finished | $203 | $576 | $655 | $665 | $901 | 17 |

All table entries are medians. At shift 22 the two-pit House has a median $350 and 48 raw pieces before any branch sells. Holding raw goods and taking no paid jobs ends at $424. Replacing each of the 20 town WAIT orders with WORK ends at $604, including exactly $180 in wages. The bare WORK control ends at $447. Cash excludes held stock, property value and outstanding notes. R8 control rows agree across all four compiled executables.

- **Liquidate.** Sell all legal raw stock each shift from 22 through 42, including new deliveries. In the four-unit raw cases, it out-earns the wage branch on 194 of 263 deeds. The zero-time first sale remains a source of opening cash even when the total falls.
- **Stagger.** Sell only at the full first bid each shift until the final checkpoint, then sell the legal remainder. Lower early proceeds buy a modest later advantage. Four-unit raw bands produced a median $72 on shift 22 and $665 by shift 42. Staggering beat immediate liquidation by the deadline on 168 deeds. Above ordinary restock levels, the existing market only clears one unit at a third-bell tick when the good is the current trade draw. That rarely opens a new full-priced band quickly. The trial uses that native clearing and restock cadence throughout.
- **Manufacture.** Purchase and fit the real Glassworks or Tonic lease at shift 22 or as soon as affordable. Choose Tonic when the House initially holds more Ichor than Cinder, otherwise choose Glass. Pay for the lease, one Glass part and the twin socket. Repair affordable faults. Each shift before 42, try one native hand batch when its exact outlet proceeds exceed the ask for ingredients bought plus the current marginal bid forgone on ingredients already held. The first-unit bid is a conservative opportunity cost for a large stockpile. Sell the produced pieces immediately, retaining unused raw stock. This runs the same timing policy for all four rules. In the mixed-width case the manufacturer used a median 29 retained ingredients. It cleared more cash than the wage branch on all 263 deeds and more than immediate raw liquidation on 262. The narrow bands for all goods cleared more than wages on 23 deeds.

The seven reference deeds show how much the outcomes vary even with the same choices. This table uses the fresh host campaigns. The first row starts with $318 and 38 raw pieces on shift 22, following the prescribed Growth Note route.

| Deed | R8 raw / maker | All goods 8 raw / maker | All goods 4 raw / maker | Mixed widths raw / maker |
| --- | ---: | ---: | ---: | ---: |
| 51A7 | $753 / $961 | $663 / $654 | $607 / $539 | $607 / $834 |
| EC1C | $1,025 / $1,084 | $838 / $717 | $730 / $599 | $730 / $889 |
| FD10 | $954 / $1,109 | $782 / $760 | $690 / $595 | $690 / $949 |
| 0045 | $667 / $896 | $553 / $631 | $487 / $481 | $487 / $781 |
| 66D5 | $1,230 / $1,468 | $949 / $990 | $841 / $782 | $841 / $1,296 |
| 0000 | $1,088 / $1,215 | $898 / $841 | $790 / $729 | $790 / $1,070 |
| FFFF | $771 / $1,052 | $665 / $725 | $609 / $553 | $609 / $881 |

## Family freight

The separate freight fixture prepares a Tonic lease, two bottles and the funds for a direct line to the current tender's station. The native line purchase advances shift 21 to 22. It costs a median $39 across the same 263 deeds. Each branch starts on shift 22 and settles by shift 23. Compare an Exchange sale plus one paid shift with an invoice or a sponsorship. Each choice consumes one bottle. The comparison removes ordinary income received by the matching WAIT order. Freight quotes still use the native ask and route and draw down the House inventory without adding to the public shelf. The test checks that an invoice consumes the family's shared stamp and that the next bell releases it for a different destination. [Native tender rules](../../../mine/campaign/tenders.c)

| Tonic already on the public shelf | Retail plus one WORK | Invoice | Sponsorship |
| --- | ---: | ---: | ---: |
| 3 bottles, every rule | $30 | $35 | $18 and 1 vote |
| 19 bottles, R8 flat | $30 | $35 | $18 and 1 vote |
| 19 bottles, bands of 8 | $19 | $35 | $18 and 1 vote |
| 19 bottles, bands of 4 | $14 | $35 | $18 and 1 vote |
| 19 bottles, mixed widths | $25 | $35 | $18 and 1 vote |

Figures are medians. At 19 bottles, mixed-width sponsorship also pays more cash than the Exchange-only sale on 258 deeds. Using WORK in the same shift still gives the median retailer $25. The result measures the opportunity after the initial rail purchase. A fare premium by itself does not establish railway recovery. Each family's destination rotates and the tender consumes an ordinary shift.

## Reproduce the evidence

Run from the repository root with Python 3.10+, Make and a C99 compiler.

```sh
python3 -B acceptance/undertaking-balance/market/run.py
```

The test builds unchanged `trade.c` and three controlled substitutions in a temporary directory. It checks atomic refusals, all 10,000 shelf and warehouse pairs with varied purse headroom, all legal lot sizes from each starting shelf on each good against a succession of native single orders, a 16-bit receipt boundary, and same-shift round trips. Then it runs the fixed-shift comparisons, prepared freight and both recorded controls. The published JSON is checked byte-for-byte. Use `--sample 0` to run the seven reference deeds or `--write` to regenerate the default evidence. [Runner](run.py) · [Host scenarios](market.c) · [Results](results.json)

Mine dividends, signed mail, shop asks and clearing, creditor service, tenders and wages all run through the original model at source baseline `f70fa077efb3a06794d846ba279b871b59012aa1`. The manufacturer spends on a lease and repairs, and those orders also affect the shared campaign random stream. The ledger gives manufacturing sales and costs separately from House cash. The audit ends at shift 42 and uses one manufacturer cadence. It measures spending power and relative incentives. The clock at the council, ward costs and the difficulty of the ending require actual controller play with any candidate that moves forward.
