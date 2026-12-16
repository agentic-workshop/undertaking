# Undertaking • Playthrough Atlas

The PDF combines the mechanical reference and the complete set of recorded journeys. It uses one page count across four parts. The PDF outline, contents, screen finder, subject index and journal index all use internal destinations in the same file.

## Rebuild

Use the game repository with the First Shift release cartridge, SHA-256 `185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07`. Run from the root of that checkout. The typesetter uses the macOS system fonts registered by `press.py`. Install ReportLab, Pillow and PyMuPDF in the active Python environment. Set `FIELD_EDITION` to the absolute path of this folder.

```sh
python3 -B "$FIELD_EDITION/gazetteer.py"
python3 -B "$FIELD_EDITION/validate_atlas.py"
```

The builder checks the cartridge hash and every journey capture before laying out the pages. Its default journey titles come from the release's `companion/journal/chronicle-route-labels.json`. Use `--journal-labels PATH` to supply that file from a staged copy of the matching journal. The source assets are the field edition's artwork, views and traces, plus the additional cartridge views that `press.py` resolves from the checkout. Keep the matching traces, views, journal and cartridge together when changing revisions.

The default output folder is `book/`. Use `--output PATH` to run a proof elsewhere.

| File | Contents |
| --- | --- |
| `gazetteer.pdf` | The complete 9 × 12 inch reference volume. |
| `gazetteer-pages.json` | Stable page IDs and `journey-NNN` aliases mapped to printed numbers. |
| `gazetteer-journeys.json` | Exact per-view tap frames, interval bounds, capture hashes and page locations. Tap frames are measured from each journey’s start. |
| `gazetteer.json` | Composition inventory with image refs, links and warning lists. |
| `gazetteer-check.json` | Validation results and PDF checksum. |

Validation opens every page, checks the visible text and link rectangles, verifies the actual PDF destinations against the manifest, and checks that all 1,017 recorded views have a picture and a timing interval in the right place. Open the PDF to review the images and colour before printing.

The `atlas-sittings/` folder contains the original three commissioned staff sheets. The Atlas clips each square in the PDF, using the 41 approved cell assignments beside the matching cartridge likeness. The seven legacy portraits and the House seal appear in their native panels.

## Reader checks

The orientation links to the first paired decisions on p. 188. It flags the later paired hearings and trial costs, and the index warns before listing ending names.

The ordinary spending rule on p. 44 links to the east seam on p. 63. The exception in `mine/src/sim.c` applies on the recovery row once the starter seam is exhausted and the east seam still has ore. It lets the two cuts, one lamp, inward rail and ordinary drill use cash inside the $24 reserve. A quote using that path shows **REOPENING**. The ordinary $23 route needs $47 in the till before wages, with pit debt cleared. The emergency-seam test in `mine/tests/sim_test.c` covers spending below the reserve and rejects unrelated work.

At deed signing the west seam contains 48. The collapse follows one two-unit cut. `campaign_ready` applies its one-time one-half increase to the remaining 46, giving 69 when the repaired pit opens its books. `mine/campaign/letters.c` sums saleable ore under connected drills with HP remaining, excluding coal, cargo and untouched faces. The opening test records the two-unit cut and the First steam capture shows the resulting total.

Socket numbers I and II denote positions. The individual part determines the study requirement, as specified in `mine/campaign/socket.c`. Metallurgy I gives College rank 1 and Binding I gives rank 2 (`mine/campaign/hours/research.c`). The game’s College frontage privilege controls the discount.

For 51A7, the Growth audit happens on the second sale because the deed number is odd. The audit compares the count of installed ordinary and heavy drills against the count at signing. Quarter shares round down to whole dollars, with at least $1 due on a sale while a cash note has a balance. Both rules are in `mine/house/story.c`.

The second reader pass distinguishes the two openings by their controls, notes and cash after fitting. On the recorded Growth branch, the Journey 002 trace reports $85 due after the first sale and $123 after the second. That is the $40 charge less the $2 collection, before the Fuel rig exists.

The full campaign import opens a temporary copy. A later in-game save can replace the browser’s campaign save. A saved visit, lesson or journal replay starts a separate temporary session. Export that session’s signed save before closing it. In the Glass example, B returns from the receipt to the counter and Start opens the Guide there. The receipt path is implemented in `mine/campaign/navigation.c`. The full player’s import and rollback wording is in the matching offline release.
