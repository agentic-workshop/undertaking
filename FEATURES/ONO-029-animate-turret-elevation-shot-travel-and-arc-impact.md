# ONO-029 Animate turret elevation, shot travel and arc impact

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: tactical-layout
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: tactical-layout-29
Delegation Class: worker

## Summary

Show a rising emplacement, travelling shot or electrical arc to the actual target, a single accounted hit, and recovery. Exercise loss of power, expired target and sprite saturation.

## Why This Exists

Make an active defence readable in the side elevation. The player should see which emplacement responds, which threat it selects and when the hit lands.

## Dependency Notes

Depends on: ONO-027

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/src/sim_combat.c
- mine/src/sim.c
- mine/src/render.c
- mine/src/fsm.def
- mine/tests/defence_fx_test.c
- mine/assets/defence.txt
- mine/assets/sprites.txt
- mine/src/sim.h
- mine/src/sim_internal.h
- mine/tests/render_test.c
- acceptance/mine-enrichment/ONO-029.json
- acceptance/mine-enrichment/node-defence/

## Acceptance Criteria

- An allocated, intact turret raises its barrel from a fixed pad when it acquires the nearest live threat within its existing Manhattan range. Slot order breaks ties. A normal shot and an Arc pulse use distinct sprites and advance along the path toward that same target.
- The first hit occurs three simulation ticks after acquisition. The impact displays at the hit location and applies the resolved damage once before the threat update. With uninterrupted power and a live target in range, repeat impacts remain 12 ticks apart for a regular turret and eight for an Arc.
- Power loss, disablement and target retirement or death before impact cancel the pending damage. Retiring and reusing a threat slot cannot redirect an in-flight effect. Pausing holds the firing state.
- The runtime graph and traced scenario cover acquisition, launch, hit, settling and both active cancellation edges. The renderer preserves its 40-object total and 10-object scanline limits, including a crowded gallery and a panel covering the shot.

## Validation Notes

Replay basic and Arc defence with the production simulation and renderer. Check launch and movement before the first HP change, the impact world cell, recovery and cancel paths. Run `make -C mine coverage`. Bind an independent node verdict to source, commands and evidence. Record the two effects on an exact-ROM, pad-built cartridge replay during integration.

## Execution Evidence

- acceptance/mine-enrichment/ONO-029.json
