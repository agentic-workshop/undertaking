# ONO-010 Build pad-only controls and the scrolling renderer

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-INTERFACE
Owner Surface: interface
Delegation Class: worker

## Summary

Render the world and fixed HUD, and expose every mine action through context-sensitive gamepad menus.

## Why This Exists

Let an overseer act anywhere in the vertical section on the handheld using its built-in controls.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/world.h
- mine/src/sim.h
- mine/assets/
- mine/src/fsm.def

## Write Scope

- mine/src/ui.c
- mine/src/ui.h
- mine/src/render.c
- mine/src/render.h
- mine/tests/ui_test.c
- mine/tests/render_test.c
- acceptance/mine-v1/ONO-010.json
- acceptance/mine-v1/renderer/

## Acceptance Criteria

- At 160 by 144 the game shows the full 20-column shaft section, 16 scrolling world rows and two fixed HUD rows. Replays from world offset 0 through 48 and back preserve the HUD and show both world edges and rows 0 and 63 exactly once at their respective boundaries.
- D-pad movement and the adopted confirm, back, pause and context operations permit inspecting, placing, upgrading and returning to the field with the pad. Focus is visible. Cancel, boundary input and failed construction leave the selected item or world state as documented.
- Menus show relevant costs, unavailable actions and rejection reasons. HUD and context screens expose the adopted production, cash, labour, steam and threat state during play.
- Exercise surface, mid-section, depth and return transitions across tile and ring boundaries using a host display fixture. Verify the HUD stays fixed and the cursor and actors fit their budgets, with freight and maximum adopted threat occupancy. Inspect captured rendering under the actual integrated ROM in ONO-011.

## Validation Notes

Run host UI and render fixtures against the declared input, simulation and display interfaces. Save viewport and cursor assertions, prompt tests and stress-frame readings, with commands and actual reviewer in `acceptance/mine-v1/ONO-010.json`. Repeat pad and display checks on the exact ROM in ONO-011.

## Execution Evidence

- acceptance/mine-v1/ONO-010.json
