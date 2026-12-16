# ONO-323 Draw a searchable controller map with reproducible paths

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_atlas
Satisfies Gates:
Owner Surface: hours-atlas
Delegation Class: worker

## Summary

Give the designer an offline interactive map. Make each action and underlying state traceable without deciphering an enormous diagram.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-322

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-stewards/navigation/atlas/

## Acceptance Criteria

- Display all modeled views, contexts and edge types. Let the reader follow paths, inspect tests and see quantified limitations. Show the risk and patrol case.
- Test offline search, filtering, traces, return navigation, keyboard input and legibility on large and small screens.

## Validation Notes

Test offline search, filtering, traces, return navigation, keyboard input and legibility on large and small screens.

## Execution Evidence

- acceptance/undertaking-stewards/navigation/atlas/README.md
- acceptance/undertaking-stewards/navigation/atlas/build_atlas.py
- acceptance/undertaking-stewards/navigation/atlas/verify_atlas.py
- acceptance/undertaking-stewards/release/Menu-Atlas.html
- acceptance/undertaking-stewards/qualification/atlas-goals.png
- acceptance/undertaking-stewards/qualification/atlas.json
- acceptance/undertaking-stewards/qualification/browser-verification.json
