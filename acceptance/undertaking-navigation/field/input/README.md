# Live pit input qualification

Select enters Core from the working field, pause and local overlays. Tap B to return from the books to the same pit, lens, viewport and selected cell. The Pause entries for House Journal and Illustrated Codex retain their selected row on return. Mine Command remains available from Core.

In the working pit, tap B to go back one level. Hold B for about half a second to close all local mine overlays. The controller consumes the release after a hold. A+B still changes lenses, including while a spend warning is open. The warning returns focus to Cancel after the lens changes.

Choose Info under a living creature to open its card. Where the reticle covers multiple creatures or plant on the same site, the picker also offers Ground and Plant. Creatures have a health reading in the picker. Repeated names receive an ordinal so the player can tell the rows apart. The creature card closes back to the live field.

Run the native probe against a linked Hours ROM and its matching `.noi` from the repository root.

```sh
python3 -B acceptance/undertaking-navigation/field/input/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /tmp/undertaking-field-input --integrated
```

The same probe can start with `--save acceptance/undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav` to qualify the linked ROM with a pre-existing battery save.

Run `python3 -B acceptance/undertaking-navigation/field/early-core.py --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/undertaking-early-core` to check the first repair from a fresh cartridge. It checks the pre-repair command menu, both lenses after repair, a cancelled transfer, and a signed $32 transfer before Inez’s introduction. [Early Core evidence](../early-evidence/observations.json)

The probe enters the mine through ordinary pad input. It checks origin, reticle, lens, pit, selected menu and clock before and after excursions in both lenses. It also checks the held-B deadline and that neither a B hold nor A+B can authorize the selected spend warning. Controlled creature fixtures cover the seven species, a giant's upper square, a live lift sharing the reticle with two creatures, and two vines with different health.

The [isolated cold-opening run](isolated/observations.json) and [battery checkpoint run](isolated/from-save.json) use the private Hours build with the field hooks, cash warning and meter. They include both lenses, 70 frozen LCD frames per ordinary book visit, held Back in 32–33 frames, and all seven card routes. The [camera run](isolated/camera.json) matches 124 simulation ticks across overview, detail and mixed routes, with worst pans of five and seven LCD frames in overview and detail. The `--integrated` run additionally checks Core's Mine Command entry, the seven illustration IDs and the selected creature's actual health on the card.
