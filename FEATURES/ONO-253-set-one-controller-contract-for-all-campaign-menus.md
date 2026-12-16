# ONO-253 Set one controller contract for all campaign menus

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_contract
Satisfies Gates:
Owner Surface: hours-nav-contract
Delegation Class: worker

## Summary

Map the live surfaces, actions, reading, context changes, confirmations and return destinations.

## Why This Exists

A row must tell the player what pressing A will do.

## Dependency Notes

Depends on: ONO-252

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-navigation/design/

## Acceptance Criteria

- Give each journey a canonical route. Define screen exceptions, exact Back, held exit, Core, map selection and reading.
- Preserve the simulation, purchases, location, campaign save compatibility and cartridge limits.

## Validation Notes

Cross-check the route table against the four reports and the input handlers.

## Execution Evidence

- acceptance/undertaking-navigation/design/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
