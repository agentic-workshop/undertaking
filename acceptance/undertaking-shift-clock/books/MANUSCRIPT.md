# Undertaking · Clock Edition editable books

This folder contains the editable typesetting and illustrations for *Your First Shift* and the *Playthrough Atlas*. The two books have independent page numbers. `ROM.sha256` identifies their cartridge. `PDF.sha256` records the matching print files.

## Build both books

Follow [the extraction, rebuild and verification steps](SOURCE.md) with the matching cartridge and macOS fonts.

Look in `book/` for the PDFs, composition inventories, page map, controller frame ledger and validation reports. The five labels on the giant encounter point directly to the items in the screen. The layout checker reports them as candidates for review. The additional manual check confirms those exact five labels and flags any other overlap.

## Revise the player’s guide

`manual.py` sets the reading order. `first_shift.py` lays out the pages. `references.py` makes page numbers clickable and distinguishes printed references to the Atlas. A page has a stable ID. Use that ID inside braces for a printed reference. Use the page’s exact destination in an optional link or a table row. Keep all costs, conditions and confirmation warnings beside the choice.

| Source | What to edit |
| --- | --- |
| `door.py`, `nine_bells.py` | Letter, controls, first sale, staff and save |
| `galleries.py` | Ore route, quantities, worked survey and coal alternative |
| `town.py`, `stewards.py` | Streets, price quotes, case file, second mine and first verdict |
| `practice.py`, `trade_school.py`, `offices.py` | Optional tests and changes a player can make in a campaign |
| `candidacy.py`, `franchise.py` | Two-mine campaign, routes to office, trials and witnesses |
| `almanac.py` | Quick reference, lessons, save recovery and troubleshooting |

The example follows deed 51A7 with Tutorial On and the Repair note. Native screens in `training/` show one particular result. The preceding setup, inputs and shift determine the values. The frontispiece illustrates the setting. The marked game screens use vector outlines and labels over the captured pixels.

## Revise the Atlas

Start with [the Atlas notes](ATLAS.md). Edit the chapter JSON, `bind.py` and the final page assignments in `gazetteer.py`. The chapter JSON files are the source of the prose. `album-final.json` supplies journey captions. Each `scenes/` trace supplies the actual inputs and screen checksums. `press.py` checks the ROM before a run. The typesetter loads the bundled images and regenerates the instrument diagrams.

## Check a change

Build both books again. Run all three checks. Inspect the affected pages at normal reading size and at enlarged scale. Check earlier and later pages that refer to them, especially action names, signs, quantities, travel time, saved shifts and the point at which a decision becomes final. Run a fresh controller replay when a direction changes.
