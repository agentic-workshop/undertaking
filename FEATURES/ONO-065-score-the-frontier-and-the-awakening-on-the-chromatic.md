# ONO-065 Score the frontier and the awakening on the Chromatic

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: score
Satisfies Gates:
Owner Surface: campaign-score
Delegation Class: worker

## Summary

Score the frontier and the awakening on the Chromatic for the Undertaking campaign.

## Why This Exists

Give the player a sense of arrival and audible feedback at every scale.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/score.c
- mine/campaign/score.h
- mine/campaign/audio_test.py
- acceptance/undertaking-campaign/score/

## Acceptance Criteria

- The title, first ride, House, mine and crisis have original cues on the Game Boy sound channels with a working mute control.

## Validation Notes

Measure finite envelopes and levels from actual emulator audio and check the menu, field and mute transitions.

## Execution Evidence

- acceptance/undertaking-campaign/score/ONO-065.json
