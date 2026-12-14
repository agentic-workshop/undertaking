# ONO-158 Set up the balance trials on the signed branch

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: balance_contract
Satisfies Gates:
Owner Surface: balance-contract
Delegation Class: worker

## Summary

Preserve Pit Books as the trial control. Share the rule switches and define a repeatable opt-in campaign build.

## Why This Exists

JC requested the recommended balance trials after the two-pit playthrough. Keep adjustments on the feature branch for review.

## Dependency Notes

Depends on: ONO-151

## Read Scope

- mine/
- acceptance/undertaking-balance/
- acceptance/undertaking-pit-books/
- acceptance/undertaking-trials/

## Write Scope

- mine/campaign/campaign.h
- mine/campaign/trial.h
- mine/campaign/campaign.mk
- mine/campaign/album.h
- mine/campaign/playtest.py
- mine/campaign/trial/
- acceptance/undertaking-trials/control/
- mine/Makefile

## Acceptance Criteria

- Record the five independent rules, the selected comparisons, the cartridge constraints and the old-save policy. Rebuild the untouched control bytes.

## Validation Notes

Check the signed parent, baseline products, flags and isolated build outputs.

## Execution Evidence

- acceptance/undertaking-trials/control/README.md
- acceptance/undertaking-trials/control/rebuild.json
- acceptance/undertaking-trials/control/rebuild.py
