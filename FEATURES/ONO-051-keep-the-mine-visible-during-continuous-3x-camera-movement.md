# ONO-051 Keep the mine visible during continuous 3x camera movement

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: streaming
Satisfies Gates: 
Owner Surface: zoom-streaming
Delegation Class: worker

## Summary

Address long uniform-field frames during 3× travel and measure the time until useful terrain and the reticle are on screen during held and diagonal input.

## Why This Exists

An ordinary diagonal move near the surface can replace the field with a uniform colour for several tenths of a second.

## Dependency Notes

Depends on: ONO-049

## Read Scope

- acceptance/undertaking-zoom-qa/refresh/

## Write Scope

- mine/src/zoom_render.c
- mine/src/hal.c
- mine/tools/replay/

## Acceptance Criteria

- Remove full-field masking from reproducible ordinary walking routes or hold the last coherent mine view. Retain surface parallax, terrain coherence, fixed gauges, collision and custody. For explicit scale changes measure and reduce time without useful terrain. Check both edges, reversals, loaded play, existing timing and line and branch coverage gates.

## Validation Notes

Run the frame-by-frame 049 routes and original native and browser qualification on the same candidate. Record baseline and candidate counts and milliseconds for consecutive uniform field frames.

## Execution Evidence

- acceptance/undertaking-zoom-fix/README.md
