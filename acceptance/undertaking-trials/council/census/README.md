# ONO-166 deed census

Every ordinary Warden run succeeded across all 65,536 fresh deeds. The playable 2 / 2 charter kept the median victory at shift 28 and lowered the median final purse from $272 to $104. Under the same charter, the Estate route finished with both Warden and full ownership on 41,073 deeds. It held a majority of the whole map on 65,518. The census keeps the established 210-shift study limit for those comparisons. [Census proof](proof.json)

## Ordinary Warden

The route leases three workshops, earns three qualified wards, secures the Seal, Glass and Coil, and takes public works shifts as needed to finish the Warden rites. It buys zero blocks and makes zero Chapel visits. The 2 / 2 and 3 / 3 combined charters give identical ledger rows for this route on every deed.

| Charter and sale orders | Warden endings | Earliest / median / latest shift | Median final cash | Median cash low | Deeds that hit $0 | Median public works shifts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Classic, sell samples | 65,536 | 27 / 28 / 29 | $272 | $6 | 6,893 | 3 |
| 2 / 2, sell samples | 65,536 | 27 / 28 / 35 | $104 | $2 | 15,750 | 5 |
| 2 / 2, hold samples | 65,536 | 28 / 34 / 44 | $19 | $1 | 24,175 | 11 |

Every ordinary run recorded a cash refusal. The median rose from three refusals in classic to six in the playable charter and thirteen when holding samples. Deed `5391` is the sole 2 / 2 sale-route finish at shift 35. The House reached $0 during an order, stood at shift 31, and completed with $25 and 24 crisis shifts. The three strategies had zero clock deaths, rite deaths and unfinished runs. [Ordinary ledger distributions and endpoints](proof.json)

## Full city ownership

Full ownership means all four workshops and all buyable blocks, a catalog of 124 to 128 addresses. The whole-map majority counts all 143 cells. The finish shifts in the following table refer to deeds that achieved both outcomes. The outcome columns report all 65,536 deeds per row. An active campaign at shift 210 can appear in either ownership-only or neither.

| Charter and strategy | Both | Warden only | Ownership only | Neither | Both finish shift, earliest / median / latest | Median final cash, all deeds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Classic Estate | 65,536 | 0 | 0 | 0 | 137 / 163 / 183 | $1,237 |
| 2 / 2 Estate | 41,073 | 2,431 | 1,512 | 20,520 | 138 / 163 / 209 | $57 |
| 2 / 2 early office | 45,345 | 1,509 | 809 | 17,873 | 138 / 158 / 207 | $63 |
| 2 / 2 Estate with $256 extra | 60,545 | 128 | 846 | 4,017 | 133 / 155 / 207 | $229 |
| 3 / 3 Estate | 5,216 | 9,553 | 314 | 50,453 | 138 / 151 / 209 | $47 |
| 3 / 3 early office | 8,085 | 2,908 | 450 | 54,093 | 138 / 151 / 209 | $46 |

The playable Estate reached full ownership and Warden on 35,919 deeds that missed the combined goal at 3 / 3, and lost it on 62 deeds that had reached it. Standing early under 2 / 2 gained both outcomes on 6,315 deeds and lost them on 2,043. The early route gained the office while provisions and votes were available, and sometimes spent the remaining ascent window buying blocks. The prepared purse gained both on 21,737 and lost them on 2,265. Changing when the House can spend cash also changes when it buys land, stands and travels. The $256 is experimental opening capital credited on city arrival, outside ordinary income. [Matched outcome transitions](proof.json)

The playable Estate recorded 21,919 clock deaths and 113 active runs at the study limit. Among the clock deaths, the first missed ascent window had a failed vote condition on 20,393 deeds, a surety cash shortage on 1,517 and insufficient travel time on nine. There were zero deaths from rite answers. Deed `0083` reached Warden on shift 105 with 71 of 128 addresses. Deed `161B` reached both on shift 138. Deed `F272` reached both on shift 209. [Deadline examples and counts](proof.json)

## Following unresolved campaigns

The 210-shift cutoff is part of the study. Separate replays lengthen that limit while retaining native crisis timing and the same orders. Of the 113 playable Estate runs still active at shift 210, 70 reached Warden by shift 300, including 39 with every deed. Another 32 reached a clock ending. Those results stay separate from the 210-shift totals. [Cutoff follow-up and deed list](proof.json)

Of the eleven still active at shift 300, deed `949D` received income from its operating workshops and reached both outcomes at shift 312. The other ten reached shift 1,024 with the same deeds, cash, receipts and repair count they had at shift 300. All four workshops were ruined, the House had zero qualified wards, and the Sleeper had yet to awaken. The acquisition policy kept waiting after cash refusals, leaving those Houses with only $2 to $16 and no incoming cash. The same eleven deeds reached this point with early office as well. [Waiting controls](proof.json) · [Workshop income and faults](../../../../mine/campaign/shifts.c)

| Deed active at shift 300 | Addresses at 300 | Result while waiting through shift 1,024 | Shift with both after taking public works |
| --- | ---: | --- | ---: |
| `0341` | 111 / 128 | Active | 355 |
| `133E` | 125 / 126 | Active | 325 |
| `5F66` | 126 / 126 | Active | 322 |
| `76BA` | 126 / 126 | Active | 319 |
| `949D` | 124 / 124 | Both at 312 | 311 |
| `9566` | 109 / 124 | Active | 355 |
| `CABC` | 104 / 126 | Active | 362 |
| `E039` | 126 / 126 | Active | 318 |
| `E518` | 124 / 124 | Active | 319 |
| `E8BB` | 124 / 124 | Active | 319 |
| `FDC7` | 128 / 128 | Active | 311 |

Each recovery resumes the exact shift-300 state and uses a $9 public works shift on a cash refusal. Both goals followed on all eleven playable Estate deeds after two to 25 additional work orders. The same response also restored both goals for the two prepared-purse stalls. For each 3 / 3 Estate strategy, ten of the 63 shift-300 cases later reached both while waiting. Taking public works in those 63 cases reached both on 60, reached Warden only on `7C05`, and ended on the crisis clock on `5A1D` and `C1C5`. Public works, repairs, canvassing, purchases, election and the rite all settle through the native campaign. [Recovery ledgers](proof.json) · [Public works and repairs](../../../../mine/campaign/estates.c)

## Earlier cohorts

The complete sweep includes the earlier 1,024 sampled, 128 held-out and seven named fresh deeds. The published signed shift-11 House remains in the council study. The current executable reproduced 63 summary fields in each of 36 accepted rows across the applicable cap and policy selections, including outcomes, cash, shifts and the distribution of refusals. The complete sweep covers every fresh deed for these ten scripted order sequences. [Council study and signed House](../README.md) · [Census controls](proof.json)

| Strategy | Both, sample of 1,024 | Both, held out 128 | Both, all 65,536 |
| --- | ---: | ---: | ---: |
| Classic Estate | 1,024 | 128 | 65,536 |
| 2 / 2 Estate | 626 | 81 | 41,073 |
| 2 / 2 early office | 708 | 86 | 45,345 |
| 2 / 2 Estate with $256 extra | 951 | 117 | 60,545 |
| 3 / 3 Estate | 86 | 11 | 5,216 |
| 3 / 3 early office | 130 | 15 | 8,085 |

## All six cap pairs

The calibration census covers Estate and early office with all five rules active, natural opening funds, and raw sales. Each arm contains 65,536 fresh deeds. The 2 / 2 and 3 / 3 rows use the main census. The four additional cap pairs contribute another 524,288 native runs. The calibration evidence records all four outcome categories, total Wardens, full catalogs and whole-map majorities for the census and both earlier cohorts. [Six-cap census](caps.json) · [Earlier calibration](../calibration.csv)

| Chapel / upkeep | Estate, both | Early office, both | Median final cash, Estate / early office |
| --- | ---: | ---: | ---: |
| 2 / 1 | 63,364 | 63,703 | $338 / $352 |
| 2 / 2 | 41,073 | 45,345 | $57 / $63 |
| 2 / 3 | 12,980 | 17,763 | $43 / $45 |
| 3 / 1 | 25,132 | 43,458 | $270 / $288 |
| 3 / 2 | 14,009 | 25,595 | $56 / $57 |
| 3 / 3 | 5,216 | 8,085 | $47 / $46 |

Every cap pair gained combined outcomes with early office. At 3 / 3, that strategy reached Warden on 10,993 deeds, down from 14,769 on the Estate route, while more of its Wardens had finished buying the city. The 2 / 1 pair gave both outcomes on 63,364 Estate deeds and still had 145 active runs at shift 210. The 2 / 2 pair left a median of $57 in the Estate purse, with a whole-map majority in 65,518 cases. [Full six-cap results and controls](caps.json)

## Reproduce

Run from the repository root with Python 3.12 or newer, Make and a C99 host compiler. The sweep uses at most three workers. It keeps the compiled executables and the 655,360 census rows in a temporary directory. `proof.json` preserves exact counts, representative deeds, percentile bounds and hashes. Numeric distributions list the minimum, nearest-rank 10th percentile, median, nearest-rank 90th percentile and maximum. A matched transition row is the starting outcome and its columns are the resulting outcomes in the listed order.

```sh
python3 -B acceptance/undertaking-trials/council/census/run.py
python3 -B acceptance/undertaking-trials/council/census/run.py --write
python3 -B acceptance/undertaking-trials/council/census/caps.py
python3 -B acceptance/undertaking-trials/council/census/caps.py --write
python3 -B acceptance/undertaking-trials/council/run.py --trace 5391 warden 31 0 0
```

The census executable calls the existing council policies against the native C model. The same order assertions verify timing, cash, inventory, ownership, signed reports and rites. The raw digest for each cap pair hashes the complete CSV shards in deed order and includes each shard header. The standard runner compares regenerated evidence byte for byte. [Census driver](census.c) · [Reproduction script](run.py) · [Native order policies](../council.c)
