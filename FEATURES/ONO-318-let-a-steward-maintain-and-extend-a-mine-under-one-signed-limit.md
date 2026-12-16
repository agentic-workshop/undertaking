# ONO-318 Let a steward maintain and extend a mine under one signed limit

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_mandates
Satisfies Gates:
Owner Surface: hours-mandates
Delegation Class: worker

## Summary

Retain a single job, one project and a separate standing authority. Reuse the native survey, crew, fuel, equipment and travel systems. Cap the entire instruction and reserve $12 for the House.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-317

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/plans.c
- mine/campaign/hours/orders.h
- mine/campaign/hours/hours.c
- mine/campaign/hours/state.h
- mine/campaign/hours/coal.inc
- mine/campaign/hours/fuel.c
- mine/campaign/shifts.c
- acceptance/undertaking-stewards/planner/

## Acceptance Criteria

- Run at most one funded job per eligible shift. Pause for missing resources, recover exhausted hands safely, maintain disabled equipment and stop on withdrawal or loss of authority. Old saves keep their former authorisations.
- Exercise legal works, estimates, full budget, no extra hire or coal bid, interruptions, remote archives, persistence and settlement. Measure bank use and elapsed ticks.

## Validation Notes

Exercise legal works, estimates, full budget, no extra hire or coal bid, interruptions, remote archives, persistence and settlement. Measure bank use and elapsed ticks.

## Execution Evidence

- acceptance/undertaking-stewards/planner/README.md
- acceptance/undertaking-stewards/planner/check.c
- acceptance/undertaking-stewards/planner/check.sh
- acceptance/undertaking-stewards/qualification/planner.txt
- acceptance/undertaking-stewards/qualification/steward.json
- acceptance/undertaking-stewards/trials/NATIVE-RESULTS.md
