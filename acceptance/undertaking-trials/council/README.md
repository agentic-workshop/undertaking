# ONO-166 · Ordinary Warden and city ownership

The playable charter caps Chapel offerings at two Tonics and idle upkeep at $2 per ward shift. The ordinary Warden route won on all **1,024** matched deeds at a median of **shift 28**, the same as classic. The Estate route reached full ownership and Warden on **626 of 1,024** deeds, compared with **1,024** under classic rules and **86** in the first, cap-three trial. Early office raised the playable result to **708**. Nearly every Estate House still owned a majority of Saint Orra. [Both trial matrices](matrix.csv) · [Paired changes](paired.csv)

## Playing the routes

Each fresh House signs the Growth Note after the opening lift wreck, repairs the lift, commissions Home and Red galleries, takes the Red lease and walks to Saint Orra. The signed 51A7 House restores the two original SRAM slots through the native journal codec at shift 11 with $277 and both galleries already built. Every branch follows native travel, orders, receipts, report delays, incidents and the Sleeper clock. Fresh branches select the rule mask before the wreck. Signed branches apply it after restore and preserve existing seam stock. [51A7 journal](../../undertaking-balance/pad/visits/shift-11.sav) · [Host policy driver](council.c)

| Route | Player orders |
| --- | --- |
| Warden | Lease three workshops, study, repair and canvass to gain support, buy a Seal, Glass and Coil, stand for office and pay all three Warden offerings. Take public works shifts when cash is short. |
| Estate | Lease all four workshops, buy the cheapest eligible adjoining block, repair and restore ward support, and buy rite goods as they become available. Take public works shifts to fund the leases and wait for receipts on later shortfalls. Leave acquisition when the buyable catalog is complete or the clock reaches the reserve for finishing. |
| Acquisition only | Buy the full catalog or continue until expiration. Spend the rite budget on acquisition, without paying for election or reserving the summit journey. Stop as soon as all deeds are owned. |
| Early election | Play the Estate route and stand when eligible after the natural awakening. Continue acquiring deeds until the shorter travel-and-rite deadline. |
| Warrant | Hire and assign the same Red officer under both opening strategies. Compare the manual Red gallery with a player-signed steward warrant. Leave the officer in place and follow the Estate route. |

The Warden route takes no additional blocks and makes no Chapel visit. The Estate routes try to stock Tonics against the quoted cost of six offers and protect $50 during routine restocks. On approaching the deadline they buy available stock and make a trip only if the inventory can extend the reserve after travel. Each accepted offer adds five crisis shifts. The estate route reserves the ascent quote plus six shifts before office. Finish requires more than the ascent quote plus two shifts, because the first two answers themselves use shifts. [Rites and Chapel orders](../../../mine/campaign/sleeper.c)

The primary policies sell legal lots of each raw good from shift 22, rechecking inventory and the shelf on later city shifts. Holding all raw goods and adding $256 on city arrival are separate controls. The $256 is test capital credited outside receipts. Market stock, inventory, mail and the crisis clock follow native orders and the world simulation. The campaign tests prices and title eligibility at settlement. [Exchange settlement](../../../mine/campaign/trade.c) · [Street orders](../../../mine/campaign/streets.c)

The matrix runs both main policies against every subset of the five rules. Mask bits are 1 for Exchange depth, 2 for Chapel escalation, 4 for idle estate upkeep, 8 for slower mature seams with longer new reserves, and 16 for steward permits. The main opening deliberately commissions both galleries by hand to match signed 51A7. Its steward comparisons repeat all outcomes and order signatures across the other sixteen backgrounds. The fresh Warrant route measures a legal use of that option. Ownership is the four workshops and all eligible blocks, usually 124 to 128 addresses. The separate whole-map majority uses all 143 cells. [Rule definitions](../../../mine/campaign/trial.h) · [Warrant settlement](../../../mine/campaign/trial/steward.inc)

## Ordinary victory

With natural funding and raw sales, the Warden route won on **1,024 of 1,024** deeds for every mask and on **128 of 128** held-out deeds. Classic and combined runs both finished at a median shift 28. Work shifts after arrival rose from a median of three to five, and the median cash low allowing for order spending fell from $6 to $2. Once they carried a Seal and stood with three qualified wards, their books and provisions sustained the ascent. The combined charter also won every no-sale Warden run. Without raw sales, its median finish was shift 34 and final cash was $19. [Trial matrix](matrix.csv)

All ranges below show the 10th and 90th percentiles around the median, in the order low / median / high.

| Ordinary Warden | Leases | Finish shift | Final cash | Cash low with order spending |
| --- | ---: | ---: | ---: | ---: |
| Classic, sell samples | 3 | 27 / 28 / 28 | $170 / $273 / $391 | $0 / $6 / $13 |
| Combined, sell samples | 3 | 27 / 28 / 28 | $46 / $105 / $171 | $0 / $2 / $7 |
| Combined, hold samples | 3 | 31 / 34 / 38 | $10 / $19 / $28 | $0 / $1 / $4 |

## Acquiring the city in the first trial

The first trial capped Chapel offerings at three Tonics and upkeep at $3 per idle ward shift. On natural funds the market rule alone cut median first raw proceeds from $255 to $172 on the Estate route. Every deed still reached both objectives. Mature seams alone cut median pit receipts from $212 to $134 on those routes and also preserved both objectives everywhere. The Chapel and estate rules were the main sources of the combined pressure. At cap three, the Chapel rule alone increased median Tonics offered from 20 to 45 and median Tonic spending from $493 to $1,100. Upkeep alone withheld a median $1,113 from ward earnings. In combination, poorer cash flow forced earlier stops, so the separate costs do not add directly. [Trial matrix](matrix.csv) · [Matched effects by rule](paired.csv)

| Estate rules, $0 extra | Warden | Full ownership | Both | Whole-map majority | Median addresses | Median final shift | Median cash |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Classic | 1,024 | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,241.50 |
| Exchange depth | 1,024 | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,156 |
| Chapel | 671 | 390 | 379 | 1,024 | 115 | 176 | $885.50 |
| Upkeep | 954 | 959 | 952 | 1,024 | 126 | 164 | $149.50 |
| Mature seams | 1,024 | 1,024 | 1,024 | 1,024 | 126 | 165 | $1,145.50 |
| Steward permit available | 1,024 | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,241.50 |
| Chapel and upkeep | 252 | 162 | 149 | 1,024 | 109 | 154 | $47 |
| All five | 228 | 86 | 86 | 1,019 | 102 | 146 | $48 |
| All five, $256 extra | 310 | 251 | 231 | 1,024 | 115 | 155 | $47 |

The combined Estate count splits into 86 with both goals, 142 Warden-only, zero ownership-only and 796 with neither. Of the 796, **794 ran out of crisis shifts** and two reached the 210-shift study cap. None died from an unsuccessful ritual answer. Their purses at stopping ranged from $22 to $75 between the 10th and 90th percentiles, with a $48 median and a $0 median cash low after accounting for order spending. The combined route recorded 19 cash refusals, eight Tonic cash refusals and seven Tonic stock refusals at the median. On 941 deeds it reached a Chapel decision at which the Tonics on hand could no longer cover travel and protect the reserve. For 644 runs the first missed ascent window met the vote condition as the blocking test and for 150 it was the surety cash test. The driver uses the live order preconditions when it diagnoses a deadline. [Summary by rule mask](matrix.csv)

The acquisition-only policy shows how expensive that second objective can be. With all five rules, it reached full ownership on 545 deeds, with median cash of $22 at its stopping point. It could leave out purchased rite goods, the $36 bond, vote recovery for the election and the summit reserve. An early election gained full ownership with a Warden ending on 130 deeds instead of 86, but reduced total Warden endings from 228 to 175. It elected 698 Houses. Many had lost the remaining ascent window by the time they stopped buying. Extra capital lifted the early-election result to 465 for both outcomes. The strategy improves some purchase schedules while introducing a deadline risk. [Paired policy results](paired.csv)

## Acquiring the city in the playable trial

The 2 / 2 combined Estate run started with a median $26 at city arrival on shift 7, against $33 on the same shift under classic rules. Its opening cash was $7 at the 10th percentile and $67 at the 90th. It collected a median $134 from the pits and $2,403.50 from the wards. It spent a median $754 on Tonic, paid $806 from rent in upkeep, and met a median eight cash refusals and 13 Tonic stock refusals. The median Tonic cash refusal count was zero. The all-rule Estate outcomes were **626 both, 40 Warden-only, 22 ownership-only and 336 with neither**. There were 357 clock deaths and one study cap. Among the missed ascent windows, the live condition that first blocked the player was votes on 327 deeds and surety cash on 30. [Playable trial matrix](matrix.csv)

| Playable Estate comparison | Wardens | Full ownership | Both | Median owned | Median final shift | Median cash |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Classic | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,241.50 |
| Exchange depth | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,156 |
| Chapel escalation | 1,024 | 1,024 | 1,024 | 126 | 164 | $939 |
| Upkeep | 1,013 | 1,015 | 1,013 | 126 | 163 | $441 |
| Mature seams | 1,024 | 1,024 | 1,024 | 126 | 165 | $1,145.50 |
| Steward permit available | 1,024 | 1,024 | 1,024 | 126 | 163 | $1,241.50 |
| Chapel and upkeep | 877 | 892 | 869 | 126 | 164 | $126 |
| All five | 666 | 648 | 626 | 125 | 164 | $57 |
| All five, hold samples | 411 | 324 | 305 | 115 | 164 | $48 |
| All five, $256 extra | 954 | 961 | 951 | 126 | 156 | $228.50 |
| All five, early election | 729 | 722 | 708 | 126 | 158 | $65 |
| All five, early election and $256 extra | 965 | 971 | 962 | 126 | 150 | $247 |

An acquisition-only House took the full catalog on 972 of 1,024 playable deeds. The early-election strategy reached both targets on 708 deeds against 626 under the usual schedule. It reached a Warden ending in 729 cases against 666. The signed 51A7 replay and variant ledgers record how spending and report balances shifted even when the same objectives were met. [Rule effects and policy pairs](paired.csv) · [Signed and named ledgers](named.csv)

## Clean controls and the signed House

The unchanged archived R8 driver and the current trial build with classic terms returned identical rows on 8,256 native replays. The new driver also matched that driver's classic no-sale Estate order signatures and ledger fields in all 1,032 relevant cases. It reproduced the published **1,016 of 1,024** full catalogs with Warden under that policy. Letting the same policy sell pit samples brought the classic count to 1,024. Under combined terms the no-sale Estate control reached both targets on 75 deeds, versus 86 with sales. The no-sale control reached 277 Warden endings in total against 228 with sales. [Archived Chapel study](../../undertaking-balance/chapel/README.md) · [Control ledger and hashes](qa.json)

| Signed 51A7 | Addresses | Election shift | Final shift | Final cash | Tonics used | Ending |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Warden, classic | 3 | 24 | 27 | $598 | 0 | Warden |
| Warden, either combined charter | 3 | 24 | 27 | $358 | 0 | Warden |
| Estate, classic | 126 | 147 | 150 | $1,719 | 16 | Warden |
| Estate, first trial | 126 | 147 | 150 | $57 | 30 | Warden |
| Estate, first trial, hold samples | 120 | 155 | 158 | $26 | 30 | Warden |
| Early election, first trial | 126 | 93 | 146 | $130 | 26 | Warden |
| Estate, playable | 126 | 147 | 150 | $396 | 28 | Warden |
| Estate, playable, hold samples | 126 | 147 | 150 | $129 | 28 | Warden |
| Estate, playable, $256 extra | 126 | 147 | 150 | $652 | 28 | Warden |
| Early election, playable | 126 | 93 | 146 | $476 | 24 | Warden |

The signed first-trial Estate House received $2,059 from its wards, with $1,062 deducted as upkeep. It used 30 Tonics over 14 accepted offerings and finished with nine crisis shifts. The playable House paid $716 in upkeep and $782 for 35 Tonics. It took office with $372. The raw-selling Estate route reached the same catalog and closing shift under all three charters. The signed House's existing purse and two operational galleries give it a different starting position from the fresh Houses. [Signed and named ledgers](named.csv)

## Steward and signed mail

The fresh Warrant policy retained a Red officer in the manual and permit cases. With other trial rules off, it completed 666 of 1,024 signed permits. All 1,024 Houses finished both goals in either arm. In the first combined charter it completed 247 of 1,024 permits. All remaining permits reached review. The manual Red-gallery comparison reached both goals on 183 of 1,024 with the other first-trial rules active, against 85 with warrants. The playable comparisons gave 836 with the manual gallery and 647 with warrants. As in the first trial, 247 playable permits completed and 777 reached review. This comparison includes the real commissioning timing, officer service and ability to lose a warrant before construction. [Warrant and manual pairs](paired.csv) · [Permit states](matrix.csv)

The figures use actual remittances. Ward receipts reconcile gross work and frontage rent against upkeep and cash still in envelopes or awaiting dispatch. The pit figure is post-arrival mine-origin cash, including the ordinary overflow premium if applicable. The trial records differences between a pit's last received fault and its underlying fault separately. The first combined Estate route saw mismatches at five time-bearing order boundaries at the median and unsettled cash at nine. It computes election surety using the signed books and records the amount an immediate fault reading would have required. The sampled elections did not change bond under that comparison. [Letter dispatch and delivery](../../../mine/campaign/letters.c) · [Signed surety](../../../mine/campaign/sleeper.c) · [Ledger fields](named.csv)

## Calibrating the playable charter

The cap comparison changes the ceiling on Tonics per accepted offering and the maximum deduction per idle ward shift. The first three blocks retain their upkeep exemption. One Tonic pays for each offering on the first paid visit, two on the second, up to the selected cap thereafter. A ward starts paying $1 at its fourth block, and another dollar for each two more blocks up to the cap. A scheduled production batch exempts that ward's shift. All other combined rules remain active. Counts below use ordinary funds and the same 1,024 deeds. All six cap pairs retained 1,024 ordinary Warden endings and 128 held-out ordinary Warden endings. That route does not reach either pressure point. [Calibration results for each cohort, rule and purse](calibration.csv)

| Chapel / upkeep caps | Estate strategy | Wardens | Both | Whole-map majority | Median owned | Median shift | Median cash | Clock deaths / study cap |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 / 3 | Stand after buying | 228 | 86 | 1,019 | 102 | 146 | $48 | 794 / 2 |
| 3 / 3 | Early office | 175 | 130 | 1,019 | 109 | 146 | $47 | 847 / 2 |
| 2 / 3 | Stand after buying | 317 | 213 | 1,019 | 112 | 155 | $43 | 705 / 2 |
| 2 / 3 | Early office | 332 | 298 | 1,020 | 115 | 151 | $45 | 690 / 2 |
| 3 / 2 | Stand after buying | 371 | 209 | 1,022 | 109 | 159 | $57 | 653 / 0 |
| 3 / 2 | Early office | 424 | 394 | 1,022 | 122 | 156 | $56 | 600 / 0 |
| 2 / 2 | Stand after buying | 666 | 626 | 1,022 | 125 | 164 | $57 | 357 / 1 |
| 2 / 2 | Early office | 729 | 708 | 1,022 | 126 | 158 | $65 | 293 / 2 |
| 3 / 1 | Stand after buying | 614 | 353 | 1,024 | 113 | 172 | $279 | 406 / 4 |
| 3 / 1 | Early office | 712 | 659 | 1,024 | 125 | 165.5 | $290 | 309 / 3 |
| 2 / 1 | Stand after buying | 987 | 984 | 1,024 | 126 | 166 | $342.50 | 35 / 2 |
| 2 / 1 | Early office | 988 | 986 | 1,024 | 126 | 159 | $360 | 34 / 2 |

| Chapel / upkeep caps | Estate Wardens / both, held out | Early office Wardens / both, held out | Both on Estate with $256 extra, 1,024 sampled |
| --- | ---: | ---: | ---: |
| 3 / 3 | 30 / 11 | 21 / 15 | 231 |
| 2 / 3 | 34 / 24 | 35 / 31 | 675 |
| 3 / 2 | 48 / 31 | 59 / 53 | 368 |
| 2 / 2 | 87 / 81 | 87 / 86 | 951 |
| 3 / 1 | 77 / 48 | 93 / 84 | 416 |
| 2 / 1 | 121 / 120 | 122 / 121 | 1,024 |

A 3 / 1 cap favors a richer estate with a tighter late stock schedule. A 2 / 2 cap kept median final cash under $100 on natural funds and gave more Houses both goals under either election strategy. A 2 / 1 cap restored both objectives on 984 of 1,024 ordinary purses, and the prepared purse restored them on every deed. Under Chapel and upkeep alone, the both count rose from 149 at 3 / 3 to 474 at 2 / 3, 377 at 3 / 1, and 1,016 at 2 / 1. Exchange depth and seams reduce the full charter's margin further. The full-order paths remain sensitive to when a House stands and whether cash or Chapel stock reaches its reserve first. [Calibration combinations and signed outcomes](calibration.csv)

The relative difficulty, refusal counts, holdings and balance results in this section depend on the compiled cap pair. The full factorial matrices compile explicit caps for both the first 3 / 3 trial and the playable 2 / 2 trial. Subsequent default changes leave both references reproducible. The unmodified classic replay uses neither ceiling. [Build flags](Makefile) · [Cap selection in the runner](run.py)

## Reproduce

From the repository root, use Python 3.12 or newer, Make and a C99 compiler. The runner builds the current model and the archived R8 reference from local source, checks the archived SRAM hash and keeps intermediate binaries and raw ledgers in a temporary directory. It uses the existing packed journal loader with no gameplay substitutions. The main sample traverses the 16-bit deed space from 0x9E37 with stride 40,503 and excludes the seven named deeds. The next 128 eligible deeds make up the held-out cohort.

```sh
python3 -B acceptance/undertaking-trials/council/run.py
python3 -B acceptance/undertaking-trials/council/run.py --trace signed estate 31 0 0
python3 -B acceptance/undertaking-trials/council/run.py --trace signed estate 31 0 0 --caps 3 3
```

The trace takes a hexadecimal deed or `signed`, the policy, the rule mask, the extra purse and whether to hold all raw samples. The default trace uses the playable 2 / 2 caps. Pass `--caps 3 3` to trace the first trial. The summary tables retain percentile tails and counts. Zero election or summit shift means the House missed that milestone. `--write` regenerates the evidence. The native and archived replays check the cash, mail and ownership ledgers, the campaign clock and all ending conditions before comparing result files. The suite also checks that where the two caps do not apply, both cap pairs replay exactly. These are results for the specified orders and deeds. [Reproduction runner](run.py) · [Audit hashes](qa.json)
