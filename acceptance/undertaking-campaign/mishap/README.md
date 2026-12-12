# Can the House avoid signing for the first drum?

On [d000a433](../editions/d000a433/) every tested route stopped at mine tick 32. The till held **$22 through $40, or $42**. A boiler takes $2, and the cheapest voluntary purchase costs $2. There is no $41 route. The supplier quotes $42 plus half the excess over $22, rounded down, then charges $12 to fit. The smallest shortfall was $22. The emergency repair line could not release the drum. Signing paid the supplier once.

## Four controller runs

[Pad replay](pad.py) and [results](pad.json) use the released ROM, its own symbols and PyBoy 2.9.0. Each run starts cold. The test reads the sampled controller mask to time the next input. Opening the deed and backing out restores the reticle to the lift and resets the fractional field timer. This allows several purchases before the first coal charge. No elapsed **mine tick** is erased.

| Deed | Orders at tick zero | Ore at failure | Till | Drum and fitting |
| --- | --- | ---: | ---: | ---: |
| 0007 | Drill on the lit rail at (8,8) | 4 | $30 | $58 |
| 0002 | Rail at (7,8), cut and drill at (6,8), returning to the deed between orders | 4 | $23 | $54 |
| 0007 | Haulage and an east cut at (11,8) | 2 | $22 | $54 |
| 0007 | Haulage | 2 | $24 | $55 |

![The armoured lift order with $17 available and $5 missing](upgrade-refused.png)

The last House took $88 from the Club, tried to borrow again at the Bank, researched Armour and tried the $22 upgrade. The mine held $41, of which $24 was reserved. Two shaft cuts spent the final available $17. After 720 more frames the player still had $24 and could fit the lift for $12 without service debt. The Club balance was still due.

## Bound and evidence

The [host search](search.c) links the model from commit `345069dadb06ff06d212697eade6d1e2c7427781`. Its `mine` tree matches the release implementation at `0733898`. The search uses `src/ui.c` to read the actual site and construction palettes, `sim_research_reason` for research, and normal model calls to buy, travel, borrow and repair. [Search results](search.json) count ordered purchase lists, including every stopping point and both cursor locations for a shaft cut. They count four empty lists. Counts do not estimate player probabilities.

* The search inspected starting geology on 65,536 seeds. It expanded one seed for each combination of ore at (6,8) and (8,8). These are the only variable drill sites affordable within $20. The next western site needs another cut and rail. The backup at (12,8) needs two cuts, a lamp, a rail and the drill, costing at least $23. A deeper drill needs at least a shaft cut, a tunnel and the drill, costing $22 or more. Stock under the other faces can vary without changing which orders fit.
* The search played 849,502 purchase lists before tick one, up to seven orders. It replayed the 165,560 lists affordable after coal with purchases spread across 32 visits to town, then again with the entire list placed **after** the failure and before signing. The unsigned price stayed fixed. Actual orders can move the backup seam to rows 9 or 10. The corresponding backup still had ore.
* In 546 immediate lists two drills held four units. Each drill makes two units in 18 ticks. None could dispatch a six-unit cart, sell ore or exhaust a seam. The first wave is at tick 240. At failure the starter still had 46 units, blocking emergency construction from the reserve. The tunnel roof checks protect the seam beneath an installed drill. No other machine needed repair. The shutdown stopped extraction and costs while the rider could still finish the trip.
* The main sweep rotated the four loans. In 47,145 runs it reached Armour research, with the closest upgrade still $5 short. Haulage, Armour and the lift cost $68 together. Even allowing an independently maximal starting till, maximal advance and minimal drum leaves at most $42 + $88 − $42 − $24 = $64 for all elective orders combined.
* Separately, the model produced 3,120 routes on seed 0001 covering each possible incident till, loan and pre-fitting balance. For a given quote and loan this includes all balances from the $24 reserve to the signed till except one dollar below that till. Every route paid for fitting and reopened. These checks cover cash totals with one example per triple. They do not enumerate every later layout or every interleaving of physical inputs.

The host grants arbitrary cursor travel between orders. The four cartridge runs independently check that fast, consequential sequences are possible. The previous [opening sweep](../editions/d000a433/checks/model/opening.json) covers both outlay limits on every seed and extended idle tests. This audit does not cover hardware timing, prior saves or later campaigns.

## Reproduce in a private directory

Run from the repository root with GNU Make, a Linux C compiler and the campaign Python environment. The generated binary and screenshots remain in the temporary directory.

```sh
audit="$PWD/acceptance/undertaking-campaign/mishap"
scratch="$(mktemp -d)"
git archive 345069d mine acceptance/undertaking-campaign/editions/d000a433 | tar -x -C "$scratch"
release="$scratch/acceptance/undertaking-campaign/editions/d000a433"
mkdir -p "$scratch/mine/build/campaign"
cp "$release/undertaking.gbc" "$release/undertaking.noi" "$scratch/mine/build/campaign/"
make -C "$scratch/mine" -f "$audit/audit.mk" campaign-mishap
"$scratch/mine/mishap-search" > "$scratch/search.json"
python3 -B "$audit/pad.py" "$scratch/mine" "$scratch/lcd" > "$scratch/pad.json"
cmp "$audit/search.json" "$scratch/search.json"
cmp "$audit/pad.json" "$scratch/pad.json"
```
