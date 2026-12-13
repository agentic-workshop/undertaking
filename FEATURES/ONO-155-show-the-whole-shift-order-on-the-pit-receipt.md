# ONO-155 Show the whole shift order on the pit receipt

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: pit_receipts
Satisfies Gates:
Owner Surface: pit-receipts
Delegation Class: worker

## Summary

Let owners see how much ore the crew sold and how the House stock changed over one shift or a whole three-shift order.

## Why This Exists

A dated statement reports only its last shift. The owner should not have to subtract the mine and warehouse balances.

## Dependency Notes

Depends on: ONO-150, ONO-154

## Read Scope

- mine/
- acceptance/undertaking-pit-books/

## Write Scope

- mine/campaign/navigation.c
- mine/campaign/land.c
- mine/campaign/desk.c
- mine/campaign/pit_stock.h
- mine/campaign/primer.c
- mine/campaign/layout_test.c
- acceptance/undertaking-pit-books/orders/
- acceptance/undertaking-pit-books/shifts/replay.py
- acceptance/undertaking-pit-books/footprint/check.py

## Acceptance Criteria

- After a local order, show actual local ore sold and signed net change of that good over the whole order. Preserve the till, mail age, cash, navigation, save bytes and 1600-byte Album. Leave the rules alone.

## Validation Notes

Exercise all products, dry and interrupted orders, full and falling stock, paid work, page changes, and a remote book. Check 160 by 144 layout and compare the same inputs with R8.

## Execution Evidence

- acceptance/undertaking-pit-books/orders/README.md
- acceptance/undertaking-pit-books/orders/receipt.json
- acceptance/undertaking-pit-books/orders/layout.txt
- acceptance/undertaking-pit-books/orders/tonic/README.md
- acceptance/undertaking-pit-books/orders/tonic/evidence.json
