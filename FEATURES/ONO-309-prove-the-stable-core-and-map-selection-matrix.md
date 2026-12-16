# ONO-309 Prove the stable Core and map selection matrix

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_navigation_matrix
Satisfies Gates:
Owner Surface: hours-navigation-matrix
Delegation Class: worker

## Summary

Cover representative real journeys and an exhaustive reachable map and machine checklist in addition to the existing route sweeps.

## Why This Exists

JC identified incompatible controls and missing contextual routes during play. The menu is the main way to play Undertaking.

## Dependency Notes

Depends on: ONO-301, ONO-302, ONO-303, ONO-304, ONO-305, ONO-306, ONO-307, ONO-308, ONO-312, ONO-313, ONO-314, ONO-315, ONO-316

## Read Scope

- mine/campaign/
- mine/src/
- mine/house/
- acceptance/undertaking-navigation/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/context/
- acceptance/undertaking-edition/audit/
- acceptance/undertaking-edition/returns/
- acceptance/undertaking-edition/verify.py
- mine/campaign/playtest.py

## Acceptance Criteria

- Cover representative real journeys and an exhaustive reachable map and machine checklist in addition to the existing route sweeps.
- Compare each highlighted asset to its actual destination, confirm no early mutations or incorrect appointments, test current and distant views, both lenses, restores and exits.

## Validation Notes

Compare each highlighted asset to its actual destination, confirm no early mutations or incorrect appointments, test current and distant views, both lenses, restores and exits.

## Execution Evidence

- acceptance/undertaking-edition/qualification/README.md
- acceptance/undertaking-edition/release/verification.json
