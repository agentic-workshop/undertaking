# ONO-277 · Equipment impact and service signals

A pale strike and copper fragments mark the equipment a creature actually hits. The impact has two poses and lasts four mine ticks. The red crossed plate stays on equipment with zero HP. The amber plate stays while a post, steam, freight, lift or buffer condition prevents operation. A staffed turret with no target retains its ordinary shape. The lift's impact appears at the winch, where creatures attack it. If the lift breaks, its stopped carriage carries the red plate as well.

Bell mites mark a cart when the brake takes effect. A giant marks the cart at its landing cell after a successful shove. In both cases the amber plate clears when the cart can move again. The gallery rails retain their track pattern. Standing plant uses existing background leases, and the carriage and carts keep their existing OAM entries. The visual timer uses three bytes of transient RAM.

## Native replay

The replay cold boots seed `51A7` and works through the opening. It stages precise enemy wind-ups and vulnerable equipment in simulation memory, then advances the real freight, combat and display routines. It uses the pad for lens changes, panning and repairs. For each cell it matches the next RGB LCD frame against the captured CGB tile and sprite data. A controlled 24-position mine follows the [prior crowding plan](../../undertaking-hours/machines/README.md) with 16 yard turrets and five gallery turrets. The replay visits all 21 added positions in both lenses and checks the sprite ceiling.

```sh
make -C mine campaign-hours-check
python3 -B acceptance/undertaking-navigation/plant/replay.py --mine mine --out /tmp/undertaking-plant
```

Use PyBoy and Pillow with the ROM's matching symbol and generated art files. The saved frames are native 160 × 144 emulator captures.

## Observed

The isolated build `9d7f935d` passed the ROM link audit and the [host combat and freight checks](combat-host.txt). The [native replay](native/results.json) matched every sampled plant tile to its LCD pixels. The drill kept its ordinary cut throughout the attacking creature's wind-up. The strike appeared on the HP-loss tick, switched to chips two ticks later, and was replaced by the red plate after two more. Both lens replays then cleared that plate through a paid repair. The 3× winch repair cleared the plate while the simulation tick was still unchanged.

| State | Overview | Detail |
| --- | --- | --- |
| Drill strike | [Frame](native/overview/drill-impact.png) | [Frame](native/detail/drill-impact.png) |
| Broken drill | [Frame](native/overview/drill-offline.png) | [Frame](native/detail/drill-offline.png) |
| Repaired winch | [Frame](native/overview/winch-repaired.png) | [Frame](native/detail/winch-repaired.png) |
| Bell mite emergency brake | [Frame](native/overview/cart-mite-braked.png) | [Frame](native/detail/cart-mite-braked.png) |
| Staffed turret waiting for targets | [Frame](native/crowd/staffed-turret-waiting-1x.png) | [Frame](native/crowd/staffed-turret-waiting-3x.png) |

The crowded mine displayed all 24 registered machines. Three creatures hit three separate stations during the same tick. That native 3× frame used 25 objects and peaked at eight on one scanline. With 24 machines still registered, the 20-tick cadence measured 17 frames at the 95th percentile in overview and 18 in detail. The slowest measured interval was 18 frames in each lens. [Simultaneous strikes](native/crowd/three-same-tick-strikes-3x.png) · [Native replay](native/results.json)

## Integrated navigation replay

The integrated build `5cd0c4e9` passed both lenses and the crowded mine. The replay pans the staffed turret clear of the cash rail and shift dial so it can compare all 576 pixels of the 3× cell. The drill's strike, chips, broken plate and paid repair appeared at ticks 50, 52, 54 and 61 in each lens. All three same-tick strikes matched their full cells and used 25 objects, with a peak of eight on one scanline. The 24-machine cadence measured 18 frames at the 95th percentile in each lens.
