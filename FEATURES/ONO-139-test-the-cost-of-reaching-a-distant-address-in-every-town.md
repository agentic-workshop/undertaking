# ONO-139 Test the cost of reaching a distant address in every town

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: city_balance
Satisfies Gates:
Owner Surface: survey-city-balance
Delegation Class: worker

## Summary

Measure the cost, rent and influence of reaching a distant block versus an adjacent alternative.

## Why This Exists

Check whether geography changes real economic choices before tuning the cartridge.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/

## Write Scope

- acceptance/undertaking-survey/economy/city/

## Acceptance Criteria

- Use the actual R8 game model and deterministic controls. Count failures honestly. Report cost, value, assumptions and per-seed comparisons.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-survey/.

## Execution Evidence

- acceptance/undertaking-survey/ONO-139.json
