# ONO-164 Keep trial charters and existing journals separate

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_journal
Satisfies Gates:
Owner Surface: balance-journal
Delegation Class: worker

## Summary

Carry loaded rules, Chapel price and bound mandates safely through a trial journal.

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

- mine/campaign/journal.c
- mine/campaign/trial/journal.inc
- acceptance/undertaking-trials/journal/

## Acceptance Criteria

- Read existing v4 and v5 slots. Store experiment settings in a validated v6 record. Do not reinterpret older payload bytes. Keep the normal save format, both fallback slots and memory ceilings.

## Validation Notes

Check migration, corrupt or interrupted records, temporary storage, malformed rule bytes, full three-pit saves and campaign continuity.

## Execution Evidence

- acceptance/undertaking-trials/journal/README.md
- acceptance/undertaking-trials/journal/host.c
- acceptance/undertaking-trials/journal/native.py
- acceptance/undertaking-trials/qa/host.json
- acceptance/undertaking-trials/player/browser.json
