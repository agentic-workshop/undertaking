# ONO-328 Play complete controller journeys against named player goals

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_goals
Satisfies Gates:
Owner Surface: hours-goals
Delegation Class: worker

## Summary

Exercise multi-step decisions across pages and game domains. Start in a documented play situation, complete a player objective and verify the durable in-world outcome. Capture every press and each signed effect.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-317

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-stewards/journeys/

## Acceptance Criteria

- Use a repeatable scenario driver with readable choices, actors and initial conditions. Reject unknown steps, duplicate choices, wrong subjects, dead links, unnecessary side effects, bad returns and failed postconditions. Include alternative choices and a real restart.
- Replay against the final cartridge with native input and immutable starting saves. Include at least one fresh game, two archived leases, cash, staff, safety, rail, evidence, trading and a cancelled order. Export machine-readable traces and a plain route guide.

## Validation Notes

Replay against the final cartridge with native input and immutable starting saves. Include at least one fresh game, two archived leases, cash, staff, safety, rail, evidence, trading and a cancelled order. Export machine-readable traces and a plain route guide.

## Execution Evidence

- acceptance/undertaking-stewards/journeys/README.md
- acceptance/undertaking-stewards/journeys/itineraries.tsv
- acceptance/undertaking-stewards/journeys/PLAYTEST.md
- acceptance/undertaking-stewards/journeys/run.py
- acceptance/undertaking-stewards/journeys/driver.py
- acceptance/undertaking-stewards/journeys/conformance.py
- acceptance/undertaking-stewards/journeys/ledger.py
- acceptance/undertaking-stewards/qualification/journeys.json
- acceptance/undertaking-stewards/qualification/ledger-tests.txt
- acceptance/undertaking-stewards/qualification/route-tests.txt
- acceptance/undertaking-stewards/qualification/coverage.md
- acceptance/undertaking-stewards/qualification/browser-player.json
- acceptance/undertaking-stewards/qualification/book.json
- acceptance/undertaking-stewards/release/Player-Journeys.html
- acceptance/undertaking-stewards/release/Undertaking-Build-002-07faf1b9-developer-tests.zip
- acceptance/undertaking-stewards/qualification/kit-qa.json
