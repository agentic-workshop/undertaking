# ONO-221 · Case graph and legal progression

**Undertaking, the House of Hours** (`MINE_HOURS`). The [case graph](CASE_GRAPH.md) maps all 24 dossiers, 72 earned stages, 48 verdicts, 23 required links and 15 verdict-triggered discounts. The ledger records the antagonist, place, base fee, consumed goods, prerequisites, standing effects and reward ID. The [reading guide](STORY_GUIDE.md) follows the investigations and contains story spoilers.

## Reproduce

From the repository root, with Node.js, Python 3, Make and a C99 compiler installed, run:

```sh
sh acceptance/undertaking-hours/graph/check.sh
```

The check validates the production dockets and compares the checked-in graph with a fresh render. It generates the C dockets and artwork headers in scratch, then links the [host driver](model.c) against the production campaign sources. The driver takes the opening Repair Note, repairs the lift and enters the House. From there it plays orders through the same entry point as the cartridge. It earns cash through public work, buys goods at current Exchange quotes, travels on the actual shift clock and signs the required patents, leases, rail contract and canvasses. The driver makes no campaign state assignments.

## Observed results

| Play | Files closed | Shift and quarter | Case fees |
| --- | ---: | ---: | ---: |
| First verdict in every file, Archives II | 24 | 252.3 | $395 |
| Second verdict in every file, Bell files opened at their earliest threshold | 24 | 270.1 | $389 |
| Private civic verdicts with an otherwise empty Casebook | 6 | 72.0 | $92 |
| Mixed verdicts with selected discounts withheld | 24 | 276.0 | $422 |

- Travel succeeded to all six stations used by cases on every one of the sixteen chart layouts.
- All 120 distinct stage and verdict orders settled. Repeat signatures and repeat awards were refused. The driver checked 407 orders rejected with the full Realm unchanged, including missing early evidence, route, title, Drainage, vote and standing.
- Every verdict discount was observed with and without the qualifying signature. The Archives II run exercised all 11 eligible fees. The mixed run let Seal Court standing fall to 41 through rival audiences, verified the public foreclosure order was refused and used a Seal Court audience to restore eligibility.
- Every signature checked its receipt, case progress, award status and quarter-shift accrual. For 234 signatures within a shift, the driver also checked exact cash, expenses, goods and standing before the next closing bell. The fees in the table cover case signatures.

The [complete model transcript](RESULTS.txt) uses case IDs 00–23, A/B for the two verdicts and station IDs 0 home pit, 1 Red Pit, 3 Iron Depot, 4 Dove Relay, 5 Saint Orra and 6 Ash Chapel. A shift of `72.0` means shift 72 at quarter zero.

These are source and host model results. The [casebook](../cases/README.md) and [heirloom](../heirlooms/README.md) packets provide independent layout, object-size and privilege checks. Controller, persistent journal, browser and hardware qualification require separate evidence.
