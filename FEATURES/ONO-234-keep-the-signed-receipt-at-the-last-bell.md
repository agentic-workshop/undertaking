# ONO-234 Keep the signed receipt at the last bell

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_last_bell
Satisfies Gates:
Owner Surface: hours-last-bell
Delegation Class: worker

## Summary

Show the final transaction, the signed price and the closing position before a time defeat. Leave the last receipt through A or B without another order. Quote the actual duration of a newly filed note.

## Why This Exists

A signed audience at the fatal bell erased the result card and a note signed at three quarters claimed a full four shifts still remained.

## Dependency Notes

Depends on: ONO-174, ONO-180, ONO-181, ONO-182, ONO-183

## Read Scope

- mine/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/hours/navigation.inc
- mine/campaign/directory.c
- mine/campaign/hours/closing.c
- acceptance/undertaking-hours/last_bell/

## Acceptance Criteria

- Match a quarter crossing and a whole shift. Reject repeated A presses, unsigned cancellations, menu escape, save and revival. Check both input exits and the original route to each summit outcome.

## Validation Notes

Match a quarter crossing and a whole shift. Reject repeated A presses, unsigned cancellations, menu escape, save and revival. Check both input exits and the original route to each summit outcome. Keep the receipt under acceptance/undertaking-hours/last_bell/ and label the tested edition.

## Execution Evidence

- acceptance/undertaking-hours/last_bell/README.md
