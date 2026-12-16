# ONO-242 Keep every hiring portrait whole

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_likenesses
Satisfies Gates:
Owner Surface: hours-likenesses
Delegation Class: worker

## Summary

Use intact illustrated faces and fitted clothing for all 41 later candidates. Keep an identity recognisable across the register, postings and service.

## Why This Exists

Splitting facial anatomy across random layers led to protrusions and false or missing features at native scale.

## Dependency Notes

Depends on: ONO-179

## Read Scope

- mine/campaign/
- mine/house/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md
- FEATURES/

## Write Scope

- mine/campaign/hours/portraits.mjs
- mine/campaign/hours/portrait-sitters.mjs
- mine/campaign/hours/portraits-assets.mk
- mine/campaign/hours/portraits-render.inc
- mine/campaign/hours/sitters/
- acceptance/undertaking-first-shift/portraits/
- PRD.md
- ARCHITECTURE.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Give every candidate a stable distinct likeness. Retain the first seven cards and the House seal, all 48 IDs, their occupations and the current save layout.
- Review every face at native and enlarged sizes, reject damaged silhouettes and ensure the colours of dress, hair and complexion respect the drawing.
- Prove both art banks fit, every native card matches the source and the five rows leave the body of the page clear.

## Validation Notes

Compare all 49 cards with the native harness. Check previous and revised cards in a clean room with fresh visual reviewers and retain representative evidence.

## Execution Evidence

- acceptance/undertaking-first-shift/portraits/README.md
- acceptance/undertaking-first-shift/portraits/visual-review.md
- acceptance/undertaking-first-shift/portraits/integrated-report.json
- acceptance/undertaking-first-shift/portraits/native-report.json
