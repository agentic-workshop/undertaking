# ONO-248 field guidance

The native controller replay uses deed 51A7. It takes the Repair and Tithe agreements, mutes the House, and follows the visible controls in both field lenses. The [observations](observed.json) record the tested ROM hash, exact pad trace, readbacks and 160 × 144 captures.

- The Repair truck sold six ore for $30, paid $7 to the lender and added $23 to the pit, bringing the till to $61. The Tithe truck also sold six ore for $30 and paid all $30 to the lender. The till rim acknowledged both deliveries. Select opens Mine Command. Mine Status then has a fourth page with the breakdown and the current pit till. A cold restore after the first delivery keeps the usual three pages and a later delivery leaves the first-load glint off.
- The east drill at 12,8 showed **Built. Needs a hand.** The west route still sold ore while the east face held its stock. INFO brought up the Crew Book for that exact drill. After hiring and posting, its load reached two and the seam fell from 67 to 65. Both lenses showed **Cutting**.
- Mine Readings showed Wave 1 with one hostile and later showed the wave had passed. While the first boiler burned the last scoop, a spare boiler showed **Standby**. After the fire died, the staffed west drill showed **Steam short** with 27 ore remaining.

The native verification used PyBoy with sound off. The existing host field replay and the cartridge link check also passed.

```sh
python3 -B acceptance/undertaking-shift-clock/controls/field/replay.py /tmp/field-readings
```
