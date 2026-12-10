# Surveyable mineral properties

ONO-023 design proposal for the native mine enrichment build. JC is the design decision owner. ONO-024 implements the adopted rules. The Mine Office ledger and physical ore route retain their grade-based accounting.

## Survey and extraction

| Survey name | Sale grade and rate | Cutting behaviour | Field cue |
| --- | --- | --- | --- |
| Ironstone | Grade 1, $5 per unit | Standard or Heavy Drill. A standard stroke takes up to two units and a heavy stroke takes up to three. | Irregular small ochre inclusions. |
| Copper ore | Grade 2, $8 per unit | Heavy Drill, up to three units per stroke. | A band of copper nodules. |
| Violet ore | Grade 3, $12 per unit | Heavy Drill, up to three units per stroke. | A fractured violet cluster. |
| Cleavable Copper | Grade 2, $8 per unit | Heavy Drill, up to four units per stroke at the existing interval. The seam releases its physical stock in larger cuts, so a different pattern of partial loads can reach the cart. | Parallel copper blades. |
| Foxfire | Grade 3, $12 per unit | Heavy Drill, up to three units per stroke. Eight extra physical units increase the return by up to $96. A stroke takes 16 powered running ticks instead of 14. A player can weigh the larger stock and longer cut against excavation and haul length. | A pointed violet rosette with a brief glint. |

Each stroke subtracts the quantity from the deposit and places the same quantity in the drill buffer. Remaining stock and free buffer space cap a stroke. Extraction research still unlocks the Heavy Drill and speeds the standard drill. Grade restrictions, power and labour requirements, rail and lamp prerequisites, cart size, freight transfers and payment on truck departure apply to both exceptions. On depletion the deposit becomes rock and the last partial load remains available for freight.

Players can survey any depth before sinking a shaft. Use A, then Info, on the visible deposit or on the cell where a drill would stand. The inspection gives the mineral name, sale grade and rate, remaining stock, the drill row and special cutting behaviour. It preserves health, buffer and power readouts when a drill is installed. Buried ore keeps the surrounding stratum colours and remains identifiable by its shape. Excavation exposes the ordinary ore colours. Two cells of headroom and intact rock or ore above and below govern support at a proposed drill row. A cut consumes the material in its opening. Saleable stock must remain in the drill floor.

The proposed 160 × 144 contact sheet shows the ordinary forms at 2×, the new blade and rosette forms, the two rosette frames and a buried Foxfire survey. Read the silhouette before the palette at native size. In the exposed example, seed 3 at drill pad (12, 54) with a powered Heavy Drill shows `X 12 D54 HP 18/18 L3 STEAM ON`, `FOXFIRE`, `GRADE 3 31 LEFT $12/ORE`, and `+8 STOCK / +2 TICKS` after the first cut. At depletion, the deposit at (12, 55) reads `ROCK` and loses its rosette and glint. Info on the drill still gives health, load and power, and its final loaded ore retains the original grade until delivery. [Mineral contact sheet](minerals-contact.png)

## Seeded distribution

The seven elevations generated before the tunnel revision (8, 20, 24, 36, 40, 52 and 56) retain their positions, ordinary stock, grades and pseudorandom sequence. Their existing right-deposit draw assigns the exceptions below. The baseline formulas are in the version of `mine/src/world.c` at source revision `af2912f3931a821c7ce82aa651e1c552c748591e`. Each other eligible row from 9 through 55 has a smaller seeded pocket at columns 2–8 on the west and columns 12–18 on the east. An independent stream places 16–26 base units per pocket. West pockets are grade 1. On the east, grade 1 runs through row 19, grade 2 at rows 20–51 and grade 3 at rows 52–56. The starter remains a 48-unit ironstone seam.

East column 12 holds 32–47 ironstone at rows 8, 9 and 10. Row 8 supplies the short recovery route when the east side has no competing opening. A nearby east opening at row 9 or 10 can prevent excavation at row 8, so it supplies its own recovery seam at the same column. The usual cut, support, lamp and rail rules still apply. An exposed east seam remains recoverable even if its adjacent alternative has been cut away.

| Mineral | Eligible locations | Assignment |
| --- | --- | --- |
| Cleavable Copper | Guaranteed east grade-two deposits at rows 20, 24, 36 and 40 | Right-deposit draw 224–255, giving 8,192 of 65,536 seeds per row |
| Cleavable Copper | One east pocket at a seed-selected row from 25 through 35 | Row `25 + selector % 11` |
| Foxfire | Guaranteed east grade-three deposits at rows 52 and 56 | Right-deposit draw 192–255, giving 16,384 of 65,536 seeds per row |
| Foxfire | One east pocket at a seed-selected row from 53 through 55 | Row `53 + selector % 3` when `selector >= 128` and neither row 52 nor 56 has Foxfire |

For the new rows, initialize the auxiliary state to `seed XOR 0x7913`. Each draw replaces the state with `(state * 25173 + 13849) & 65535` and returns `state >> 8`. The first draw is `selector`. In ascending row order, skip the old elevations and draw one byte per side, west first. A west roll places its pocket at `2 + roll % 7`, and east at `12 + roll % 7`. Ordinary pocket quantity is `16 + (row >> 4) + (roll & 7)`. On the east at rows 9–10, instead use column 12 and `32 + (roll & 15)`. Add eight units to any Foxfire pocket, including at 52 and 56.

Across all 65,536 seeds the calculation yields 51,216 Foxfire deposits on 47,105 seeds, with a maximum of two deposits per seed and 127 units per deposit. Cleavable Copper occurs 98,304 times, one to five deposits per seed. The largest total is $41,238 at seed 46124, counting every deposit on both sides before excavation and surveying even mutually incompatible rows. Actual excavation can remove stock and can make nearby rows unreachable.

| Seed (decimal) | Drill column and row | Mineral | Stock |
| --- | --- | --- | --- |
| 3 | 14, 24 | Cleavable Copper | 61 |
| 3 | 13, 29 | Cleavable Copper | 23 |
| 3 | 12, 54 | Foxfire | 34 |
| 55 | 14, 20 | Cleavable Copper | 46 |
| 58 | 12, 56 | Foxfire | 113 |
| 2 | 12, 56 | Violet ore | Existing grade-three stock |
| 29 | 14, 52 | Foxfire | 102 |

## Cartridge scope

Represent solid stock in the packed world grid and derive its type from the depth, side and a small seed-generated family table. Seven legacy rows need at most 119 family bytes and the added floors need two selected row bytes. Map the exceptional classifications to the existing sale grades. Three authored 8 × 8 tiles take 48 pattern bytes in ROM. Both Foxfire cells share one bank-one BG slot and one animation phase byte. The glint lasts one simulation tick in an eight-tick period. Only that 16-byte pattern needs updating on a deep viewport phase change. It uses no sprite slots, changes no background-map rows, and follows the paused simulation tick during menus.

Qualify the mineral rules through the production construction and extraction paths. Capture seeded placement across historical and freely chosen rows, Heavy Drill denial and purchase, a paired ordinary and exceptional stroke, buffer and stock caps, a paused survey, depletion and final partial freight. Check conserved material across drill, cart, lift, crane, truck and sale. In the exact ROM, capture the two distinctive silhouettes, the Foxfire glint frames and the compact inspection at native size. Check shared ROM and RAM limits, frame cadence and both 90% coverage thresholds.
