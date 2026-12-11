# 3× ridge parallax

ROM `bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e` and symbols `9f47032836cd639ea2aeccedae80f5e0a8bf735879a3b36a882e493e98d7d292` passed the PyBoy skyline replay. Each of the 1,412 verified LCD samples matched one complete authored ridge offset at every sampled pixel. [Camp receipt](camp.json) · [Paid-town receipt](paid-town.json)

| Check | Camp | Paid town |
| --- | ---: | ---: |
| Exact LCD samples over 11 cases | 707 | 705 |
| Delay from the camera arriving to the ridge changing on single-step taps | 11–15 LCD frames | 10–21 LCD frames |
| Field restored after closing Site Orders | Frame 3 | Frame 3 |
| Pending ridge step after closing Site Orders | Frame 7 | Frame 10 |

The steady target offset is 0, 8, or 16 px at camera depths of 0, 16, and 32 px. The foreground and reticle can arrive first. The ridge advances in complete 8 px steps while gameplay continues. Both replays show a step during held Down and during a held diagonal or its reversal. When the desired offset changes again before preparation completes, the ridge follows the latest target. Site Orders held the simulation tick, restored the same selection and view on close, and then showed the pending ridge step. [Held diagonal and reversal](camp.png) · [Paid-town panel restoration](paid-town.png)

The pad-only replay composes the editable settlement, ridge, and star art for each allowed offset. It uses the cartridge's lighting palette to compare those candidates with the native LCD image above the settlement floor. Unchanged art pixels identify the lighting palette before the replay checks pixels that differ across offsets. The comparison excludes the previous and current sprite footprints. Each sample requires a unique matching offset.

## Reproduce

Run from the repository root with the ModRetro Python environment. The ROM and its matching `.noi` must share the same base filename.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
rom=acceptance/undertaking-zoom-fix/cartridge/ono-sendai-mine.gbc
out=$(mktemp -d /tmp/ono-parallax-replay.XXXXXX)
for lane in camp paid-town; do
  "$replay_python" acceptance/undertaking-zoom-fix/visual/parallax/replay_skyline.py \
    --rom "$rom" --lane "$lane" --out "$out" \
    --expected-sha256 bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e \
    --expected-noi-sha256 9f47032836cd639ea2aeccedae80f5e0a8bf735879a3b36a882e493e98d7d292
done
```
