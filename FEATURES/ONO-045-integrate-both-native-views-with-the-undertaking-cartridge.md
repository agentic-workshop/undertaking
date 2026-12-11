# ONO-045 Integrate both native views with the Undertaking cartridge

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: zoom-integration
Satisfies Gates: MINE-ZOOM
Owner Surface: zoom-integration
Delegation Class: worker

## Summary

Bind production art, mode control, graphics streaming, model and exact-ROM observers to Undertaking's entry, reading and field play.

## Why This Exists

Standalone proofs need one candidate that preserves the entry and reading features and the same mine at either scale.

## Dependency Notes

Depends on: ONO-039, ONO-042, ONO-043, ONO-044

## Read Scope

- references/undertaking/zoom.md
- gates/MINE-ZOOM.md
- mine/
- references/undertaking-zoom/
- acceptance/undertaking-opening/

## Write Scope

- mine/Makefile
- mine/README.md
- mine/src/game.c
- mine/src/render.c
- mine/src/render.h
- mine/src/hal.c
- mine/src/hal.h
- mine/src/ui.c
- mine/src/ui.h
- mine/src/fsm.c
- mine/src/fsm.def
- mine/src/fsm.h
- mine/src/banking.h
- mine/src/hud.c
- mine/tests/
- mine/tools/art/
- mine/tools/coverage/
- mine/tools/fsm_graph.py
- mine/tools/inspect/
- mine/tools/model/
- mine/tools/preview/
- mine/tools/replay/
- mine/build/
- references/undertaking-zoom-state-machine.md
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-zoom/integration/

## Acceptance Criteria

- Wire the two views and admitted bank layout to the exact accepted Undertaking baseline. Boot, enter New Game, read and leave the Codex, use the existing field controls and overlays, change zoom at the same site and return to the overview.
- Keep the game rules on the existing canonical coordinates and containers. Check the shared paid command path, exact footprint and debit, no state change on refusal, same selected site and no lost custody or lost tick through menus, switching and fallback.
- Update source and asset inventories, generated state model, native controller replays, browser view and readback through normal entry points. Preserve exact candidate hashes, matching symbols, reproducible build commands and same-frame HUD, camera, sprite, model and freight observations.

## Validation Notes

Run make -C mine qualify and the documented art, paired gameplay, zoom timing, whole-runtime coverage and browser fixtures. Identify one candidate ROM for ONO-046 with recorded host and native review results and remaining qualification checks.

## Execution Evidence

- acceptance/undertaking-zoom/integration/ONO-045.json
