# ONO-056 Play the first journey to town and negotiate a repair

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar:
Lane:
Satisfies Gates:
Owner Surface: mine-cartridge
Delegation Class: manual

## Summary

Build a native playtest of the opening journey using the mine reticle, animated dialogue, a delayed dispatch and consequential financing.

## Why This Exists

Let JC judge the visual depth, attention costs and physical controls on the same 160 by 144 display as the operating mine.

## Dependency Notes

Depends on: ONO-052

## Read Scope

- mine/

## Write Scope

- mine/
- acceptance/undertaking-house/
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Select a place, meet animated speakers, learn of a real breakdown after a delay, review and cancel or sign different terms, then return and restore freight on the same shift. Retain existing mine controls and the release ROM.

## Validation Notes

Play the compiled CGB cartridge with pad inputs, inspect native frames, exercise the financial paths and cancellation, check the cartridge budget and rerun mine tests.

## Execution Evidence

- acceptance/undertaking-house/ONO-056.json
