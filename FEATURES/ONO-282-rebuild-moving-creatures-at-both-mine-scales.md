# ONO-282 Rebuild moving creatures at both mine scales

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_nav_silhouettes
Satisfies Gates:
Owner Surface: hours-nav-silhouettes
Delegation Class: worker

## Summary

Make the new sacred shapes legible in actual play without shrinking full forms under pressure.

## Why This Exists

The old stone, fungus and pool look comic even if the card is improved.

## Dependency Notes

Depends on: ONO-280

## Read Scope

- mine/campaign/
- mine/src/
- PRD.md
- ARCHITECTURE.md
- acceptance/undertaking-shift-clock/

## Write Scope

- mine/campaign/mine/actors.mjs
- mine/campaign/hours/actors.mjs
- mine/campaign/mine/export.mjs
- mine/campaign/hours/giants.c
- mine/campaign/mine/critters*
- acceptance/undertaking-navigation/otherworld/actors/
- mine/campaign/actors.c
- mine/campaign/hours/machines-assets.mk

## Acceptance Criteria

- Show readable species-specific movement, approach, anticipation and impact. Differentiate threat height, weight, reach and small forms.
- Keep enemies on the reticle, preserve every operating size, keep the crowded scene within tile and object limits.

## Validation Notes

Test native motion, same-row pressure and movement with both lenses.

## Execution Evidence

- acceptance/undertaking-navigation/otherworld/actors/actors.json
- acceptance/undertaking-navigation/qualification/README.md
- acceptance/undertaking-navigation/release/summary.json
- acceptance/undertaking-navigation/otherworld/actors/README.md
