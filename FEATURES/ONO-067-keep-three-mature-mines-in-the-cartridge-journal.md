# ONO-067 Keep three mature mines in the cartridge journal

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: journal
Satisfies Gates:
Owner Surface: campaign-journal
Delegation Class: worker

## Summary

Keep three mature mines in the cartridge journal for the Undertaking campaign.

## Why This Exists

Complete a campaign across boots with working and interrupted battery writes.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/journal.c
- mine/campaign/journal_test.c
- acceptance/undertaking-campaign/journal/

## Acceptance Criteria

- Bound journal storage for all three developed mine layouts and preserve valid records if a write fails.

## Validation Notes

Stress the actual save codec and cold boot the integrated ROM on intact and damaged save files.

## Execution Evidence

- acceptance/undertaking-campaign/journal/ONO-067.json
