# ONO-311 Requalify the full game and player after changing routes

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_regression
Satisfies Gates:
Owner Surface: hours-navigation-regression
Delegation Class: worker

## Summary

Bind every final suite to the actual release hash. Retain previous economic, combat, journal, GBC and timing coverage with the updated inputs.

## Why This Exists

JC identified incompatible controls and missing contextual routes during play. The menu is the main way to play Undertaking.

## Dependency Notes

Depends on: ONO-309, ONO-310

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/
- acceptance/undertaking-navigation/
- mine/campaign/
- mine/src/

## Acceptance Criteria

- Bind every final suite to the actual release hash. Retain previous economic, combat, journal, GBC and timing coverage with the updated inputs.
- Pass cold and resumed journeys, alternate narratives, fixed-seed economy and battle, handheld budget, held and repeated buttons, browser and guide, clean release build and hash checks.

## Validation Notes

Pass cold and resumed journeys, alternate narratives, fixed-seed economy and battle, handheld budget, held and repeated buttons, browser and guide, clean release build and hash checks.

## Execution Evidence

- acceptance/undertaking-edition/release/verification.json
- acceptance/undertaking-edition/release/build-proof.json
- acceptance/undertaking-edition/qualification/README.md
