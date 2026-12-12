# ONO-057 Preserve 3x equipment detail when threats enter Saint Orra builds

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar:
Lane:
Satisfies Gates:
Owner Surface: zoom-renderer
Delegation Class: manual

## Summary

Integrate detail retention from the local sprite patch into the Saint Orra cartridge.

## Why This Exists

In a crowded 3x view a newly visible threat can force equipment and freight into one-tile artwork even when some full poses still fit.

## Dependency Notes

Depends on: ONO-050, ONO-056

The named build `undertaking-house-zoom@r1` covers this feature. [Build membership](../dispatch/build-scopes.json)

## Read Scope

- mine/src/
- acceptance/undertaking-house/

## Write Scope

- mine/src/zoom_render.c
- mine/tests/probes/zoom_render.c
- mine/house/
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md
- acceptance/undertaking-house-zoom/

## Acceptance Criteria

- Retain eligible full equipment poses through a threat arrival and keep every admitted cue within hardware sprite limits.
- Pass native timing for the exact Saint Orra ROM, including six-frame input response, eight-frame pans, and 24-frame p95 simulation cadence under load.

## Validation Notes

Run the renderer host fixture, exact House cartridge replays, and native zoom timing gates. Record ROM and linker symbol hashes before any Player 01 write.

## Execution Evidence

- acceptance/undertaking-house-zoom/ONO-057.json
