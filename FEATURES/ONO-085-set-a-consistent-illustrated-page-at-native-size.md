# ONO-085 Set a consistent illustrated page at native size

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: pages
Satisfies Gates:
Owner Surface: codex-pages
Delegation Class: worker

## Summary

Design and measure reusable 160 by 144 layouts for contents, indexes, articles, multi-page examples and related links.

## Why This Exists

The first nine pages have fixed-width type. The House has proportional type and a different visual rhythm. A player should recognise the book from any entrance.

## Dependency Notes

Depends on: ONO-036, ONO-056

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/pages/
- acceptance/undertaking-codex/pages/

## Acceptance Criteria

- Use the House lettering, dark ink, warm paper, brass rules, legible row marker and a shared control strip on every template. Reserve isolated luminous pixels for uncanny subjects. Use an explicit shape or word for selection, warning and undiscovered entries.
- Show the parent subject, article identity and page position. Devote room to one intelligible rule, example or route. Split long text at meaningful breaks instead of shrinking type, hiding text or covering the footer.
- Provide measured space for an illustration, a sprite specimen with a caption, a text-only page and a small numeric example. All templates must work for long words, punctuation, amounts, multi-digit pagination and the final row.
- Export exact line bounds and palette roles for the compiler. No typography or control variant may depend on a different host font.

## Validation Notes

Deliver native frames of each template, a measured tile and text grid and a contact sheet at integer enlargement. Deliberately overflow the longest label and demonstrate that the check fails. Review the actual 160 by 144 image at one-to-one scale.

## Execution Evidence

- acceptance/undertaking-codex/pages/ONO-085.json
