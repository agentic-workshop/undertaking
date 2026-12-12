# ONO-098 Price repeat lending from the last signed accounts

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: lending
Satisfies Gates:
Owner Surface: campaign-lending
Delegation Class: worker

## Summary

Price repeat lending from the last signed accounts for the Undertaking campaign.

## Why This Exists

A House could borrow once, abandon every pit, and fund any outcome on every seed by renewing four guaranteed loans. Keep bankers powerful while giving them a reason to monitor their holdings.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/trade.c
- mine/campaign/finance.c
- mine/campaign/council.c
- mine/campaign/balance_test.c
- mine/campaign/lending_test.inc
- mine/campaign/lending_test.py
- acceptance/undertaking-campaign/lending/

## Acceptance Criteria

- Preserve each initial advance. Quote repeat terms using signed reports of work. Keep patronage available at a known cost and lock each promise at signature. Preserve the original journal shape.

## Validation Notes

Compare active and inactive bankers on every seed and all three paths. Check an in-transit failure, ward production, renewal after a save, re-entry with the original v4 format and recovery through ordinary work.

## Execution Evidence

- acceptance/undertaking-campaign/lending/ONO-098.json
