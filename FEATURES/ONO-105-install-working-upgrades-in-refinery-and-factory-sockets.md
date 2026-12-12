# ONO-105 Install working upgrades in refinery and factory sockets

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: fittings
Satisfies Gates:
Owner Surface: campaign-fittings
Delegation Class: worker

## Summary

Install working upgrades in refinery and factory sockets for the Undertaking campaign.

## Why This Exists

A workshop should develop into a different investment under its owner.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/socket.c
- mine/campaign/socket.h
- mine/campaign/socket_test.c
- mine/campaign/trade.c
- acceptance/undertaking-campaign/fittings/

## Acceptance Criteria

- Give each of the four shops two permanent fittings. Consume stock and money on explicit confirmation. Apply their effects to valid batches and persist the installations in the signed journal.

## Validation Notes

Verify price, inventory, study and ownership safeguards, capped output, standing orders and reload.

## Execution Evidence

- acceptance/undertaking-campaign/fittings/ONO-105.json
