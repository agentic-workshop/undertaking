# ONO-173 Store the expanded House in two crash-safe journals

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_journal
Satisfies Gates:
Owner Surface: hours-journal
Delegation Class: worker

## Summary

Round-trip maximum mines, staff, quests and mandates. Import versions 4 to 6 without retroactive rewards, keep fallback and volatile parity. Prove every byte fits.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Store the expanded House in two crash-safe journals.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/journal.c
- mine/campaign/hours/save.inc
- acceptance/undertaking-hours/journal/

## Acceptance Criteria

- Round-trip maximum mines, staff, quests and mandates. Import versions 4 to 6 without retroactive rewards, keep fallback and volatile parity. Prove every byte fits.

## Play and integration

The old journal has two 4 KiB slots, with the final 16 bytes of each reserved. Keep issue dates, cargo and all machine coordinates. Resolve extra officer slots before decoding the older suffix. End all old East authority on import.

Related work includes [ONO-172](ONO-172-extend-working-memory-without-stealing-the-lens-or-the-stack.md), [ONO-184](ONO-184-commission-living-mine-plans-in-place-of-the-east-order.md), [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-212](ONO-212-unify-twenty-four-disciplines-under-one-house-patent-book.md), [ONO-226](ONO-226-exercise-all-three-journal-generations-before-a-new-save.md).

## Validation Notes

Fill the most crowded legal mine on all three leases. Damage the newest slot and then both slots. Cold restore at the limit and compare the pilot bookmark separately.

Retain inputs and outcomes under `acceptance/undertaking-hours/journal/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/journal/README.md
