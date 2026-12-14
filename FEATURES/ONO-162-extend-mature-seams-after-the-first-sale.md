# ONO-162 Extend mature seams after the first sale

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_seams
Satisfies Gates:
Owner Surface: balance-seams
Delegation Class: worker

## Summary

Preserve the accident and the first sale. Change later field and crew extraction while increasing finite shallow reserves on new leases.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-151

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- mine/src/sim.c
- mine/campaign/vault.c
- mine/campaign/letters.c
- mine/campaign/shifts.c
- mine/campaign/trial/seams.inc
- acceptance/undertaking-trials/seams/

## Acceptance Criteria

- Keep each deposit below the terrain sentinel and mature rigs viable. Never replenish a loaded or imported lease. Preserve starting tick, freight and opening finance.

## Validation Notes

Replay the founding accident and first truck, known deposits, multi-pit swaps, freight conservation, repairs, upgrades, direct and desk clocks.

## Execution Evidence

- acceptance/undertaking-trials/seams/README.md
- acceptance/undertaking-trials/seams/seams.c
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/charter/terms.json
