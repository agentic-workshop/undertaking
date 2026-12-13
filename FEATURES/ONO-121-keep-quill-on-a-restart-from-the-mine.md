# ONO-121 Keep Quill on a restart from the mine

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: welcome
Satisfies Gates:
Owner Surface: counter-welcome
Delegation Class: worker

## Summary

Pass the current tutorial choice to another deed started from pause without carrying its list of seen subjects.

## Why This Exists

Handheld playtests of the new streets, railway businesses and tutorial found excess taps or unclear recovery paths. Keep these actions easy to understand and safe to repeat.

## Dependency Notes

Depends on: ONO-117

## Read Scope

- mine/
- acceptance/

## Write Scope

- mine/campaign/vault.c
- mine/campaign/tutorial.c
- acceptance/undertaking-exchange/restart/

## Acceptance Criteria

- On the same and a rerolled deed the guided opening teaches anew. Unguided and deliberately stopped lessons stay off. Preserve title selection and resume.

## Validation Notes

Exercise model invariants or real button paths. Attach build-specific results under acceptance/undertaking-exchange/.

## Execution Evidence

- acceptance/undertaking-exchange/ONO-121.json
