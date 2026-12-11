# ONO-042 Stream the projected mine on both native camera axes

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: zoom-native-renderer
Satisfies Gates: MINE-ZOOM
Owner Surface: zoom-native-renderer
Delegation Class: worker

## Summary

Prepare the two-axis metatile projection, bounded BG streaming and dynamic compositing modules for integration.

## Why This Exists

The 3× field spans only part of the mine on each axis and needs a streamer that handles both clipped logical edges and hardware map wrap.

## Dependency Notes

Depends on: ONO-040

## Read Scope

- references/undertaking/zoom.md
- gates/MINE-ZOOM.md
- mine/src/render.c
- mine/src/hal.c
- mine/tests/host/
- references/undertaking-zoom/capacity/

## Write Scope

- mine/src/zoom_projection.c
- mine/src/zoom_projection.h
- mine/src/zoom_render.c
- mine/src/zoom_render.h
- mine/tests/host/zoom_render_test.c
- acceptance/undertaking-zoom/renderer/

## Acceptance Criteria

- Keep narrow interfaces for canonical coordinates, displayed mode, wide world-pixel origins, signed clipping, and explicit BG-ring and hardware register conversions. Keep the 1× 20-column overview and fixed 160 × 128 field mapping.
- Implement a bounded ID/attribute/pattern queue with dirty revisions and wrap-aware strip updates. Align publication of scroll, map, patterns, OAM, panel and fixed HUD. Across direction changes, large jumps and seed resets, expose only a coherent frame or admitted transition.
- Enforce 40 OAM entries per frame and 10 per scanline after clipping, with deterministic compaction and decorative shedding. Keep selection, loaded freight, threat and defence cues identifiable in dense field cases.

## Validation Notes

Use a host HAL fixture and scratch native wiring to test both axes, large offsets, partial cells and objects, wrap, clipped HUD rows, panels, queue limits and recovery. Record native timing and memory against ONO-040. Production entry-point and HUD wiring belong to ONO-045.

## Execution Evidence

- acceptance/undertaking-zoom/renderer/README.md
