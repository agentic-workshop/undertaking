# ONO-019 Qualify the developed mine and contextual overlays

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-WORKS-ROM
Owner Surface: integration
Delegation Class: manual

## Summary

Tie the new game and UI to a real ROM, independent pad replay, browser and coverage/model measurements.

## Why This Exists

Excavation changes which machines can work, how cargo travels and where enemies enter. Exercise the complete journey using cartridge controls and verify the observer and state graph against that exact build.

## Dependency Notes

Depends on: ONO-017, ONO-018

## Read Scope

- none

## Write Scope

- mine/tools/
- mine/tests/preview/
- mine/tests/fsm_test.c
- mine/Makefile
- mine/build/
- acceptance/mine-works/
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md
- mine/README.md
- gates/MINE-WORKS-ROM.md
- mine/tests/host/

## Acceptance Criteria

- Paid development produces physical ore delivered to a paid surface sale. Verify menu responsiveness, seeded and spatial differences, native and browser play, stress behavior, matching ROM+NOI, expired build rejection and at least 90% line and branch coverage. Preserve the earlier hardware boot evidence separately.

## Validation Notes

Use the corresponding gate and retain source-bound test or emulator evidence.

## Execution Evidence

- acceptance/mine-works/ONO-019.json
