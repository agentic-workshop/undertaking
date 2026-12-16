# What the hands say

A drill hand or tower operator can call out a full cart or a sale. Listen for warnings about low fuel, an unpaid bill, a damaged post or an approaching enemy. When trouble passes, the hand has a short recovery line. The [catalogue and selector](../lines/README.md) include 168 fitted lines in 27 groups. A shift at two posts rotates speakers. The selector uses the existing field state without consuming the campaign’s random sequence.

The renderer anchors one bubble to a visible post. It needs space for the whole line and its tail. The reticle, cash rail, dial and working objects keep priority. When the line will not fit, it can stay silent. The bubble uses spare hardware sprites. The hand stepping out to defend a drill uses [background tiles](../../response/animation/README.md). Those are separate budgets.

[See six consecutive moments from practice 06](../../qualification/Drill-Defence.png) · [Hear the original cartridge sound](../../release/Before-the-Fungus.mp4)

## Evidence

The [renderer report](results.json) belongs to the `49d1a0f7` cartridge. The 1× and 3× replays matched all 457 visible speech pixels in each quiet, resumed and attack sample. After a pause the hand repeats the same line at the same mine tick. Unassigning the hand clears the speech. The [object and raster checks](../../audit/raster/objects.md) cover loaded patterns and scanline limits, including transitions. The [working shift replays](../lines/calm-shift.json) include live sales and alternate speakers. The [combined fight](../../response/integration/README.md) exercises the crowded window while the player can still inspect an attacker.

To reproduce these checks from the project root after building the campaign, use PyBoy and Pillow with a fresh output folder.

```sh
python3 -B acceptance/undertaking-navigation/voices/render/replay.py \
  --mine mine --out "$OUT/voice"
python3 -B acceptance/undertaking-navigation/response/host.py
```
