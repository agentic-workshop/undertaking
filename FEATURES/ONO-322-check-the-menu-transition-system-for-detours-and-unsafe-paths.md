# ONO-322 Check the menu transition system for detours and unsafe paths

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_model
Satisfies Gates:
Owner Surface: hours-model
Delegation Class: worker

## Summary

Build a machine-readable labelled transition system from native runtime evidence. Compare it to the full source inventory. Separate navigation from Back, tabs, reading, commits and world movement.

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

- acceptance/undertaking-stewards/navigation/model/

## Acceptance Criteria

- Detect unexpected same-subject cycles, duplicate actions, self links, unexplained gaps, invalid destinations and unsafe returns. Supply concrete traces and a failing exit status for violated contracts.
- Run positive and negative fixture tests, compare signed and candidate sweeps, report residual links by class, dependencies and coverage.

## Validation Notes

Run positive and negative fixture tests, compare signed and candidate sweeps, report residual links by class, dependencies and coverage.

## Execution Evidence

- acceptance/undertaking-stewards/navigation/model/README.md
- acceptance/undertaking-stewards/navigation/model/check.py
- acceptance/undertaking-stewards/navigation/model/inventory.py
- acceptance/undertaking-stewards/navigation/model/test_check.py
- acceptance/undertaking-stewards/qualification/model-tests.txt
- acceptance/undertaking-stewards/qualification/comparison.json
- acceptance/undertaking-stewards/qualification/model-manifest.json
- acceptance/undertaking-stewards/navigation/README.md
