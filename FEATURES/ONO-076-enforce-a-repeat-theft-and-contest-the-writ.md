# ONO-076 Enforce a repeat theft and contest the writ

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: risk
Satisfies Gates:
Owner Surface: campaign-risk
Delegation Class: worker

## Summary

Enforce a repeat theft and contest the writ for the Undertaking campaign.

## Why This Exists

Frequent theft should endanger the House and give the player a reason to cultivate influence.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/risk_test.py
- mine/campaign/council.c
- mine/campaign/finance.c
- acceptance/undertaking-campaign/risk/

## Acceptance Criteria

- Play two branches from the same high heat record. Test the warning, amount owed, dismissal with influence, withholding and reload.

## Validation Notes

Use the cartridge controls. Verify money and timing, capture both outcomes and rule out changes in either branch before the choice.

## Execution Evidence

- acceptance/undertaking-campaign/risk/ONO-076.json
