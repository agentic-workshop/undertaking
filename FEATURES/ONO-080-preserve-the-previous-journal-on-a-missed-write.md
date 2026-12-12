# ONO-080 Preserve the previous journal on a missed write

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: recovery
Satisfies Gates:
Owner Surface: campaign-recovery
Delegation Class: worker

## Summary

Preserve the previous journal on a missed write for the Undertaking campaign.

## Why This Exists

A stale SRAM byte must not be accepted as a new journal entry.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/journal.c
- acceptance/undertaking-campaign/recovery/

## Acceptance Criteria

- Check the intended contents against SRAM while writing. Preserve the previous sound copy and refuse promotion of a different or invalid record.

## Validation Notes

Play on a second core, simulate a missing storage write, verify refusal and cold restart, repeat with functioning RAM and a missing bank.

## Execution Evidence

- acceptance/undertaking-campaign/recovery/ONO-080.json
