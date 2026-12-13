# ONO-130 Find the cheapest rail connection and shortest itinerary

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: routes
Satisfies Gates:
Owner Surface: survey-routes
Delegation Class: worker

## Summary

Search the two components across all candidate lines. Predict the fewest legs after signing or lifting.

## Why This Exists

Let the geography of neighbouring leases and existing lines guide the next investment.

## Dependency Notes

Depends on: ONO-129

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/rail.c
- mine/campaign/rail.h
- mine/campaign/rail_routes_test.c
- acceptance/undertaking-survey/rails/

## Acceptance Criteria

- Independent graph sweeps cover ties, disjoint estates, detours, long chains and invalid inputs. No mutations or random calls.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-survey/.

## Execution Evidence

- acceptance/undertaking-survey/ONO-130.json
