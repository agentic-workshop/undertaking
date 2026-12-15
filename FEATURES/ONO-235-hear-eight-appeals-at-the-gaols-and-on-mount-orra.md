# ONO-235 Hear eight appeals at the gaols and on Mount Orra

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_appeals
Satisfies Gates:
Owner Surface: hours-appeals
Delegation Class: worker

## Summary

Bring witnesses back after a verdict. Eight optional hearings connect the four cycles, two prisons in Saint Orra and the survey house on Mount Orra. Read the first decision in the witness’s own account. Decide whether to commute the sentence or enforce it, with a quoted price, a change in public standing and a tangible consequence.

## Why This Exists

The docket review found that none of the principal files led to the high country or the gaols. Returning witnesses let a player see a later consequence of a verdict and its cost to another institution.

## Dependency Notes

Depends on: ONO-180, ONO-193, ONO-194, ONO-195, ONO-196, ONO-197, ONO-198, ONO-215, ONO-221

## Read Scope

- mine/
- acceptance/undertaking-hours/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- mine/campaign/album.h
- mine/campaign/hours/appeals.h
- mine/campaign/hours/appeals.c
- mine/campaign/hours/hearings.inc
- mine/campaign/hours/casebook.c
- mine/campaign/hours/hours.c
- mine/campaign/hours/hours_pages.c
- mine/campaign/hours/clock.c
- mine/campaign/hours/signing.c
- mine/campaign/hours/closing.c
- mine/campaign/hours/glossary_estate.c
- mine/campaign/hours/cabinet.c
- mine/campaign/hours/glossary_studies.c
- acceptance/undertaking-hours/appeals/

## Acceptance Criteria

- Give every institution a voice and both earlier verdicts a different consequence. Connect each appeal to two principal files. Show the place, evidence, cash, effects on standing and the award before signature. No hidden Sleeper disclosure or compulsory detour.
- Exercise eight appeals, two prior rulings and two final orders. Reject repeat, short cash, full award, wrong place and missing dossier without spending time or changing testimony. Keep both the order and the claimant's account after save and cold load. Play at least one case and hearing by pad.

## Validation Notes

Check 32 combinations on the production model, controller and text compositor, including capped awards and last-shift receipts. Retain a pad journey through the docket and a reload under acceptance/undertaking-hours/appeals/. Check both versions of the testimony, ledger, effects and map links.

## Execution Evidence

- acceptance/undertaking-hours/appeals/README.md
- acceptance/undertaking-hours/appeals/model/README.md
- acceptance/undertaking-hours/appeals/pad/public-commute.png
- acceptance/undertaking-hours/appeals/pad/private-uphold.png
