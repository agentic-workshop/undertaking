# ONO-333 Stage the verified Build 002 campaign for Undertaking Sites

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: steward_hosting
Satisfies Gates:
Owner Surface: hours-hosting
Delegation Class: prime

## Summary

Stage the final player and resources with their checked digests. Retain saved Houses and the prior release links. Keep the standalone mine route distinct.

## Why This Exists

The online campaign and player guides must describe the same game as the release cartridge.

## Dependency Notes

Depends on: ONO-332

## Read Scope

- mine/campaign/
- acceptance/undertaking-stewards/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- site/
- acceptance/undertaking-stewards/publication/

## Acceptance Criteria

- Compare staged bytes and served routes to Build 002. Check the player locally, preserve existing access settings and record the delivery procedure.

## Validation Notes

Compare staged bytes and served routes to Build 002. Check the player locally, preserve existing access settings and record the delivery procedure.

## Execution Evidence

- site/README.md
- site/scripts/campaign_release.py
- site/scripts/package-undertaking.py
- site/scripts/build-hosted.sh
- site/app/mine/route.ts
- site/app/route.ts
- site/app/player-release.ts
- acceptance/undertaking-stewards/publication/stage.py
- acceptance/undertaking-stewards/publication/verify_site.py
- acceptance/undertaking-stewards/publication/README.md
- acceptance/undertaking-stewards/publication/verification.json
- acceptance/undertaking-stewards/publication/old-title.png
- acceptance/undertaking-stewards/publication/new-title.png
- acceptance/undertaking-stewards/publication/resume-saved-town.png
