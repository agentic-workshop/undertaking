# ONO-075 Teach the return to the House at the broken lift

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: opening
Satisfies Gates:
Owner Surface: campaign-opening
Delegation Class: worker

## Summary

Teach the return to the House at the broken lift for the Undertaking campaign.

## Why This Exists

The repair confirmation disappears too quickly to teach B for the House. Make the first choices legible at handheld size.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/house/screen.c
- mine/src/ui.c
- acceptance/undertaking-campaign/opening/

## Acceptance Criteria

- Include the House and repair controls while a card stays open. Give a truthful clue to the expansion audit. Keep the original release path available.

## Validation Notes

Inspect native contract and repair captures and verify the original cartridges retain their own prompts.

## Execution Evidence

- acceptance/undertaking-campaign/opening/ONO-075.json
