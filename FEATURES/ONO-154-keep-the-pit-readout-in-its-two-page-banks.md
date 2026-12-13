# ONO-154 Keep the pit readout in its two page banks

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: pit_footprint
Satisfies Gates:
Owner Surface: pit-footprint
Delegation Class: worker

## Summary

Limit reserve and warehouse formatting to the two pages that need it.

## Why This Exists

The local compiler emitted 126 bytes per unused copy of the readout in unrelated ROM banks.

## Dependency Notes

Depends on: ONO-149

## Read Scope

- mine/

## Write Scope

- mine/campaign/type.h
- mine/campaign/pit_stock.h
- mine/campaign/land.c
- mine/campaign/desk.c
- mine/campaign/campaign.mk
- acceptance/undertaking-pit-books/footprint/
- acceptance/undertaking-pit-books/shifts/replay.py

## Acceptance Criteria

- Eliminate surplus copies of the new readout from unrelated banks. Preserve controls, pixels, fixed bank, WRAM and journal layout.

## Validation Notes

Compare before and after symbol counts and ROM banks, then replay the same journals.

## Execution Evidence

- acceptance/undertaking-pit-books/footprint/README.md
- acceptance/undertaking-pit-books/footprint/link.json
