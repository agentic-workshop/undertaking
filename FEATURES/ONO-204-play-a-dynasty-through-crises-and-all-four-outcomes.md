# ONO-204 Play a dynasty through crises and all four outcomes

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_journeys
Satisfies Gates:
Owner Surface: hours-journeys
Delegation Class: worker

## Summary

Play from the title through the new systems and all endings, including saved and reloaded cases, rival effects, a real officer and actual mine work. Record button inputs and screens.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Play a dynasty through crises and all four outcomes.

## Dependency Notes

Depends on: ONO-171, ONO-172, ONO-173, ONO-174, ONO-176, ONO-177, ONO-178, ONO-179, ONO-180, ONO-181, ONO-182, ONO-184, ONO-185, ONO-186, ONO-187, ONO-189, ONO-193, ONO-194, ONO-195, ONO-196, ONO-197, ONO-198, ONO-200, ONO-207, ONO-208, ONO-209, ONO-210, ONO-212, ONO-214, ONO-215, ONO-216, ONO-218, ONO-220, ONO-235

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/journeys/

## Acceptance Criteria

- Play from the title through the new systems and all endings, including saved and reloaded cases, rival effects, a real officer and actual mine work. Record button inputs and screens.

## Play and integration

Exercise the new campaign on the exact linked ROM rather than a web simulation. Capture a retainer's career, a real project, a signed case, a political trade and the old powers.

Related work includes [ONO-173](ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md), [ONO-222](ONO-222-follow-public-and-private-testimony-to-the-summit.md), [ONO-226](ONO-226-exercise-all-three-journal-generations-before-a-new-save.md), [ONO-230](ONO-230-make-the-edition-inspectable-without-a-development-environment.md).

## Validation Notes

Start at the title and record inputs through Warden, Usurper, Ascendant and Empty Chair. Match victory name, person and final ledger; inspect one cold transfer.

Retain inputs and outcomes under `acceptance/undertaking-hours/journeys/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/journeys/README.md
- acceptance/undertaking-hours/journeys/journals.zip
- acceptance/undertaking-hours/journeys/run.sh
- acceptance/undertaking-hours/journeys/depths/README.md
- acceptance/undertaking-hours/journeys/market/README.md
- acceptance/undertaking-hours/journeys/protection/README.md
- acceptance/undertaking-hours/qualification/player/parity11.json
