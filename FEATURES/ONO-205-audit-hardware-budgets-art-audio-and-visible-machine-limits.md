# ONO-205 Audit hardware budgets, art, audio and visible machine limits

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_qualification
Satisfies Gates:
Owner Surface: hours-qualification
Delegation Class: worker

## Summary

Compare dense machinery, linked budgets, camera, timing, stack, UI bounds, staff and monster motion. Distinguish emulation from hardware evidence.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Audit hardware budgets, art, audio and visible machine limits.

## Dependency Notes

Depends on: ONO-171, ONO-172, ONO-173, ONO-174, ONO-175, ONO-187, ONO-188, ONO-189, ONO-190, ONO-191, ONO-192, ONO-199, ONO-220

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/src/zoom_render.c
- mine/campaign/hours/machinery.c
- mine/campaign/hours/machinery.h
- acceptance/undertaking-hours/qualification/host/
- acceptance/undertaking-hours/help_checks/
- acceptance/undertaking-hours/settlement/replay.py
- acceptance/undertaking-hours/operation/replay.py
- acceptance/undertaking-hours/journal/native.py
- acceptance/undertaking-hours/qualification/native/
- acceptance/undertaking-hours/heirlooms/check.sh
- acceptance/undertaking-hours/heirlooms/heirloom_test.c
- acceptance/undertaking-hours/qualification/native/run.py
- mine/src/game.c
- mine/src/render.c
- mine/src/game.h
- mine/src/hal.c
- mine/src/hal.h
- acceptance/undertaking-hours/qualification/pulse/
- acceptance/undertaking-hours/qualification/

## Acceptance Criteria

- Compare dense machinery, linked budgets, camera, timing, stack, UI bounds, staff and monster motion. Distinguish emulation from hardware evidence.

## Play and integration

Compile with mapped limits and inspect live frames where timing and capacity are tightest. Compare lens changes, body positions and sampled stack with the predecessor and retain the first failure.

Related work includes [ONO-171](ONO-171-link-a-separate-two-megabyte-house-of-hours-edition.md), [ONO-172](ONO-172-extend-working-memory-without-stealing-the-lens-or-the-stack.md), [ONO-190](ONO-190-reproduce-missing-equipment-at-high-density.md), [ONO-225](ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md).

## Validation Notes

Check every switched code interval and cross-bank call, then confirm no omitted placements on the recorded route. Mark the remaining hardware evidence separately.

Retain inputs and outcomes under `acceptance/undertaking-hours/qualification/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/qualification/README.md
- acceptance/undertaking-hours/qualification/final/link.json
- acceptance/undertaking-hours/qualification/final/native.json
- acceptance/undertaking-hours/qualification/final/host.txt
- acceptance/undertaking-hours/qualification/final/memory.json
- acceptance/undertaking-hours/qualification/final/density/results.json
- acceptance/undertaking-hours/qualification/final/pacing/results.json
- acceptance/undertaking-hours/qualification/final/audio.json
- acceptance/undertaking-hours/qualification/final/chord.json
- acceptance/undertaking-hours/qualification/final/browser/migration.json
- acceptance/undertaking-hours/qualification/pulse/results/gallery-vblank.json
- acceptance/undertaking-hours/qualification/sky/results.json
