# Undertaking • Playthrough Atlas, Clock Edition

The PDF combines the mechanical reference and the complete set of recorded journeys. It uses one page count across four parts. The PDF outline, contents, screen finder, subject index and journal index all use internal destinations in the same file.

## Rebuild

Run from the matching game checkout. Set `CLOCK_ROM` to the absolute path of the Clock Edition cartridge identified in `ROM.sha256`. Set `CLOCK_SOURCE` to the absolute path of this folder. See [SOURCE.md](SOURCE.md) for the tested Python packages and fonts.

```sh
export CLOCK_ROM
python3 -B "$CLOCK_SOURCE/gazetteer.py"
python3 -B "$CLOCK_SOURCE/validate_atlas.py"
```

The builder checks each journey’s ROM identity and capture hashes. It reads the title and decision tables in `support/companion/journal/`. Use `--journal-labels PATH` to supply an updated label table from a staged journal. When preparing a later edition from a complete native replay, run `python3 -B "$CLOCK_SOURCE/rebind_atlas.py" "$REPLAY_DIRECTORY" "$CLOCK_ROM"` on a copy of the manuscript. The replay directory must include its manifest, all 100 traces and their PNGs. Keep the browser screens and standalone reference illustrations with their matched replay evidence. The maps record the original geographic data’s identity in `romSHA256` and the verified Clock binding in `atlasROM_SHA256`.

The default output folder is `book/`. Use `--output PATH` to run a proof elsewhere.

| File | Contents |
| --- | --- |
| `gazetteer.pdf` | The complete 9 × 12 inch reference volume. |
| `gazetteer-pages.json` | Stable page IDs and `journey-NNN` aliases mapped to printed numbers. |
| `gazetteer-journeys.json` | Exact per-view tap frames, interval bounds, capture hashes and page locations. Tap frames are measured from each journey’s start. |
| `gazetteer.json` | Composition inventory with image refs, links and warning lists. |
| `gazetteer-check.json` | Validation results and PDF checksum. |

Validation opens every page, checks the visible text and link rectangles, verifies the actual PDF destinations against the manifest, and checks that all 1,017 recorded views have a picture and an exact timing interval. Every one of the 25,543 taps is checked against the native trace. Open the PDF to review the images and colour before printing.

The `atlas-sittings/` folder contains the original three commissioned staff sheets. The Atlas clips each square in the PDF, using the 41 approved cell assignments beside the matching cartridge likeness. The seven original characters and the House seal appear in their native panels. The original characters also have full paintings in the hiring hall’s Portraits tab.

## Reader checks

The orientation links to the first paired decisions on p. 188. The four wedges and shift number are explained on p. 13. The hiring hall’s Portraits tab is explained on p. 90. On p. 246, Canvass +1 opens a quote. Release A, then press A on Sign to commit. B cancels the quote. The Reach chapters show the separate public and private inquiry quotes, including when their signatures can cost or restore extra crisis time. It flags the later paired hearings and trial costs, and the index warns before listing ending names.

The ordinary spending rule on p. 44 links to the east seam on p. 63. The exception in `mine/src/sim.c` applies on the recovery row once the starter seam is exhausted and the east seam still has ore. It lets the two cuts, one lamp, inward rail and ordinary drill use cash inside the $24 reserve. A quote using that path shows **REOPENING**. The ordinary $23 route needs $47 in the till before wages, with pit debt cleared. The emergency-seam test in `mine/tests/sim_test.c` covers spending below the reserve and rejects unrelated work.

At deed signing the west seam contains 48. The collapse follows one two-unit cut. `campaign_ready` applies its one-time one-half increase to the remaining 46, giving 69 when the repaired pit opens its books. `mine/campaign/letters.c` sums saleable ore under connected drills with HP remaining, excluding coal, cargo and untouched faces. The opening test records the two-unit cut and the First steam capture shows the resulting total.

Socket numbers I and II denote positions. The individual part determines the study requirement, as specified in `mine/campaign/socket.c`. Metallurgy I gives College rank 1 and Binding I gives rank 2 (`mine/campaign/hours/research.c`). The game’s College frontage privilege controls the discount.

For 51A7, the Growth audit happens on the second sale because the deed number is odd. The audit compares the count of installed ordinary and heavy drills against the count at signing. Quarter shares round down to whole dollars, with at least $1 due on a sale while a cash note has a balance. Both rules are in `mine/house/story.c`.

The second reader pass distinguishes the two openings by their controls, notes and cash after fitting. On the recorded Growth branch, the Journey 002 trace reports $85 due after the first sale and $123 after the second. That is the $40 charge less the $2 collection, before the Fuel rig exists.

The full campaign import opens a temporary copy. A later in-game save can replace the browser’s campaign save. A saved visit, lesson or journal replay starts a separate temporary session. Export that session’s signed save before closing it. In the Glass example, B returns from the receipt to the counter and Start opens the Guide there. The receipt path is implemented in `mine/campaign/navigation.c`. The full player’s import and rollback wording is in the matching offline release.
