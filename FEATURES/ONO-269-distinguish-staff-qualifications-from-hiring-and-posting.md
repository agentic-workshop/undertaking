# ONO-269 Distinguish staff qualifications from hiring and posting

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_appointments
Satisfies Gates:
Owner Surface: hours-nav-appointments
Delegation Class: worker

## Summary

Identify actual skills and traits, make patrol orders explicit and avoid signing an unchanged appointment.

## Why This Exists

Players paid time to reinstall an incumbent and opened generic help instead of a specific skill.

## Dependency Notes

Depends on: ONO-253

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/hours/roster.c
- mine/campaign/hours/careers.c
- mine/campaign/hours/profiles.c
- mine/campaign/hours/leaders.c
- mine/campaign/hours/security.c
- mine/campaign/hours/sheets.c
- acceptance/undertaking-navigation/writing/people*

## Acceptance Criteria

- Open the relevant explanation for a selected skill or trait. Make a current appointment visibly distinct from a new order.
- Show one unambiguous patrol purchase with separate factual help and preserve post-hire navigation.

## Validation Notes

Reopen the appointment and protection pages and verify selections, costs and elapsed time.

## Execution Evidence

- acceptance/undertaking-navigation/after/house/report.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/after/final/house-working-posts.png
- acceptance/undertaking-navigation/after/final/house-authority.png
