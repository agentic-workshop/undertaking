# ONO-138 · Which station should Saint Orra join?

R8 · [The Surveyors, ce9aaf07](../../README.md) · [65,536 deeds, compressed CSV](seedrail.csv.gz)

With Coal Hospice–Vein Abbey–Dove Relay already paid for, the survey picks **Dove Relay on 98.01% of deeds**. Geography changes the size of the discount much more often than it changes the junction. The direct line costs $16–79. The cheapest bid costs $13–27. With the [saved visit's $41](../../release/ce9aaf07/visits/journals/junction.json), the House can always afford that bid. On 27,238 deeds it cannot afford the express.

| New line from Saint Orra | Deeds | Changes to Hospice | Savings vs express, median (range) | Train shifts to Relay / Hospice / Abbey | Cinder / Ichor in 60 shifts |
|---|---:|---:|---:|---:|---:|
| Coal Hospice (8) | 626 | 0 | $0 | 3 / 1 / 2 | 20 / 15 |
| Vein Abbey (10) | 677 | 1 | $27 ($2–54) | 2 / 2 / 1 | 15 / 20 |
| Dove Relay (4) | 64,233 | 2 | $23 ($1–66) | 1 / 3 / 2 | 12 / 15 |

All three choices take one shift to build, restart the Hospice order and raise fares from zero to **$1 per shift**, including the signing shift. Fare income alone never pays back a premium for the express. Buying direct instead of Relay buys eight extra Cinder per 60 shifts and slows the train to Relay by two shifts. Buying direct instead of Abbey buys five extra Cinder and gives up five Ichor if both charters run. No sale price or profit is assumed.

The median saving is $22 across all deeds, $23 among the 64,910 with a cheaper option. In 411 minimum-price ties, the shorter rail journey wins (200 direct, 211 via Abbey). Travel can still take the road. On 10,638 deeds it beats the three-shift sleeper, taking two shifts on 10,504 and one on 134. Freight still follows the train timetable.

## What to test

Use [The missing link](../../README.md#try-both-surveys) for 51A7. Other rows are host fixtures with the same isolated branch. Prices below are for one new line from Saint Orra. Seeds here are hexadecimal.

| Deed | Hospice | Abbey | Relay | Check |
|---|---:|---:|---:|---|
| 51A7 | $35 | $36 | $20 | Follow 5 → 4 → 10 → 8. Save $15. The petition for 5 → 4 shows a direct train to Relay. The whole journey to Hospice still takes three shifts. |
| 0045 | $16 | $36 | $16 | Direct wins the tie even though the Relay line has a lower number. |
| 015C | $22 | $41 | $23 | Direct wins outright. |
| 0060 | $60 | $16 | $20 | Abbey wins by $4 over Relay and gets a direct Ichor service. |
| 00E7 | $42 | $19 | $19 | Abbey wins the tie with one change. |
| 006E | $28 | $50 | $27 | A single extra dollar buys the express and quicker Cinder deliveries. |
| 0198 | $20 | $34 | $16 | Travel takes one shift either way. Check the slower five-shift Cinder interval via Relay. |
| 66D5 | $79 | $28 | $13 | Largest discount, $66. |

## Scope and reproduction

[branches.c](branches.c) links the R8 campaign host model. It runs `campaign_start` for each 16-bit seed, grants readiness and $4,096 to remove budget limits, and buys 8–10 and 10–4 with `rail_order`. It marks Hospice surveyed with an active charter, sets turn 18 and leaves the depot unowned. The $41 comparison uses the quoted prices separately. This controlled scenario measures one new line with the old two treated as sunk costs. It does not replay the complete save, finance the initial branch or search multi-line builds.

The harness checks `rail_bridge(33)` against three `rail_price` bids, confirms previews preserve the realm, and purchases the express and the winning line on separate copies. It checks `rail_quote`, the paid `rail_route`, service and orders. To isolate income and capacity after signing, it enables the Abbey charter too, empties both goods bins, then runs 60 ticks of `rail_shift` and `reach_shift` alone. This covers complete cycles of every interval without stock caps, clock rollover or other business. Each run checks the fare receipts and both inventories.

From the repository root with a host C compiler, GNU Make, gzip and Python 3, run

```sh
rail=acceptance/undertaking-survey/economy/rail
make -C mine -f Makefile -f "../$rail/rail.mk" campaign-seedrail
gzip -dc "$rail/seedrail.csv.gz" | cmp - /tmp/seedrail.csv
python3 "$rail/report.py" /tmp/seedrail.csv.gz
```

The uncompressed CSV has SHA-256 `0ed6c3915733cd0bb84c172df685e77472ef4da63198f3076abd423434a2720c`. Each row gives decimal `seed`, the bids `direct`, `relay` and `abbey`, winning price `best`, new endpoint `via`, rail `changes` to Hospice and dollars `saved`. The remaining fields report `campaign_turns` from the city to Hospice before and after the winning purchase (`road`, `trip`), `rail_service` shifts (`train4`, `train8`, `train10`), `reach_frequency` intervals (`period8`, `period10`) and dollar `fares` per shift.
