# ONO-128 Play the same shipment for profit and political support

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: freight_qa
Satisfies Gates:
Owner Surface: bell-freight-qa
Delegation Class: worker

## Summary

Drive the shipping book from a real signed House with ordinary buttons.

## Why This Exists

Tie rail investment to ward politics and give a player a reason to compare different routes to the same market.

## Dependency Notes

Depends on: ONO-123

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/tenders_test.py
- acceptance/undertaking-bell/trial/

## Acceptance Criteria

- Exercise booking, a refusal or cancelled order, actual payment, support and recall across a reload. Keep the tested inputs and real screen samples.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-bell/.

## Execution Evidence

- acceptance/undertaking-bell/ONO-128.json
