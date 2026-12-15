# ONO-201 Give the expanded cartridge its own offline player

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_player
Satisfies Gates:
Owner Surface: hours-player
Delegation Class: worker

## Summary

Use the exact cartridge, isolated v7 browser storage with compatible import and backup, current controls, desktop and narrow touch layouts and no live service.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Give the expanded cartridge its own offline player.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/house/pack.mjs
- mine/campaign/hours/player.mjs
- acceptance/undertaking-hours/player/

## Acceptance Criteria

- Use the exact cartridge, isolated v7 browser storage with compatible import and backup, current controls, desktop and narrow touch layouts and no live service.

## Play and integration

An offline player embeds exactly the new ROM. Its journal and backup have their own names. Import older formats as copies. Preserve the current file when a replacement is refused. Support narrow touch and desktop controls.

Related work includes [ONO-173](ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md), [ONO-204](ONO-204-play-a-dynasty-through-crises-and-all-four-outcomes.md), [ONO-226](ONO-226-exercise-all-three-journal-generations-before-a-new-save.md), [ONO-230](ONO-230-make-the-edition-inspectable-without-a-development-environment.md).

## Validation Notes

Open under file navigation without a live server. Drive keys and touch. Export, close, reopen and verify the saved House and old storage keys. Compare visible scenes with the exact native ROM.

Retain inputs and outcomes under `acceptance/undertaking-hours/player/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/player/README.md
