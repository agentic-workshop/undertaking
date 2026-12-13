# One shift or three

At an owned pit, **Ore at drills** counts unmined ore beneath connected drills in working condition. **Ichor held**, **Cinder held** or **Salt held** counts that material in the House warehouse. The pit till pays local costs.

After an order the crew reports its total ore sales and the net change in the named good. At Nine Bells one shift sold three ore. The House kept one Ichor sample. The next order sold nine ore in three shifts and added three Ichor. Opening the dated statement then showed three sold and one brought on the last shift alone.

| One shift at Nine Bells | Three more shifts | One shift at Red Abbey |
| --- | --- | --- |
| ![43 ore, one Ichor](lcd/one-mine.png) | ![34 ore, four Ichor](lcd/three-orders.png) | ![64 ore, one Cinder](lcd/red-abbey-one-mine.png) |

**A minus sign really does mean fewer goods on hand.** A staffed Physic Row can use Ichor to make Tonic. At an exhausted mine, try the [two shift 23 visits](../release/visit/Saved-shifts.html). With Miss Finch at work, Ichor fell from five to four to one. With the post vacant it stayed at five. All four Tonics are accounted for in the [paired replay](tonic/README.md). Different deliveries can offset consumption, and the warehouse sells overflow above 99.

| No ore left, no change in store | Four Tonics made, one delivered |
| --- | --- |
| ![Idle Physic Row](tonic/unstaffed/after-three.png) | ![Physic Row at work](tonic/staffed/after-three.png) |

## How the receipt works

The controller records the local sales meter and the starting warehouse quantity before the order. Each pit crew can sell at most eight ore per shift. A three-shift order therefore fits within a single byte even when the underlying 16-bit counter rolls over. Both readings use the existing confirmation bytes on pages where there is no outstanding confirmation. Leaving the page clears the receipt. The actor, ward and train pages keep their own functions. No additional journal, Album or fixed RAM bytes are needed.

A lower reserve alone cannot tell how much ore was sold. A broken or disconnected rig can remove its ore from the reachable count. A distant statement keeps its signed date. A sale, an ingredient consumed and an arriving sample can all affect the warehouse independently of that reading.

The [recorded inputs](receipt.json) reproduced the same 27 accounts and the exact 8 KiB starting journal as R8. Four captures gained one line of information relative to the [initial readout](../shifts/README.md). The 208-input route took 3,462 emulator frames on `6de07564`, 3,442 on `aa9d72d8` and 3,382 on R8. Median action latency over 15 orders was 12 frames on the final candidate and 10 on R8. The slowest action took 15 and 11 frames respectively. These are emulator observations. The [native layout test](layout.txt) covers all three minerals, automatic use, dry and partial orders, saturation, counter wrap, page changes and paid work.

## Check the evidence

The first command reads only checked-in files. The others use PyBoy 2.9.0 and the built candidate. The Tonic replay reconstructs the preparation and both visits with controller input.

```sh
p=acceptance/undertaking-pit-books
out=$(mktemp -d)
python3 -B "$p/orders/check.py"
python3 -B "$p/shifts/replay.py" --out "$out/orders"
python3 -B "$p/orders/check.py" "$out/orders"
python3 -B "$p/orders/tonic/replay.py" --out "$out/tonic"
cmp "$p/orders/tonic/evidence.json" "$out/tonic/evidence.json"
```
