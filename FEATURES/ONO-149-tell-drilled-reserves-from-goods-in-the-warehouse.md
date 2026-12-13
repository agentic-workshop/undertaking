# ONO-149 Tell drilled reserves from goods in the warehouse

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: pit_display
Satisfies Gates:
Owner Surface: pit-display
Delegation Class: worker

## Summary

Separate ore left at equipped faces, named goods held by the House and cash held at the pit.

## Why This Exists

An owner saw Ichor fall each shift and could not tell whether the warehouse was losing goods.

## Dependency Notes

Depends on: ONO-135

## Read Scope

- mine/
- acceptance/undertaking-survey/

## Write Scope

- mine/campaign/land.c
- mine/campaign/desk.c
- mine/campaign/directory.c
- mine/campaign/type.h
- mine/campaign/primer.c
- mine/campaign/layout_test.c
- acceptance/undertaking-pit-books/display/

## Acceptance Criteria

- Read the figures together on the 160 by 144 mine and shift pages. Preserve report age, incoming samples, the menu, balances, and the journal. Explain the difference in the guide.

## Validation Notes

Check native page widths and state purity across the full numeric range, then inspect the cartridge at ordinary size.

## Execution Evidence

- acceptance/undertaking-pit-books/display/README.md
- acceptance/undertaking-pit-books/display/layout.txt
