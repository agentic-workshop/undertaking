# ONO-172 Extend working memory without stealing the lens or the stack

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_memory
Satisfies Gates:
Owner Surface: hours-memory
Delegation Class: worker

## Summary

Reclaim the page cache, prove the memory map, preserve account mirroring, move banked code out of fixed space and audit sampled stack depth.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Extend working memory without stealing the lens or the stack.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/album.h
- mine/campaign/campaign.h
- mine/campaign/vault.c
- mine/campaign/hours/hours.h
- mine/campaign/hours/hours.c
- mine/campaign/hours/state.h
- acceptance/undertaking-hours/memory/

## Acceptance Criteria

- Reclaim the page cache, prove the memory map, preserve account mirroring, move banked code out of fixed space and audit sampled stack depth.

## Play and integration

The old account occupies 1,013 bytes and the original cache owns 1,600. Move the account boundary and return stack together. The atlas, menu, reader, held pad, field lens and sleeping mines cannot borrow one another's live bytes.

Related work includes [ONO-171](ONO-171-link-a-separate-two-megabyte-house-of-hours-edition.md), [ONO-173](ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md), [ONO-174](ONO-174-unify-context-tabs-and-vertical-reading-on-the-handheld.md), [ONO-175](ONO-175-cut-a-seven-good-alphabet-and-a-shared-menu-frame.md), [ONO-205](ONO-205-audit-hardware-budgets-art-audio-and-visible-machine-limits.md).

## Validation Notes

Check offsets in the linker file and compiled structures. Cross from a distant holding to the atlas, load a journal and come back to the same machine.

Retain inputs and outcomes under `acceptance/undertaking-hours/memory/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/memory/README.md
