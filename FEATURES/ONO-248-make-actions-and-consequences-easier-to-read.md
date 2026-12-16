# ONO-248 Make actions and consequences easier to read

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_interaction
Satisfies Gates:
Owner Surface: hours-interaction
Delegation Class: worker

## Summary

Standardise controls, labels and recoveries on the paths players use most.

## Why This Exists

The guide should not have to translate the controls or explain when a single press is final.

## Dependency Notes

Depends on: ONO-244

## Read Scope

- mine/campaign/
- mine/house/
- mine/src/
- acceptance/undertaking-first-shift/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- mine/campaign/
- mine/src/ui.c
- acceptance/undertaking-shift-clock/controls/

## Acceptance Criteria

- Use accurate, consistent button prompts for reading, reviewing and committing. Distinguish immediate decisions. Show a decision cost and its effect before it becomes irreversible.
- Check the one-save warnings, the price of a vote and the summit trial. Preserve return context and keep checks visible on the small screen.

## Validation Notes

Clock Edition `546c5bca` · 16 December 2026. Confirmed the default Cancel on save replacement, an explicit review before canvassing and both inquiry choices, deadline rescue previews, permanent works, patrol and steward forecasts, field costs, and direct summit answers. The 37 footer states fit. A held A did not sign the reviewed offer. Tested 648 survey papers and six decision routes.

## Execution Evidence

- acceptance/undertaking-shift-clock/controls/README.md
- acceptance/undertaking-shift-clock/controls/decisions/README.md
- acceptance/undertaking-shift-clock/controls/field/README.md
- acceptance/undertaking-shift-clock/controls/footer/README.md
- acceptance/undertaking-shift-clock/controls/favour/README.md
- acceptance/undertaking-shift-clock/controls/refusals/README.md
- acceptance/undertaking-shift-clock/controls/surveys/host.txt
- acceptance/undertaking-shift-clock/playtest/journals/observed.json
