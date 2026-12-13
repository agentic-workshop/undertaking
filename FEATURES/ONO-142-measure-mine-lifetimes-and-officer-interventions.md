# ONO-142 Measure mine lifetimes and officer interventions

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: economy_life
Satisfies Gates:
Owner Surface: economy-life
Delegation Class: worker

## Summary

Find out why worked pits stop producing and how much ordinary work a steward can absorb.

## Why This Exists

Measure how the House can outgrow its first pit while preserving tradeoffs in money and attention.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- acceptance/undertaking-balance/life/

## Acceptance Criteria

- Measure accessible ore, first and last shipments, wages, fuel, damage, repair, cash and owner interventions for matched mine plans. Separate exhaustion from a stalled supply chain or lost officer. Compare local and unattended time across deeds.

## Validation Notes

Compile against the native R8 C model, check accounting invariants and reproduce the per-deed results.

## Execution Evidence

- acceptance/undertaking-balance/life/README.md
- acceptance/undertaking-balance/life/results.json
