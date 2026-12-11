# ONO-050 Give each 3x mine object a single stable sprite

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: renderer
Satisfies Gates: 
Owner Surface: zoom-renderer
Delegation Class: worker

## Summary

Correct overlapping compact and detailed art and stabilize representation through normal simulation and camera refreshes.

## Why This Exists

The current renderer publishes a compact sprite and supplements it with pieces of the full sprite.

## Dependency Notes

Depends on: ONO-046

## Read Scope

- mine/assets/zoom/

## Write Scope

- mine/src/
- mine/tests/
- acceptance/undertaking-zoom-qa/candidate/

## Acceptance Criteria

- Choose a complete full or compact representation for each entity. Preserve reticle, freight, panel and HUD, tile leases, OAM limits and timing. Compare consecutive native frames and retain 90 percent executable line and branch coverage before promoting a release.

## Validation Notes

Exercise the active shift on the baseline and on the candidate, including crowding and visible detail during motion.

## Execution Evidence

- acceptance/undertaking-zoom-fix/sprites/README.md
