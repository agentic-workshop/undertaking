# ONO-083 Index the Codex by subject and by name

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: catalogue
Satisfies Gates:
Owner Surface: codex-catalogue
Delegation Class: worker

## Summary

Give each article, heading, illustration and link a stable identity. Publish the authoring contract and the player’s map of the book.

## Why This Exists

Finding the answer should depend on what the player knows. Someone who knows the term and someone staring at a stopped lift need different ways in.

## Dependency Notes

Depends on: ONO-036, ONO-056

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/catalogue/
- acceptance/undertaking-codex/catalogue/

## Acceptance Criteria

- Provide Contents, a short list of sections, topic lists and an alphabetical index with jump ranges that need no keyboard. Include a first-shift route and problem names such as No dividend, Lift stopped and No Glass.
- Each topic has a stable key, one home, display title, index aliases, source rule, pages, optional art, ordered related links and a disclosure policy. Distinguish story variants from separate mechanics.
- Account for every heading of the old nine folios, the four campaign guide topics and the subject list in the brief. The same article must be reachable by name and by subject. Aliases must resolve to the same content.
- Supply a minimal linked example with a two-page entry and a deliberate cycle so the model, rendering and editorial lanes can proceed independently.

## Validation Notes

Generate a coverage table from the catalogue and enumerate paths to every public topic from a cold title. Demonstrate a common synonym, a long title, an empty index range and two terms with the same initial.

## Execution Evidence

- acceptance/undertaking-codex/catalogue/ONO-083.json
