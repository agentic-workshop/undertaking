# ONO-017 mine workings

The [host scenario](../../../mine/tests/scenarios/development_test.c) passed the [MINE-WORKINGS gate](../../../gates/MINE-WORKINGS.md) through the production simulation APIs. Each shift started from a fresh seed 3 game with the same pilot, sealed reserve seam, terrain, deposits and installed equipment. Both plans used proceeds from selling all 48 pilot units. The truck settled the last pilot shipment at tick 489 with $234 cash, $30 cumulative fuel and $20 cumulative wages.

| Plan | Shaft floor | Drill | Spending | Cart loaded | Lift loaded | Crane received | Truck loaded | First sale |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | --- |
| West | 20 | Grade 1 at (5,20) | $83 construction | 562 | 616 | 651 | 653 | 6 units for $30 at tick 664 |
| East | 24 | Grade 2 at (12,24) | $83 construction and $24 Extraction research | 524 | 574 | 617 | 619 | 6 units for $48 at tick 630 |

Each paid build had its own coordinate, quote, cash debit and footprint assertion. The first cut chose the elevation for that band, and each cart served its chosen floor. The scenario checked that the other plan's drill site remained uncut, unlit and disconnected. It exercised unaffordable equipment, skipped shaft and tunnel frontiers, darkness, a disconnected drill, the unused station elevation, grade and research requirements, and repeated orders. It compared the site and simulation state before and after each refusal.

The pilot deposit and pilot cargo were exhausted before construction. The only subsequent extraction came from the new drill. The scenario reconciled the new deposit's depletion with extracted units, tracked cargo from the selected drill to sale, and balanced fuel, wages, construction, receipts and cash. Repeating the west orders matched the first run's site digest, freight ticks, spending and output. Starting with seed 4 changed the initial geology digest from `e0b14b7a` to `ce13ba45`.

The [recorded run](development.log) used Apple clang 21.0.0 on arm64 with the working tree based on `main` at `6d1da0c31fe53ef47161b2370e6e3099c67ab367`. The [SHA-256 manifest](inputs.sha256) identifies the exact working-tree inputs and trace.

Run these commands from the repository root.

```sh
shasum -a 256 -c acceptance/mine-works/construction/inputs.sha256
development_tmp=$(mktemp -d)
cc -std=c99 -Wall -Wextra -Werror -pedantic -Imine/src \
    mine/src/{world,placement,sim,sim_freight,sim_combat,sim_research,fsm}.c \
    mine/tests/scenarios/development_test.c -o "$development_tmp/development-test"
"$development_tmp/development-test" > "$development_tmp/development.log"
diff -u acceptance/mine-works/construction/development.log "$development_tmp/development.log"
```
