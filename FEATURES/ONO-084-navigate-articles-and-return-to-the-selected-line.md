# ONO-084 Navigate articles and return to the selected line

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: undertaking-codex
Lane: navigation
Satisfies Gates:
Owner Surface: codex-navigation
Delegation Class: worker

## Summary

Model contents, sections, lists, leaves, See also and a bounded trail using the existing buttons.

## Why This Exists

An article about the lift can lead to the cart, a blocked route, then the lift again. Returning must not mean starting the search over.

## Dependency Notes

Depends on: ONO-036

## Read Scope

- references/undertaking/codex/
- gates/UNDERTAKING-CODEX.md
- mine/

## Write Scope

- mine/campaign/codex/navigation/
- acceptance/undertaking-codex/navigation/

## Acceptance Criteria

- Up and Down move between rows or related links. A opens a selection. Left and Right turn leaves or pages of a list. Show the selected row, current section and page position without relying on colour alone.
- B restores the previous article, page, link and scroll position, then returns to the caller at the root. Select goes to Contents in one press. Start exits directly and retains the caller’s existing resume behavior.
- Use a bounded stack separate from campaign menus. Define behavior when full, on cycles, at a list boundary, with zero links and after an invalid destination. Even an arbitrarily long trail must have a working way out.
- A held entry button must not open a second item. A+B in the book must not change mine scale, sign an order or turn into a stray press on return.

## Validation Notes

Run a table-driven host controller model against the fixture and real catalogue. Cover reversals, cycles beyond the history bound, a single-topic section, long lists, repeat input and all three exits. Retain the traces and memory accounting.

## Execution Evidence

- acceptance/undertaking-codex/navigation/ONO-084.json
