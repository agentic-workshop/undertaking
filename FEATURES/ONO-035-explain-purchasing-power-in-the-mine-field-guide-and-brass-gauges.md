# ONO-035 Explain purchasing power in the mine field guide and brass gauges

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-interface
Lane: field-guide
Satisfies Gates: MINE-FLOATING-UI
Owner Surface: field-interface
Delegation Class: worker

## Summary

Show why an order is unaffordable, present eight framed icon gauges and add a pad-controlled Start information codex.

## Why This Exists

A player sees enough cash in the till yet receives a low cash refusal. The gauges need readable spacing, a downward depth marker and a discoverable legend.

## Dependency Notes

Depends on: ONO-032

## Read Scope

- none

## Write Scope

- mine/src/
- mine/assets/
- mine/tools/
- mine/tests/
- mine/build/
- mine/README.md
- references/mine-field-guide-state-machine.md
- acceptance/mine-field-guide/
- ARCHITECTURE.md
- PRD.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Explain ordinary reserve, debt, recovery and essential purchase rules in context. Keep prices and eligibility stable. Show eight readable framed icons, unpadded values, downward depth, steam supply and demand and truck cargo. Offer an illustrated paginated Start guide, preserve held freight, navigation and the exact ROM preview.

## Validation Notes

Run interlocking host scenarios, 90 percent line and branch gates, native ROM/playtest, real pad captures and the matched browser replay.

## Execution Evidence

- acceptance/mine-field-guide/ONO-035.json
