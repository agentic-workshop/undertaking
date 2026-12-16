# ONO-319 Show the steward's job, destination, cost, and reason for waiting

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_instruction
Satisfies Gates:
Owner Surface: hours-instruction
Delegation Class: worker

## Summary

Expose single projects and standing orders on distinct tabs. Surface actual hand, coal and spending limits. Give the player a direct way to address missing prerequisites.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-317

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/orders.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/hours/signing.c
- mine/campaign/menu/entries/estate.json
- mine/campaign/hours/codex.mjs
- mine/campaign/hours/player.mjs
- acceptance/undertaking-stewards/instruction/

## Acceptance Criteria

- A reviewer can tell what happens by signing, decide on the funds, reach the crew and fuel pages and withdraw. Separate coal bids and salaries from the House project cap.
- Read rendered pad journeys, resolve blocked orders and verify that Back restores the right subject and no unsigned order is charged.

## Validation Notes

Read rendered pad journeys, resolve blocked orders and verify that Back restores the right subject and no unsigned order is charged.

## Execution Evidence

- acceptance/undertaking-stewards/instruction/README.md
- acceptance/undertaking-stewards/instruction/replay.py
- acceptance/undertaking-stewards/qualification/steward.json
- acceptance/undertaking-stewards/qualification/lcd/laid-rails.png
- acceptance/undertaking-stewards/qualification/lcd/cut-gallery.png
- acceptance/undertaking-stewards/qualification/lcd/fit-drill.png
- acceptance/undertaking-stewards/qualification/lcd/three-posted-drills.png
