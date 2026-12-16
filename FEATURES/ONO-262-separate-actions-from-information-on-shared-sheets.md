# ONO-262 Separate actions from information on shared sheets

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_orders
Satisfies Gates:
Owner Surface: hours-nav-orders
Delegation Class: worker

## Summary

Group actions, inspection and explanations with stable controller prompts.

## Why This Exists

Players mistook a priced reference row for an order.

## Dependency Notes

Depends on: ONO-260, ONO-261

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/scroll.c
- mine/campaign/menu/orders.c
- mine/campaign/menu/orders.h
- mine/campaign/type.h

## Acceptance Criteria

- Make the selected row predict A. Separate read-only facts and commands, preserve decision-critical price and time and eliminate speculative continuations.
- Keep all real orders available and show scrolling when additional material is accessible.

## Validation Notes

Classify actions and links on campaign screens and walk the longest sheets.

## Execution Evidence

- acceptance/undertaking-navigation/audit/routes/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/audit/responsiveness/README.md
