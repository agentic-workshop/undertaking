# ONO-320 Compare work orders across mines, seeds and funding conditions

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_trials
Satisfies Gates:
Owner Surface: hours-trials
Delegation Class: worker

## Summary

Test standing versus one-project behavior with matched seeds, spending and crews. Exercise remote management, sales, fault response and dry mining recovery.

## Why This Exists

The owner needs to understand standing instructions, risks and the route from a decision to the work it authorises.

## Dependency Notes

Depends on: ONO-318, ONO-319

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-edition/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-stewards/trials/

## Acceptance Criteria

- Identify both failures and profit, distinguish paid labour from ore sales, and compare control, one-project and ongoing plans. Verify physical installations and legal stops.
- Run the production model across deeds and replay selected routes on the exact candidate with the controller. Confirm save, return, revocation and cash.

## Validation Notes

Run the production model across deeds and replay selected routes on the exact candidate with the controller. Confirm save, return, revocation and cash.

## Execution Evidence

- acceptance/undertaking-stewards/trials/README.md
- acceptance/undertaking-stewards/trials/MODEL-RESULTS.md
- acceptance/undertaking-stewards/trials/NATIVE-RESULTS.md
- acceptance/undertaking-stewards/trials/NATIVE-EVIDENCE.json
- acceptance/undertaking-stewards/trials/check.py
- acceptance/undertaking-stewards/trials/metrics.py
- acceptance/undertaking-stewards/release/summary.json
