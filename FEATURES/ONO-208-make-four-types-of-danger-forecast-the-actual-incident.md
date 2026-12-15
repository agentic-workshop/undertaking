# ONO-208 Make four types of danger forecast the actual incident

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_risk
Satisfies Gates:
Owner Surface: hours-risk
Delegation Class: worker

## Summary

Calculate Darkness, Wilds, Politics and Crime exposure from place and opposition. Convert the real check into five likelihood bands with visible causes and before-and-after protection for a steward, a patrol and improvements.

## Why This Exists

JC wants a shared character sheet that explains exposure and the effect of management.

## Dependency Notes

Depends on: ONO-170

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/hours/risk.c
- mine/campaign/hours/watch.c
- acceptance/undertaking-hours/risk/

## Acceptance Criteria

- Calculate Darkness, Wilds, Politics and Crime exposure from place and opposition. Convert the real check into five likelihood bands with visible causes and before-and-after protection for a steward, a patrol and improvements.

## Play and integration

Use one probability function for the visible forecast and incident draw. Distinguish danger from the ability to pay for a repair. Show effect of adding a patrol, replacing a steward or making a permanent improvement. Label when the check occurs.

Related work includes [ONO-180](ONO-180-let-families-and-institutions-remember-the-owner.md), [ONO-185](ONO-185-put-work-crews-on-rigs-and-towers.md), [ONO-209](ONO-209-keep-staff-loyal-and-resist-corruption.md), [ONO-210](ONO-210-invest-in-lasting-defences-for-every-holding.md), [ONO-211](ONO-211-prove-the-register-against-actual-service-and-survival.md).

## Validation Notes

Test all five terms from Unheard of through Constant, each cause, ties, risk floors and caps. Compare predictions with the actual distribution at identical investment and deadline.

Retain inputs and outcomes under `acceptance/undertaking-hours/risk/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/risk/README.md
