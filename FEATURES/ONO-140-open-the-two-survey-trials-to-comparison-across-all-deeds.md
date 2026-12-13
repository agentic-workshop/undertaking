# ONO-140 Open the two survey trials to comparison across all deeds

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: fieldbook
Satisfies Gates:
Owner Surface: survey-fieldbook
Delegation Class: worker

## Summary

Build a local playtest companion for comparing the two trials and choosing a reproducible deed.

## Why This Exists

Check whether geography changes real economic choices before tuning the cartridge.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/

## Write Scope

- acceptance/undertaking-survey/economy/
- acceptance/undertaking-survey/README.md
- README.md

## Acceptance Criteria

- Use the two native runs. Report the distribution, traceable seeded differences, method and limits. Check model data and the local reader without changing the tested cartridge.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-survey/.

## Execution Evidence

- acceptance/undertaking-survey/ONO-140.json
