# ONO-078 Balance away shifts against shifts at the pit

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: settlement
Satisfies Gates:
Owner Surface: campaign-settlement
Delegation Class: worker

## Summary

Balance away shifts against shifts at the pit for the Undertaking campaign.

## Why This Exists

The dividend at a trusted mine should obey the work and limits of the mine that earns it.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/settlement_test.c
- acceptance/undertaking-campaign/settlement/

## Acceptance Criteria

- Compare material changes during attended and delegated shifts. Measure multiple holdings to check that only paid labour generates returns and an exhausted vein stops paying.

## Validation Notes

Exercise the bounded model with production C state, report observed transfers and report any source of uncontrolled income.

## Execution Evidence

- acceptance/undertaking-campaign/settlement/ONO-078.json
