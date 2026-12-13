# ONO-109 Shape Saint Orra by deed and district

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: town
Satisfies Gates:
Owner Surface: reach-town
Delegation Class: worker

## Summary

Give the city a generated plan, distinct neighbourhoods, growth, rival territory and economic decisions on individual blocks.

## Why This Exists

JC asked for a growing city, a larger explorable region, railway networks and a tutorial that follows play.

## Dependency Notes

Depends on: ONO-096

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/streets.c
- mine/campaign/streets.h
- mine/campaign/streets_test.c
- mine/campaign/blocks.c
- mine/campaign/borough.c
- mine/campaign/council.c
- acceptance/undertaking-reach/
- mine/campaign/finance.c
- mine/campaign/sleeper.c
- mine/campaign/trade.c
- mine/campaign/socket.c
- mine/campaign/privileges_test.c
- mine/campaign/campaign.h
- mine/campaign/score.c

## Acceptance Criteria

- Every seeded district is usable. Control requires adjacency, generates a measurable benefit and is exposed to rival pressure. Actions have previews, effects and refusals. Check transitions on host and pad.

## Validation Notes

Check the relevant host rules and real controller paths against the reviewed cartridge. Retain evidence under acceptance/undertaking-reach/.

## Execution Evidence

- acceptance/undertaking-reach/ONO-109.json
