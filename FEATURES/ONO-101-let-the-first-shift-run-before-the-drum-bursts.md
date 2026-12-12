# ONO-101 Let the first shift run before the drum bursts

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: mishap
Satisfies Gates:
Owner Surface: campaign-mishap
Delegation Class: worker

## Summary

Let the first shift run before the drum bursts for the Undertaking campaign.

## Why This Exists

The first closure should teach credit even when a player waits at the mine or takes repeated short rides.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/house/
- mine/src/sim.c
- mine/campaign/opening_test.inc
- mine/campaign/mishap_test.py
- acceptance/undertaking-campaign/mishap/

## Acceptance Criteria

- Let a few beats pass in both town and pit. Trigger once on one working clock. Scale the liability and require a loan. Preserve all four contracts, the rider delay and the fitting after unlimited waiting.

## Validation Notes

Host seed sweep and real controller replays of local, remote, repeat travel and delayed fitting.

## Execution Evidence

- acceptance/undertaking-campaign/mishap/ONO-101.json
