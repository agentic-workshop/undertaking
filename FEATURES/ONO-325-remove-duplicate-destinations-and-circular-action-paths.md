# ONO-325 Remove duplicate destinations and circular action paths

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_paths
Satisfies Gates:
Owner Surface: hours-paths
Delegation Class: worker

## Summary

Review every cycle class and redundant path against the formal model. Make navigation and the actions on the selected subject agree.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-322

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/menu/
- mine/campaign/navigation.c
- mine/campaign/hours/
- mine/campaign/land.c
- mine/campaign/desk.c
- acceptance/undertaking-stewards/navigation/repairs/
- mine/campaign/blocks.c
- mine/campaign/directory.c
- mine/campaign/display.c
- mine/campaign/borough.c

## Acceptance Criteria

- Keep legitimate different subjects, contextual entry, tab switching and deliberate escapes. Eliminate accidental forward loops, duplicate edges and avoid consuming the caller's bookmark.
- Compare baseline and candidate on the model and replay the most costly journeys. Require no new dead ends or discarded unpaid work.

## Validation Notes

Compare baseline and candidate on the model and replay the most costly journeys. Require no new dead ends or discarded unpaid work.

## Execution Evidence

- acceptance/undertaking-stewards/navigation/repairs/README.md
- acceptance/undertaking-stewards/navigation/repairs/replay.py
- acceptance/undertaking-stewards/navigation/repairs/projections.py
- acceptance/undertaking-stewards/navigation/repairs/projections.md
- acceptance/undertaking-stewards/qualification/repairs.json
- acceptance/undertaking-stewards/qualification/comparison.json
- acceptance/undertaking-stewards/qualification/plans-orders.json
- acceptance/undertaking-stewards/navigation/README.md
