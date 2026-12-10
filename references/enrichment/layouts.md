# Tactical mine layouts

These diagrams specify the enrichment build's placement and freight rules. The current single-occupant cartridge uses one equipment slot for rail and machinery. The build in ONO-028 adds separate track and machinery layers.

These fixtures use the default shift seed `51A7`. Coordinates start at the upper-left map cell. In the diagrams `S` marks the shaft, `D` a drill, `B` a boiler, `A` an Arc turret, `C` its capacitor, and `=` continuous track. The equipment and track rows describe separate layers at the same coordinates.

A gallery can extend straight from either side of the shaft. The shared cart fleet serves reachable galleries. Each drill loads at the cell immediately toward the shaft. Continuous track from the shaft to that dock makes the route valid. The cart can travel through or stop on a tracked machine cell. For example, a tracked capacitor can serve as the dock of the drill immediately beyond it. Dispatch rotates between eligible drills, so two stocked drills on one drift can use the same cart.

Track can be added to an occupied gallery pad or laid before the machine. A Fast Cart upgrade acts on a rail segment. Upgrading the drill or turret on that same pad preserves the track. An Arc upgrade needs a clear equipment slot for its capacitor even if that slot already has track. Rail and machinery still need the gallery to be open, lit and supported. Track must connect inward as it is extended. The shaft and surface truck do not take track.

## Site compatibility

| Site | Track | Lamp | Equipment |
| --- | --- | --- | --- |
| Lit, open and supported gallery floor | Basic or fast, with continuous access | One same-side fixture lights up to two cells each way | One legal machine or one Arc capacitor |
| Dark gallery floor | Lay a lamp first | Available as a site order | Light the pad first |
| Entrance to a new lower gallery | Connect directly to the reached shaft | Hang a lamp after the cut | Equipment follows its usual build requirements |
| East recovery entrance, x11 | Continuous rail starts here | Available | Reserved for the recovery route |
| East recovery drill, x12 | Track can continue under this drill | Available | Drill or heavy drill on the protected seam |
| Arc capacitor footprint | Track can pass through or carry a loading stop | Available | Part of the Arc upgrade, occupying one machine pad |
| Shaft interior and surface truck | Reserved | Reserved | Lift or truck systems only |

Install a machine over track by opening **Build** on the track cell. Lay or upgrade track under an existing machine from its Site Orders. A rail segment changes speed when upgraded to Fast Cart, while the machine and fixture keep their own state on the same tile.

## 1. West pilot and extension

```text
Depth 8      5  6  7  8  9 10
Equipment    D  .  D  .  .  S
Track        =  =  =  =  =  .
```

The pilot drill stands at x7 with tracks at x8–9. Excavate x6 and x5, light x6, then lay track at x7, x6 and x5. Open Build at the new x5 track and install a standard drill over its Grade 1 deposit. The cart stops at x8 for the pilot and at x6 for the new drill. It crosses the pilot’s x7 track twice on each x5 trip.

## 2. West boiler and Arc defence on the trunk

```text
Depth 8      2  3  4  5  6  7  8  9 10
Equipment    D  C  A  B  .  D  .  .  S
Track        =  =  =  =  =  =  =  =  .
```

Excavate x6 through x2 and light x4. Install the boiler at x5 and a basic turret at x4. Complete Gunnery research, then upgrade the turret to Arc. Its capacitor occupies x3, away from the shaft. Extend track from x8 through x7 to x2, then install a drill at x2 on its Grade 1 deposit. Alternatively, extend the track before installing the boiler and turret. The upgrade occupies x3’s equipment slot and preserves its track. The Arc covers the boiler and the shaft approach along the open drift. The x2 drill loads at the tracked capacitor. Its cart crosses the Arc, boiler and pilot drill on the way to and from that dock.

## 3. East reserve and a second drill

```text
Depth 8     10 11 12 13 14 15 16
Equipment    S  .  D  .  B  .  D
Track        .  =  =  =  =  =  .
```

Excavate x11–16. Hang lamps at x11 and x15. Rail x11 and install the recovery drill at x12. Add track at the drill and extend it through x15 before drilling at x16. A boiler at x14 can be fitted before or after its track. The reserve still pays for the original two cuts, lamp, x11 rail and x12 drill after the pilot deposit runs out. Additional track and equipment use the usual spending rule. The recovery equipment reservations at x11 and x12 remain in force. If an early cut at row 9 or 10 occupies the east entrance, the reserve route follows that elevation.

## 4. Staggered drifts and a deeper shared trunk

```text
Depth 20    10 11 12 13 14
Equipment    S  .  .  D  D
Track        .  =  =  =  .
```

At depth 20 east, x13 has Grade 1 and x14 has Grade 2. Sink to y20, excavate x11–14, light x12 or x13 and rail x11–13. The outer heavy drill uses x13, an inner drill and track cell, as its dock. The cut clears rows 19–20 over the eastern drift. Retain solid rock immediately above and below each two-cell cut there. The west side can choose another elevation such as y24, or a staggered elevation such as y21 where the local rock supports it. Opening one side does not force the elevation on the other side.

## Checks against the layouts

- Confirm the west extension with controller orders and follow loads from both drills to sale. Compare each cash and order ledger debit with the selected quote.
- Build the combined west track and structures in both orders. Verify that both Arc cells and the boiler keep their track and equipment, that Fast Cart can upgrade a stacked cell, and that drilling at the endpoint leaves its track in place.
- Check both drifts of the starter landing. A reserved site can carry useful track while retaining the recovery equipment restriction.
- Leave an inward gap, select a dark pad, or select the shaft. The order must be refused without a footprint, expense, or change in route.
