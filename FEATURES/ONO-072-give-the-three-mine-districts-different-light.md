# ONO-072 Give the three mine districts different light

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: weather
Satisfies Gates:
Owner Surface: campaign-weather
Delegation Class: worker

## Summary

Give the three mine districts different light for the Undertaking campaign.

## Why This Exists

Make each lease recognizable from the skyline alone.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/mine/weather.mjs
- mine/campaign/weather_test.py
- acceptance/undertaking-campaign/weather/

## Acceptance Criteria

- Add diurnal sky variations keyed to the seam and the seed. Keep the first setting available and share the sky across both lenses.

## Validation Notes

Check the native palettes across phases, three distinct mines, and two views. Preserve hardware budgets.

## Execution Evidence

- acceptance/undertaking-campaign/weather/ONO-072.json
