# ONO-192 · Mine actors in the House of Hours

Bell mites have copper bells and legs, and Flintbacks carry mint-coloured stone ridges. Giant fungus walks under a red gilled cap. Giant ooze rolls under a pale crest. The giants have two walking poses and a distinct wind-up. The [exported pixel plate](plate.png) shows the 8- and 16-pixel overview cuts, the 3× field cuts, and the low-width poses for a crowded view.

## Native replay

PyBoy ran the 2 MiB Hours candidate with ROM SHA-256 `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`. Both lens runs reproduce the same wind-up and impact ticks.

| Scene | Native result at 1× and 3× |
| --- | --- |
| Giant fungus | Braces left on tick 50 and pushes a Flintback from column 9 to 8 on tick 58. The fungus walks into the vacated column 9 on tick 63. Its wind-up uses four overview pieces and thirteen detail pieces. |
| Giant ooze | Braces right on tick 50 and pushes a Flintback from column 8 to 10 on tick 58. A Bell mite is also visible. The ooze's complete wind-up uses four overview pieces and eight detail pieces in the crowd cut. |
| Camera edge | Pan the 3× view right with the pad. Nine of the fungus's thirteen pieces remain at the left edge, with positions and flips matched against the native tiles. Returning to 1× at the same tick restores all four overview pieces. |
| Native OAM | The captured scenes use at most 22 objects and seven entries on any scanline. The sheets match the uploaded VRAM pattern, palette, orientation and position of each visible body piece. The measured map cell also matches the 160 × 144 LCD pixel for pixel. |

[Fungus wind-up, 1×](native/fungus-windup-1x.png) · [Fungus wind-up, 3×](native/fungus-windup-3x.png) · [Fungus step](native/fungus-step-3x.png) · [Camera edge](native/fungus-edge-3x.png) · [Zoom back](native/fungus-zoom-back-1x.png)

[Ooze before, 3×](native/ooze-before-3x.png) · [Ooze wind-up, 3×](native/ooze-windup-3x.png) · [Ooze after, 3×](native/ooze-after-3x.png) · [All model snapshots and frame hashes](native/replay.json)

The replay uses the pad from cold boot to the first mine. It then inserts three packed enemy records to start repeatable encounters. The cartridge runs targeting, wind-up, displacement, the subsequent step and all rendering from that point. Pad inputs control the camera. The [machinery replay](../machines/README.md) records the staffed drill and paid post transfer at both scales. These records cover emulator observations. The hardware screen remains untested.

## Budget and reproduction

The [host admission probe](budget.txt) reserves complete visible stamps with the production OAM arbiter. It tested two full wide bodies, three crowded bodies with a reticle and freight cue, and a forced rollback to a complete narrower stamp. Its maximum was 26 objects and nine entries on one scanline. Overview creatures upload to OBJ slots 55–82, below the sky lease at 112. The integrated detail OBJ atlas held 382 patterns and uses the existing 64-slot resident cache. Actor cuts and their metadata occupy bank 81 on this link.

Run with PyBoy 2.9 and Pillow from the repository root. Use the build whose ROM and symbol hashes match the recorded candidate.

```sh
scratch=$(mktemp -d)
python3 -B acceptance/undertaking-hours/actors/replay.py --mine mine \
  --rom mine/build/campaign-hours/undertaking.gbc --out "$scratch/native"

cc -std=c99 -Wall -Wextra -Werror -pedantic \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/build/campaign-hours \
  acceptance/undertaking-hours/actors/check.c mine/campaign/hours/giants.c \
  mine/src/zoom_objects.c -o "$scratch/check"
"$scratch/check"

python3 -B acceptance/undertaking-hours/actors/plate.py \
  mine/build/campaign-hours "$scratch/plate.png"
```
