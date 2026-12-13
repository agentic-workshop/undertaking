# ONO-139 · How much is an address worth?

**The farthest reachable Glassworks deed cost an extra $14.55 on average.** Across all 65,536 R8 seeds, the House spent $59.02 going directly to that goal and $44.47 buying the same number of adjacent deeds at the lowest current price. Both choices gave identical final street rent, cumulative street rent and final support in every funded pair. The local policy reached the same destination only 191 times.

[Paired purchases and quotes](control.csv.gz) · [Limited cash and seeded events](stress.csv.gz) · [Totals and percentiles](results.json) · [Host experiment](city.c)

## What the premium buys

The direct route cost more on 64,946 seeds (99.10%), tied on 327 and cost less on 263. The median premium was $14. The 5th and 95th percentiles were $4 and $27. These are census results for these two policies in this estate.

| Deeds and shifts | Seeds | Mean direct cost | Mean local cost | Street rent per shift at finish | Street rent earned | Direct cash failures with $48 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 600 | $39.15 | $31.38 | $2 | $6 | 0 |
| 5 | 19,935 | $50.54 | $38.42 | $3 | $9 | 44 |
| 6 | 36,712 | $60.26 | $46.09 | $3 | $12 | 1,131 |
| 7 | 8,289 | $75.40 | $52.82 | $4 | $16 | 3,362 |

Each policy completed 380,370 purchases in the funded comparison. Local purchases earned a second-side discount 111,734 times and never paid a rival bid. Direct purchases paid 16,540 rival bids and never earned this discount. Geography also changed the value of future choices. Direct purchases secured two working sides of an office on 6,416 seeds, local purchases on 4,418. The House would still need to fund a service to exercise a privilege. No cash value was assigned to the option.

Two extremes show why the first quote alone can mislead.

- On **EC1C** (60444), the route from H11 to K7 cost $91 over seven shifts. The local policy spent $46. Both earned $16 in street rent and finished with $4 per shift and two supporters.
- On **FD10** (64784), both first offers cost $11. The direct route from H10 to K13 continued through cheaper ground and finished at $49. The local policy paid $60. Both finished at $3 per shift and three supporters.

## When cash is tight

The second sweep left $48 after signing the lease and restored the seeded political calendar and workshop timer. Both policies completed on 55,623 seeds. On 5,376 seeds both lost support after the first purchase and could buy no more. On 4,537 others the direct route ran short of cash while the local policy completed. There were no other failures. The seven-deed group alone accounted for 3,362 cash failures (40.56% of its 8,289 seeds). A cash failure means the next purchase was refused at that moment. A player could work or wait. No rescue actions were taken.

The direct policy completed 349,629 purchases in this sweep and the local policy 354,613. The table uses only the funded comparison for prices and rents. Comparing partial runs at unequal shift counts would understate the full price.

## Controls and limits

- The [R8 release](../../release/ce9aaf07/undertaking.gbc) has SHA-256 `ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68`. This experiment linked the R8 campaign sources at `4c00aee09f3e8d220f882962a453393357b7040f` using the game's host build. These are model trials. The [controller trace](../../release/ce9aaf07/checks/approach/approach.json) covers a different estate.
- Each policy starts afresh with `campaign_start(seed)` at shift zero. The host places the House in Saint Orra, enables orders and pays for the Glassworks through `ACT_BUY`. This leaves one supporter. Set the city to stage 2 so both banks are open. There are no other holdings, services, loans, travel costs or intervening actions. This fixture isolates the price of new deeds. It skips the campaign required to develop such a city.
- In the control, cash after the lease is $256, month is zero and the workshop incident timer is 200. The normal political check at shift six still applies. In the $48 trial, month and timer retain their seeded values. Both branches within each trial share the same initial conditions.
- Scan the ward with `street_approach` and choose the longest available shortest route. Recompute the route to this fixed goal each shift and buy its first deed. The other policy rescans with `street_quote` and buys the cheapest unheld purchasable parcel abutting any holding in the ward. Both ties go to the lowest cell index. The local choice is greedy. It carries no guarantee of the lowest total cost or of access to a specific destination.
- Every purchase goes through `campaign_act(ACT_BLOCK, cell)`. Check the quote against the signed price, the turn increment, ownership, `street_sane`, the shift receipt, and the House and holding ledgers. The House receives workshop proceeds as well as street rent. The analysis sums `street_rent` after each shift to isolate parcel income because there is no service or production order. No rent or pricing rule is implemented in the harness.
- Outcomes are specific to one fully opened ward per seed and one tie rule. The experiment gives no estimate of player frequency, the value of a particular privilege or the return on funding a concession.

## Read the data

Both gzip files contain CSV in decimal seed order from 0 to 65535. Unprefixed fields describe the direct policy. The `alt` fields describe the local policy. Join on `seed`.

| Fields | Meaning |
| --- | --- |
| `base`, `goal`, `steps` | Workshop, target and planned purchase count. Cells are zero-based, west to east in rows of 13 from A1 through K13. |
| `cost`, `rent`, `income`, `support` | Deeds paid for, final street rent per shift, street rent earned during play and ending votes. Cost excludes the common lease. |
| `done`, `cash`, `status` | Successful purchases, ending House cash and completion or stop reason. Partial runs retain their actual totals. |
| `offices`, `bids`, `discounts` | Offices with two or more working sides, contested purchases and multi-side discounts. |
| `path`, `prices` | Dot-separated deed indices and actual prices in purchase order. |

The stress file omits addresses, office and price modifiers, and paths. The JSON gives sums by count, joint statuses in direct/local order, nearest-rank percentiles, and hashes of both uncompressed files.

## Replay

From the repository root run `python3 -B acceptance/undertaking-survey/economy/city/run.py` with Python 3.10+, Make and a C99 compiler. The runner uses the game's `C_HOST` and `C_TEST_FLAGS`, builds in a temporary directory, checks all seed pairs, and compares both uncompressed files and the summary to the archive. Use `--write` only to replace the three evidence files.
