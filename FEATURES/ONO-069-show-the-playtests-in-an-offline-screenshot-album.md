# ONO-069 Show the playtests in an offline screenshot album

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-campaign
Lane: album
Satisfies Gates:
Owner Surface: campaign-album
Delegation Class: worker

## Summary

Show the playtests in an offline screenshot album for the Undertaking campaign.

## Why This Exists

Let JC see real campaigns, zoom levels and outcomes without spoiling the finale by default.

## Dependency Notes

Depends on: ONO-056

## Read Scope

- mine/

## Write Scope

- mine/campaign/player/album.mjs
- mine/campaign/player/album.html
- acceptance/undertaking-campaign/album/

## Acceptance Criteria

- Use unmodified native game captures and make the gallery available without a service or internet connection.

## Validation Notes

Inspect the standalone album at desktop and mobile sizes, verify captions and exposure of spoilers.

## Execution Evidence

- acceptance/undertaking-campaign/album/ONO-069.json
