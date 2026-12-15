# ONO-174 Handheld navigation

Left and Right change subject. Up and Down move the selection, then cross to the next or previous chunk at the edge of the list. A chunk of prose can have no selectable rows. Moving back up to a full chunk selects its last option. The bar's thumb moves by chunk. The album preserves the card, reference, subject, chunk and selected row through an information link or a cancelled signature. The atlas, town map, recipe diagram, seed editor and Exchange lot keep their own directional controls.

The rail ledger's three station lists now scroll within Stations. The night post scrolls to its older letters within the same subject. Earlier mixed ledgers retain their subjects, including the guide, credit book, tenders, warehouse, holdings, rail petitions and outlying charter categories. The Hours edition signs a new deed directly from its seed editor. At the Exchange, A opens an unsigned lot. The arrows edit its quantity while the quote is open, and B cancels it.

New page builders report subjects in `hours_tabs`, chunks in `hours_chunks` and active label text in `hours_caption`. Reserve the tab line at the first text row after art and use brackets around the active subject. Each chunk can hold up to twelve choices, and each subject can hold up to sixteen chunks. Use `U.tab` for subject and `U.leaf` for its visible chunk. The scroll controller provides track-start and thumb coordinates as physical scanlines.

## Checks

- The focused host check passed against the A-only Exchange controller. It compiles the product controller and campaign model in a temporary directory and covers the railway, dispatch, Exchange, deed and field return. It drives a fixture Hours ledger through a prose-only chunk, an information link, a cancelled signature, the Select shortcut and stack rollover.
- The unchanged v5 and v6 layout suites passed against the current controller source, with 254,627 and 256,868 page layouts respectively. The widest text reached pixel 158 of 160 in both. Pad-driven PyBoy checks also passed on both comparison ROMs through new deed, opening, ledger return, one save and cold resume.
- The Hours replay opens the CGB build with the real pad, tests the screen pixels at the scroll bar and reproduces the player-facing return trail. It writes the ordered input log, captures, ROM hash and sampled machine budgets beneath the requested folder.

```sh
sh acceptance/undertaking-hours/navigation/host.sh
python3 -B acceptance/undertaking-hours/navigation/replay.py /private/tmp/hours-navigation
```

The [linked replay](navigation.json) passed on `eef7ce4a` with 174 presses and 3,541 LCD frames. Compare [the first station list](stations-first.png) and [the last](stations-last.png). [An article](information.png), [a prospective retainer](retainer-unsigned.png) and [an unsigned lot](lot-unsigned.png) all returned on B.
