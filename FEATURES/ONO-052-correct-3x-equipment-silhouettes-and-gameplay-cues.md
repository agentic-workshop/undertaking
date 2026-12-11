# ONO-052 Correct 3x equipment silhouettes and gameplay cues

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: art
Satisfies Gates: 
Owner Surface: zoom-art
Delegation Class: worker

## Summary

Give active machinery one visual body and make drill tiers, loaded carts, lifts and hostile families readable in moving game scenes.

## Why This Exists

The drill cell already contains an entire machine in the background before its sprite is drawn. Both drill tiers can inherit the same background silhouette.

## Dependency Notes

Depends on: ONO-049

## Read Scope

- acceptance/undertaking-zoom-qa/art-review/

## Write Scope

- mine/assets/zoom/
- mine/tools/art/zoom_export.py
- mine/src/render.c
- mine/tests/art/

## Acceptance Criteria

- Audit ownership of static bed, rail, machinery and moving parts. Make regular and heavy drills distinguishable on bare, ordinary and fast track. Check wheels on rail, cage on cable, worker proportion and hostile silhouettes in native moving scenes and crowded compact fallbacks. Preserve the Victorian art style.

## Validation Notes

Compare native frames against authored roles and prove the relevant pixels reached the LCD. Check both drill orientations and tiers, animation cycles, occlusion, the idle and running cases, and 1× regressions.

## Execution Evidence

- acceptance/undertaking-zoom-fix/equipment/README.md
