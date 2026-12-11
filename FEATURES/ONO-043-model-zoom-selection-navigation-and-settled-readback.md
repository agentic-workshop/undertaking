# ONO-043 Model zoom selection navigation and settled readback

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: zoom-controls-and-model
Satisfies Gates: MINE-ZOOM
Owner Surface: zoom-controls-and-model
Delegation Class: worker

## Summary

Prepare the pad controller, camera policy, executable graph fragment and matched telemetry projection for integrated wiring.

## Why This Exists

The mine needs same-site actions at both scales and a browser observer that reads the same visible frame and freight state as the player.

## Dependency Notes

Depends on: ONO-040

## Read Scope

- references/undertaking/zoom.md
- gates/MINE-ZOOM.md
- mine/src/ui.c
- mine/src/game.c
- mine/src/fsm.def
- mine/tools/preview/
- mine/tools/inspect/

## Write Scope

- mine/src/zoom_controls.c
- mine/src/zoom_controls.h
- mine/src/zoom_fsm.def
- mine/tests/zoom_controls_test.c
- mine/tools/preview/zoom-view.js
- references/undertaking-zoom/model/
- acceptance/undertaking-zoom/model/

## Acceptance Criteria

- Use the accepted pad route without changing the meanings of site A, contextual B, Select Mine Office, Start pause or D-pad movement. Track the reticle in world cells, refocus it on switch, follow and clamp both axes, and exercise Return to Surface, pause and restart.
- Define the boundary between canonical state, transient session selection, requested view, displayed view, render caches and replay records. Add stable modeled edges for mode selection, pan at both axes, settled presentation, reversal and fallback. Resolve pending requests and buttons unambiguously.
- Specify exact-ROM and symbol-bound readback in which mode, camera X and Y, SCX and SCY, cursor, HUD, panel, display generation and tick refer to one settled frame. Project and clip browser freight markers, keeping holder, cargo and handoff identity tied to that same observation.

## Validation Notes

Exercise the standalone controller and trace fixtures with current model, pad, new-shift and freight semantics. Preserve reproducible cases and the versioned telemetry layout. Integrate shared UI, graph generation, inspectors and preview bridge in ONO-045.

## Execution Evidence

- acceptance/undertaking-zoom/model/controller/result.json
