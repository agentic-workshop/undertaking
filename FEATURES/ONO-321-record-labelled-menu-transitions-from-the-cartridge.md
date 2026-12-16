# ONO-321 Record labelled menu transitions from the cartridge

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_observe
Satisfies Gates:
Owner Surface: hours-observe
Delegation Class: worker

## Summary

Capture the state, subject, tab, leaf, selection, action, return context, cost and transition from native button input. Preserve old release evidence.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-307

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-stewards/navigation/observe/

## Acceptance Criteria

- Cover every configured menu family using a full page inventory, journeys and classified boundaries. Include the named risk loop, controller return, forms, map selection, and help.
- Run the explorer against both builds. Record queue closure, known omissions, rendering, and return mismatches with exact witnesses.

## Validation Notes

Run the explorer against both builds. Record queue closure, known omissions, rendering, and return mismatches with exact witnesses.

## Execution Evidence

- acceptance/undertaking-stewards/navigation/observe/README.md
- acceptance/undertaking-stewards/navigation/observe/sweep.py
- acceptance/undertaking-stewards/navigation/observe/journeys.py
- acceptance/undertaking-stewards/navigation/observe/field.py
- acceptance/undertaking-stewards/navigation/observe/field.md
- acceptance/undertaking-stewards/qualification/field.json
- acceptance/undertaking-stewards/qualification/model-manifest.json
- acceptance/undertaking-stewards/qualification/coverage.md
