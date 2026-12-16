# ONO-330 Separate safer mining from patrols and permanent works

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_safety
Satisfies Gates:
Owner Surface: hours-safety
Delegation Class: worker

## Summary

Use a distinct mining priority for selecting safer underground work. Point to patrols and permanent works from the holding menu and explain where protection is bought.

## Why This Exists

A new player followed a steward priority to buy a pay chest vault and reached a gallery order.

## Dependency Notes

Depends on: ONO-319, ONO-324, ONO-328

## Read Scope

- mine/campaign/
- acceptance/undertaking-stewards/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/orders.c
- mine/campaign/hours/codex.mjs
- mine/campaign/land.c
- mine/campaign/menu/entries/estate.json
- mine/campaign/menu/frame.c
- acceptance/undertaking-stewards/journeys/protection.py
- acceptance/undertaking-stewards/instruction/replay.py
- acceptance/undertaking-stewards/navigation/patrol/replay.py

## Acceptance Criteria

- Play from a mine to the safer work quote on both plan tabs, cancel and reach the vault and patrol. Verify the on-screen terms, unchanged balances on Back and actual purchases.

## Validation Notes

Play from a mine to the safer work quote on both plan tabs, cancel and reach the vault and patrol. Verify the on-screen terms, unchanged balances on Back and actual purchases.

## Execution Evidence

- mine/campaign/hours/orders.c
- mine/campaign/hours/codex.mjs
- mine/campaign/menu/frame.c
- mine/campaign/menu/entries/estate.json
- mine/campaign/hours/player.mjs
- acceptance/undertaking-stewards/navigation/patrol/replay.py
- acceptance/undertaking-stewards/journeys/protection.py
- acceptance/undertaking-stewards/qualification/patrol.json
- acceptance/undertaking-stewards/qualification/browser-receipts.json
- acceptance/undertaking-stewards/qualification/lcd/safer-mining-0-quote.png
- acceptance/undertaking-stewards/qualification/lcd/safer-mining-1-quote.png
- acceptance/undertaking-stewards/qualification/lcd/service-points-to-patrols-and-works.png
- acceptance/undertaking-stewards/qualification/lcd/service-offers-patrols-and-permanent-works.png
- acceptance/undertaking-stewards/qualification/lcd/patrol-hired-with-vault.png
- acceptance/undertaking-stewards/playtests/README.md
