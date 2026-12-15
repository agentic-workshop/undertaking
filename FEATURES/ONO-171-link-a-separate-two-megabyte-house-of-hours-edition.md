# ONO-171 Link a separate two-megabyte House of Hours edition

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_link
Satisfies Gates:
Owner Surface: hours-link
Delegation Class: worker

## Summary

Isolate the expansion cartridge, symbols, compilation, volatile header, generated data and development checks. Preserve the two previous builds and confirm bank boundaries.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Link a separate two-megabyte House of Hours edition.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/Makefile
- mine/campaign/campaign.mk
- mine/campaign/cartridge.mjs
- mine/campaign/hours/build.mk
- acceptance/undertaking-hours/link/

## Acceptance Criteria

- Isolate the expansion cartridge, symbols, compilation, volatile header, generated data and development checks. Preserve the two previous builds and confirm bank boundaries.

## Play and integration

Keep all generated art, objects and checks in the edition directory. Cold and incremental links must produce identical occupied bytes. A bank overrun must stop promotion even if the cartridge maker returns success.

Related work includes [ONO-172](ONO-172-extend-working-memory-without-stealing-the-lens-or-the-stack.md), [ONO-173](ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md), [ONO-191](ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md), [ONO-201](ONO-201-give-the-expanded-cartridge-its-own-offline-player.md), [ONO-205](ONO-205-audit-hardware-budgets-art-audio-and-visible-machine-limits.md).

## Validation Notes

Inspect every code bank and fixed symbol, compare the volatile image after accounting for header differences, then repeat the original and trial targets.

Retain inputs and outcomes under `acceptance/undertaking-hours/link/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/link/README.md
- acceptance/undertaking-hours/link/candidate04.json
- acceptance/undertaking-hours/link/verify.py
