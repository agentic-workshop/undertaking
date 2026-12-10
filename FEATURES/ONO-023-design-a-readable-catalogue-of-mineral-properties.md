# ONO-023 Design a readable catalogue of mineral properties

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: mine-enrichment
Lane: mineral-properties
Satisfies Gates: MINE-ENRICHMENT
Owner Surface: mineral-properties-23
Delegation Class: worker

## Summary

Describe common, rare and exceptional deposits by family, depth, static silhouette, grade, equipment, yield or extraction time and exceptional animation. Specify occurrence and seed fixtures.

## Why This Exists

Describe common, rare and exceptional deposits by family, depth, static silhouette, grade, equipment, yield or extraction time and exceptional animation. Specify occurrence and seed fixtures.

## Dependency Notes

Depends on: ONO-020

## Read Scope

- ARCHITECTURE.md
- mine/src/

## Write Scope

- references/enrichment/minerals.md
- references/enrichment/minerals-contact.png
- acceptance/mine-enrichment/ONO-023.json

## Acceptance Criteria

- Describe common, rare and exceptional deposits by family, depth, static silhouette, grade, equipment, yield or extraction time and exceptional animation. Specify occurrence and seed fixtures.

## Validation Notes

Check source-bound examples against the design and obtain independent node QA.

## Detailed planning contract

Use [the mineral catalogue](../references/enrichment/minerals.md) as the source-bound proposal. For every common and exceptional family, specify name, grade and sale rate, legal depths, rarity and selection method, static native silhouette, equipment requirement, stroke quantity or time, inspection text and depletion result. Name the decision owner and distinguish proposed behavior from accepted existing rules. Distinguish all families by shape as well as palette, including buried ore in its stratum colors, and state any exceptional animation and its static fallback.

Specify how the distribution covers all legal free-depth floors and preserves established seed outputs where promised. Include depth bands, both sides, maximum exceptional deposits, the fallback when an exceptional roll finds no eligible location, and an exhaustive 16-bit seed method with counts, denominator and reproducible examples. Explicitly account for grade-one recovery stock at x12 on rows 8, 9 and 10, and the recovery-row selection rule. State which seed fixtures are measured against the actual completed design, without carrying forward obsolete candidate-horizon figures.

Show a native contact sheet and inspection examples for buried, exposed and depleted cells; compare readability at 160×144 with other cues. Document how source identity maps into existing grade-based freight and the compatibility and budget implications, including ROM, fixed WRAM, tiles, palettes, VBlank and OAM. Independent QA checks the final catalogue, examples, distribution and source-bound design evidence.

## Execution Evidence

- acceptance/mine-enrichment/ONO-023.json
