# ONO-203 · Paired balance trials

Mine-first and city-first both work from the signed repair deed. In 512 held-out pairs, mine-first leased Red Pit a median 9.5 shifts earlier and cut 107 more ore by shift 56. City-first obtained a vote 3.75 shifts earlier and kept $197 more in the House purse. It also completed 13 more public works shifts at the paired median. The larger closing purse followed a different allocation of player time and lower pit spending.

## Deeds and rules

The host compiled the House of Hours campaign, mine simulation, opening story, and four case dockets. Every run signed the Repair Note, fitted the broken lift through the real placement API, and opened the House with $0 in liquid cash, $42 in the pit and the deed's $72–84 founding liability. The observer sampled every closing shift during travel, field command, city work and signatures. The House ledger reconciled after every commitment and every close. All runs used the four Hours rules and no East warrant, prefilled stock, injected cash or altered incident draws.

Each of the 16 chart layouts contributed 32 calibration deeds and 32 held-out deeds, drawn without replacement. Seven reference deeds from prior trials add `51A7`, `EC1C`, `FD10`, `0045`, `66D5`, `0000` and `FFFF`. The baseline contains 6,186 runs on 1,031 deeds. The named difficult replays are calibration examples. [Baseline row data](baseline.csv.gz) · [Difficult deeds](difficult.csv) · [Order and shift trace](difficult.trace.gz)

| Orders followed | Ordinary financing | Funded financing |
| --- | --- | --- |
| Mine-first | Spend 192 working ticks at Home and withdraw available surplus. Lease Red Pit, sell a raw lot in Saint Orra, canvass the Glassworks and resolve The Six Coats. Answer pit faults, research Survey and Boilers, and issue a fuel mandate when affordable. | Use the same order book, stopping at Saint Orra to sign the Bank's $48 advance before seeking Red Pit. |
| City-first | Go to Saint Orra immediately. Buy and canvass the Glassworks, resolve Bread on the Tally, and lease Red Pit later. Sell raw stock and trade, produce and maintain the vote where the terms allow. | City-first with the same Bank advance at arrival. |
| Ignore Home's notice | Follow the mine-first opening and maintain Red Pit. Leave Home Pit's fault outstanding through shift 56. Try the same bounded repair procedure for eight more shifts. | |
| Wait in Saint Orra | Travel directly to the city, then wait until shift 56. Run no public works shifts and sign no further order. | |

Public works pay $6 away from Saint Orra and $9 in the city. These wages enter House cash. Crew wages leave the pit till, where a shortage can put the crew on strike. Travel and waiting continue the other systems. The same-deed comparison holds the starting chart, institutions, initial market and random stream constant. Different orders then consume different draws.

## Progress, cash and operations

The table gives held-out medians. Fractional values in the time columns are shifts. A productive pit recorded ore in the final four shifts.

| Route | City | Red deed | Red ore | First vote | Case verdict | Ore | House cash | Cash in transit | Crew wages | Fuel outlay | Productive pits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mine | 7.5 | 6.5 | 7.5 | 12 | 18 | 138.5 | $286 | $21 | $182 | $120 | 1 |
| Mine with note | 4.25 | 6.25 | 7.25 | 11 | 16.25 | 141 | $264 | $21 | $189 | $128 | 1 |
| City | 1 | 15 | 15.75 | 7.25 | 10.75 | 30 | $485.50 | $0 | $50 | $0 | 0 |
| City with note | 1 | 18.25 | 19 | 4.5 | 8.75 | 30 | $438 | $0 | $48 | $0 | 0 |
| Ignore Home | 7.5 | 6.5 | 7.5 | 12 | 18 | 107 | $347.50 | $0 | $154 | $80 | 1 |
| Wait | 1 |  |  |  |  | 17 | $66 | $0 | $26 | $0 | 0 |

- Every active route leased Red Pit, obtained a vote and closed its first docket in the held-out cohort. City-first was slower to lease Red on every ordinary pair and earlier to record a vote on 510 of 512. Both funded routes repaid $56 by shift 56. On same-deed city pairs the note bought 2.75 shifts on the first vote and verdict, delayed Red by 3 shifts, and reduced closing cash by $42. On mine pairs the note bought 0.75 shift on the vote and delayed Red by 0.25 shift at the median, with 353 of 512 Red leases later after the city detour.
- Every mine route lost its early Glassworks vote by shift 56. City-first retained it on 472 of 512 ordinary deeds and 477 of 512 funded deeds. Mine-first's private crossing verdict earned Ferry Sixpence and left median Chapel standing at 56. The city docket's public verdict earned Aster's Blue Tally. City-first ended at 57 Glassworks standing. Both routes kept their relics and spent $10 or $12 respectively on case fees. Neither entered the crisis within these single-vote opening policies.
- Ordinary mine and city earned $174 and $366 in public works wages and $8 and $41 from raw-lot sales at the median. Removing public works wages deed by deed gives median closing purse balances of $109 and $121. Mine-first held 59 raw goods at the median and had $21 in transit, with a maximum end-of-run remittance of $49. City-first held four raw goods and had no outstanding remittance at the checkpoint. The tested case materials remained available through the observed quotes. Other workshop goods, full tenders and late-game shelves fall outside this opening study.
- Mine-first paid a median $25 of wages on away shifts with no new ore. Its minimum observed pit till was $12 at the median and reached $0 on some deeds. It recorded a median 30 pit-shifts below the $28 plan reserve, 11 cold pit-shifts, and four stops attributed to incidents. There were 41 deeds with operational arrears. A working coal face supplied some sacks on 154 of 512 ordinary mine deeds. At the median it bought 84 sacks. The 2,056 mine-first incident stops included 840 attributed to Darkness, 388 to Wilds, 355 to Politics and 419 to Crime. The observer had no hazard tag for 54. The House may report a healthy purse while a lease cannot pay its hands or start a work order.
- Mine-first signed a median 44 interventions spending 50 model quarters, excluding trips, waits and public works. City-first signed 18 interventions spending 33 quarters. The real-time floor comes from the play loop's 15 frames per simulation tick. At nominal 60 frames per second, median clocked exposure before either City or Red in mine-first was 59.25 seconds. City-first reached both milestones with 11.25 seconds of clocked opening exposure. These are lower bounds from elapsed simulation ticks. Pad use, menu reading, rendered steps and travel screens add wall time.

## Failure and recovery

The unattended route failed on every held-out deed. It made no second lease, secured no vote and ended with a stopped Home Pit, even though $54–66 remained in the House. Leaving only Home Pit's notices unattended was a milder comparison with the same median Red, city and vote timing. Relative to matched maintained deeds, it lost 30 ore, added 21 faulted Home shifts, and saved 13 signed interventions at the median. It was never producing at two pits at shift 56. The maintained route was producing at both on 170 of 512 deeds.

The first actionable fault notice often followed real disruption by several shifts. Ordinary mine-first saw a median 11 holding-shifts with an actual fault and a clear signed book, then waited a median 5.5 shifts from Home's first notice to first intervention. The ignored route tried an eight-shift rescue on all 512 held-out deeds and restored ore production on 463 with the original procedure. The rest include `E380`, where repeated wage settlements restored the ledger but left too little in the till to pay the next crew. Available House cash was $311 at shift 56. A worse mine setback on `B374` accumulated 26 cold pit-shifts while retaining Red production. On `D02B`, a falling till impeded mine plans six times. On `C414`, ordinary city-first leased Red at shift 24. On `0109`, simply waiting left $54 and a stopped founding pit.

In a second pass the rescue paid the arrears and then transferred $24 from the House to a strike-hit pit with less than $28 remaining. It recovered production on 502 of the same 512 held-out deeds, up from 463. All 1,031 pre-rescue signatures matched the baseline. The calibration cohort improved from 455 to 503 of 512. The ten held-out failures still had a legal wage option and other holdings. The eight-shift deadline and chosen restoration orders bounded this test. [Paired rescue rerun](deposit-recovery.csv.gz)

## Keeping the boiler fed

A second experiment ran 128 calibration and 128 held-out mine-first deeds, plus the seven references, against three purchase policies at House reserves of $8, $12 and $24. All three start with the same repair deed and case. The first uses the four-sack order each time it needs to buy fuel. The second uses the existing 12-sack order when the live price is at most $2 and enough cash remains in the House. The prototype starts after the opening verdict, orders four sacks before a closing shift when an otherwise operable posted pit has at most two sacks, and pays at the live price only at $2 or less and with the specified reserve left after the debit. The owner can still hew coal or buy outside the ceiling manually. Prototype deliveries run directly through the production fuel settlement with no owner signature quarter.

These entries are medians of the same-deed differences on 128 held-out deeds with a $12 reserve. Operating margin counts ore income minus crew wages, bought coal, pit incident fees, paid repairs and founding repayments. It excludes leases, plant plans, reserve transfers, stored inventory and public wages.

| Fuel policy | Manual fuel signatures | All interventions | Cold pit-shifts | Ore | Fuel spending | Mine operating margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bulk less small | −12 | −11.5 | 0 | 0 | +$4 | $0 |
| Standing prototype less small | −18 | −17.5 | −2 | +3 | +$4 | +$17.50 |

Bulk preserves the operating choices of the current rules and halves the purchase friction. The standing instruction cut cold exposure on 99 of 128 deeds, increased it on six, and left the rest unchanged. Its closing median was 10 cold pit-shifts and its 90th percentile was 15. The prototype declined fuel on price in 58 and on the purse floor in 41 of 128 runs. Raising the owner's reserve from $8 to $24 moved the manual-policy median Red lease from shift 5.5 to 7.5. Across both reserves the prototype retained a reduction of two to three cold shifts and an improvement of $16.50–17.50 in margin. At $12 the prototype had no arrears across the held-out sample, compared with 16 deeds on the manual policy. Its operating margin improved on 104 and fell on 18. The median number of productive pits stayed at one. The share with two working pits at shift 56 fell from 29 to 23 of 128. [Fuel and reserve sensitivity rows](fuel-sensitivity.csv.gz)

## Standing bid in the game

The integrated game lets the owner sign a bid for each pit. The rerun used the normal `ACT_PLEDGE` order to set $2 per sack on both leases after the verdict. Each signature cost one quarter. The clerk required a sound boiler and a connected staffed drill facing ore or coal, enough pit cash for payroll and no arrears. A four-sack order debited the House at the current rate before the next shift when the bunker had at most two sacks and the debit left at least $12.

Across 1,031 pairs the manual runs matched the archived baseline row for row. The paired bids preserved every opening, first city, Red lease, Red ore, vote and case timestamp. In the 512 held-out pairs the integrated bid removed a median 17 manual fuel orders and 14 total interventions, with 14 fewer model quarters spent on interventions. It cut two cold pit-shifts and $4 of idle pay, produced two additional ore and gained $12 in operating margin at the paired median, after spending $4 more on fuel.

Cold exposure fell on 394 of 512 deeds and rose on 19. Arrears fell from 41 to three deeds. A median of one pit was productive under either policy. The end count with two producing pits fell from 170 to 139. At the final checkpoint Home was marked dry on 422 bids against 380 manual runs, and Red on 63 against 30. The trial reconciled each day's automatic debit to the lots and the signed ceiling and checked the $12 House floor before production. [Integrated standing-bid pairs](standing-bid.csv.gz)

## Reproduction

From the repository root, use a C99 host compiler, Node and Python 3. The launcher builds in a scratch directory and deletes that directory afterward. Replace the output paths to keep archived evidence unchanged.

```sh
sh acceptance/undertaking-hours/balance/run.sh --per-chart 32 --output /tmp/ono203-base.csv.gz
sh acceptance/undertaking-hours/balance/run.sh --per-chart 8 --policy mine --funding ordinary \
  --fuel small --fuel bulk --fuel standing --reserve 8 --reserve 12 --reserve 24 \
  --output /tmp/ono203-fuel.csv.gz
sh acceptance/undertaking-hours/balance/run.sh --per-chart 32 --policy ignore \
  --rescue-deposit --output /tmp/ono203-deposit.csv.gz
sh acceptance/undertaking-hours/balance/run.sh --seed c414 --seed b374 --seed e380 \
  --seed d02b --seed 0109 --policy mine --policy city --policy ignore --policy idle \
  --funding ordinary --trace --output /tmp/ono203-difficult.csv 2>/tmp/ono203-difficult.trace
sh acceptance/undertaking-hours/balance/run.sh --per-chart 32 --policy mine --funding ordinary \
  --fuel small --fuel pledge --output /tmp/ono203-standing-bid.csv.gz
python3 -B acceptance/undertaking-hours/balance/report.py /tmp/ono203-base.csv.gz \
  --output /tmp/ono203-summary.json
```

The report emits chart-level held-out results, same-deed median deltas, ranges and counts of deviations in each direction. The raw rows use decimal deed integers, shifts for whole-shift counts, quarters from the repaired deed for event timestamps, and `9999` for milestones unreached by the endpoint. The relief run's ordinary outcome columns still stop at shift 56. Its recovery columns capture the additional check. These are host model observations. Cartridge controller, browser and handheld timing need their own observations.

[Compiler inputs and archived result checksums](PROVENANCE.txt)
