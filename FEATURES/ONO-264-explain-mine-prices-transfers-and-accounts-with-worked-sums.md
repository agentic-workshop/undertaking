# ONO-264 Explain mine prices transfers and accounts with worked sums

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_field_words
Satisfies Gates:
Owner Surface: hours-nav-field_words
Delegation Class: worker

## Summary

Explain costs, positions, transfers, arrears, credit and the mine reserve in player language.

## Why This Exists

The phrases live quote and Draw keeps masked the actual rules.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/menu/entries/estate*
- mine/campaign/hours/glossary_estate.c
- acceptance/undertaking-navigation/writing/estate*

## Acceptance Criteria

- Show how row and shaft distance change a tunnel price, with source-verified examples. Name the payer, recipient and amount for both transfer rules.
- Explain related glossary topics in full sentences and give a practical next action when blocked.

## Validation Notes

Recompute examples from game code and verify them against the two reported screens.

## Execution Evidence

- acceptance/undertaking-navigation/writing/estate.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/cash/status.json
