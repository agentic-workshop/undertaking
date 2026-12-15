# ONO-226 Exercise all three journal generations before a new save

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_migration
Satisfies Gates:
Owner Surface: hours-migration
Delegation Class: worker

## Summary

Test older game, trial and new journals through cold loads in both native and offline players. Check imports, validation, rejection of malformed data, corrupt-newer fallback and volatile bookmark parity. No old browser namespace is overwritten.

## Why This Exists

Ownership and staff history have to survive the change of rules.

## Dependency Notes

Depends on: ONO-172, ONO-173, ONO-201, ONO-212

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/migration/

## Acceptance Criteria

- Test older game, trial and new journals through cold loads in both native and offline players. Check imports, validation, rejection of malformed data, corrupt-newer fallback and volatile bookmark parity. No old browser namespace is overwritten.

## Play and integration

Ownership and staff history have to survive the change of rules.

Related work includes [ONO-172](ONO-172-extend-working-memory-without-stealing-the-lens-or-the-stack.md), [ONO-173](ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md), [ONO-201](ONO-201-give-the-expanded-cartridge-its-own-offline-player.md), [ONO-212](ONO-212-unify-twenty-four-disciplines-under-one-house-patent-book.md).

## Validation Notes

Test older game, trial and new journals through cold loads in both native and offline players. Check imports, validation, rejection of malformed data, corrupt-newer fallback and volatile bookmark parity. No old browser namespace is overwritten.

Retain inputs and outcomes under `acceptance/undertaking-hours/migration/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/migration/README.md
