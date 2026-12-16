# ONO-294 Play and audit menu routes after automatic sizing

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_proof
Satisfies Gates:
Owner Surface: hours-build-proof
Delegation Class: worker

## Summary

Rerun the three campaign route sets and native controller, art, performance and journal tests on this exact ROM.

## Why This Exists

A new height can steal focus or leave a selected row off screen.

## Dependency Notes

Depends on: ONO-291, ONO-292, ONO-293

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/audit/
- acceptance/undertaking-edition/verify.py
- acceptance/undertaking-edition/field/
- acceptance/undertaking-edition/cash/
- acceptance/undertaking-edition/warnings/
- acceptance/undertaking-edition/after/
- acceptance/undertaking-edition/qa/
- acceptance/undertaking-navigation/verify.py
- acceptance/undertaking-navigation/audit/
- acceptance/undertaking-navigation/cash/
- acceptance/undertaking-navigation/after/
- acceptance/undertaking-navigation/field/
- acceptance/undertaking-navigation/warnings/
- mine/campaign/menu/

## Acceptance Criteria

- Keep coverage of the three distinct campaign fixtures without forcing the old style. Exercise tab changes, detail returns, long lists, live diagrams and signed offers.
- Check all reached menu states and controlled special pages, input, timing, no hidden actions and 1x and 3x combat.

## Validation Notes

Check all reached menu states and controlled special pages, input, timing, no hidden actions and 1x and 3x combat.

## Execution Evidence

- acceptance/undertaking-edition/release/summary.json
- acceptance/undertaking-edition/release/verification.json
