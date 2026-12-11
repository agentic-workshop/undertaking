# ONO-050 native sprite composition

The selected Undertaking ROM is `bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e`. The matching symbols are `9f47032836cd639ea2aeccedae80f5e0a8bf735879a3b36a882e493e98d7d292`. Two independent cold PyBoy runs reproduced the trace and all five captures byte for byte.

The public-pad replays sampled 307 coframed LCD images across the opening, held Down and Up shaft pans, and the paid mine. The witness matched 542 complete full poses and 640 complete compact poses against the linked atlas, with zero mixed poses. It saw zero representation changes in consecutive samples, across 33 same-anchor simulation refresh comparisons, and across five same-anchor camera refresh comparisons. All 192 expected cage pixels matched the native shaft image. [Replay trace](candidate-obj.json) · [Replay result](replay.log) · [Starter shaft](shaft-complete.png) · [Held Down](shaft-down-complete.png) · [Held Up](shaft-up-complete.png)

Each composition observation reads current OAM, the published role and the resident VRAM pattern bytes. The LCD sample summarizes visible pixels after the scanout. The paid route waits for a settled frame before its next pad action if the fixed capture window ends during a redraw. The motion check compares the same role at its world anchor across successive camera positions a cell or less apart in the same simulation tick. The trace retains the actual LCD frame numbers, the held input intervals, and the camera positions. [Native shallow pan timing method](../visual/SURFACE-SWEEP.md) · [Flashed baseline diagnosis](../../undertaking-zoom-qa/sprites/README.md)

## Reproduce

Run from the project root with the selected ROM, its matching NOI, and the corresponding source. The script verifies both artifact digests and compares all three generated atlas pattern pages with the bytes linked into the ROM. Give each cold run a new output directory.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" acceptance/undertaking-zoom-fix/sprites/verify-candidate-obj.py \
  --project "$PWD" --rom "$candidate_rom" \
  --expected-sha256 bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e \
  --expected-noi-sha256 9f47032836cd639ea2aeccedae80f5e0a8bf735879a3b36a882e493e98d7d292 \
  --motion --out "$new_output_directory"
```
