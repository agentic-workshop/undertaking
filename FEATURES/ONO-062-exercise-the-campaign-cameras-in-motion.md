# ONO-062 Exercise the campaign cameras in motion

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: camera
Satisfies Gates:
Owner Surface: campaign-camera
Delegation Class: worker

## Summary

Exercise the campaign cameras in motion for the Undertaking campaign.

## Why This Exists

Catch blank frames and sprite regressions in the new detailed and overview drawings.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/camera_test.py
- acceptance/undertaking-campaign/camera/

## Acceptance Criteria

- A deterministic pad replay checks the field, two scales, camera motion and handheld limits on the campaign link.

## Validation Notes

Collect native screenshots, settled positions, timing and hardware budgets. Keep the separate Player 01 gate open.

## Execution Evidence

- acceptance/undertaking-campaign/camera/ONO-062.json
