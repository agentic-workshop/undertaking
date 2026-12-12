# ONO-066 Measure agency and solvency across economic strategies

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: balance
Satisfies Gates:
Owner Surface: campaign-balance
Delegation Class: worker

## Summary

Measure agency and solvency across economic strategies for the Undertaking campaign.

## Why This Exists

Look for inaccessible services, unwinnable debt terms and strategies that make returning to the mine irrelevant.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/balance_test.c
- mine/campaign/balance_report.py
- acceptance/undertaking-campaign/balance/

## Acceptance Criteria

- Use real game actions to compare openings and to trace contrasting economic strategies across reproducible seeds. Identify assumptions, starts and failure modes.

## Validation Notes

Re-run on the integrated host build, report the spread of outcomes and evaluate cases where a policy fails separately from a game lock.

## Execution Evidence

- acceptance/undertaking-campaign/balance/ONO-066.json
