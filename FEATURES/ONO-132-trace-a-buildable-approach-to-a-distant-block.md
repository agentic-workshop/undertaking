# ONO-132 Trace a buildable approach to a distant block

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: approach
Satisfies Gates:
Owner Surface: survey-approach
Delegation Class: worker

## Summary

Use contiguous legal blocks in one ward to advise where to expand towards the target.

## Why This Exists

Let the geography of neighbouring leases and existing lines guide the next investment.

## Dependency Notes

Depends on: ONO-129

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/blocks.c
- mine/campaign/streets.c
- mine/campaign/streets.h
- mine/campaign/approach.c
- mine/campaign/approach_test.c
- acceptance/undertaking-survey/approach/

## Acceptance Criteria

- Bounded search, seed sweeps and obstacles. Identify next block and distance. Review first step separately and return to target without buying.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-survey/.

## Execution Evidence

- acceptance/undertaking-survey/ONO-132.json
