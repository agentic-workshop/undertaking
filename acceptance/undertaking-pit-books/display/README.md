# Reading a pit at 160 × 144

On a visit to a mine, the first number on the new line is unmined ore under the connected drills that still have hit points. The second is the named trade good already in the House warehouse. The pit keeps its own cash beside Mine works. Run one shift or Run three shifts also shows both quantities while the owner is at an owned pit.

The [comparison](../shifts/README.md) follows the same ore and cargo on two cartridges. At Nine Bells, one shift took the count underneath the drills from 46 to 43. One Ichor reached the House. Three more shifts took the reserve to 34 and the warehouse to four.

| Before work | After one shift | Three more shifts |
| --- | --- | --- |
| ![Nine Bells at the start](../shifts/candidate/restored.png) | ![Three ore sold](../shifts/candidate/one-mine.png) | ![Three shifts completed](../shifts/candidate/three-orders.png) |

Reading a distant statement keeps the reserve at its signed date. **Warehouse now** shows the goods currently available, including any purchases or sales since the report. **Brought** records the cargo in that delivery. A disconnected drill can leave recoverable ore underground. A dry face can leave goods in store. See the [delayed report](../shifts/candidate/mail-unsent-to-warehouse.png) and the [exhausted face](../shifts/candidate/dry-mine.png).

## Verification

Run `make -C mine build/campaign/layout` followed by `mine/build/campaign/layout`. The [layout run](layout.txt) checks all three goods, empty and full inventories, a five-digit reserve and till, stale mail, one- and three-shift controls and unchanged House data. The widest line in the full suite reaches pixel 158 of 160. The original economic model, freight calculations and version 5 journal are unchanged.
