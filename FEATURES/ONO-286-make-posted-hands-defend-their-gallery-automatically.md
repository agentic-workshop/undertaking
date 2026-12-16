# ONO-286 Make posted hands defend their gallery automatically

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_response
Satisfies Gates:
Owner Surface: hours-nav-response
Delegation Class: worker

## Summary

Give a staffed drill a weak local defence against a creature without requiring a separate tower on that level.

## Why This Exists

A crew can win time in an emergency by quitting work for a moment.

## Dependency Notes

Depends on: ONO-274, ONO-277

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/sim_combat.c
- mine/src/sim.c
- mine/campaign/hours/watchmen*
- mine/campaign/hours/response*
- acceptance/undertaking-navigation/response/

## Acceptance Criteria

- A threatened eligible hand stops work, acts locally, reduces the intruder's health and resumes. Respect wages, assignment and service. Default resistance stays weaker than a working tower.
- Resolve a kill once, preserve targets and existing outcomes, avoid free labour or damage after leaving the post. Never depend on lens, reader or art.

## Validation Notes

Exercise lone, absent, unpaid and trained hands, mixed defences, interruption and recovery.

## Execution Evidence

- acceptance/undertaking-navigation/response/simulation/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/response/integration/comparison.md
- acceptance/undertaking-navigation/response/simulation/response.c
