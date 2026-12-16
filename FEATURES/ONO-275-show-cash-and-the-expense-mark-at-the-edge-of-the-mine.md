# ONO-275 Show cash and the expense mark at the edge of the mine

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_meter
Satisfies Gates:
Owner Surface: hours-nav-meter
Delegation Class: worker

## Summary

Show the till amount and a vertical gauge in the running mine.

## Why This Exists

The player should see payroll risk while placing equipment.

## Dependency Notes

Depends on: ONO-254, ONO-274

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/src/hud.c
- mine/src/hud.h
- mine/campaign/menu/meter*
- mine/src/hal.c
- acceptance/undertaking-navigation/meter/

## Acceptance Criteria

- Use the partially visible edge in the detail lens. Fill bottom up and show a separate expense line. Colour the amount red below expenses, orange from zero through five dollars above, yellow higher.
- Preserve the reticle, plant, lens, time and HUD controls. Test scrolling and values that exceed the bar range.

## Validation Notes

Compare real native frames at boundary values and after a pan in both lenses. Check timing.

## Execution Evidence

- acceptance/undertaking-navigation/meter/README.md
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/qualification/Pit-Feedback.png
