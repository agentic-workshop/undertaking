# ONO-207 Character sheets

The House of Hours uses State, Work, Risk and Orders for the owner's deed, the House, each ward, each holding, its steward and each mine crew. Empty personnel and crew records have one reading context. The House lists mines and support posts, then wards, on successive State leaves. The owner can go directly to a ward, its workshop and the named steward. Work compares receipts with costs, shows abilities or fittings, and links onward to the relevant orders. The forecast uses the same risk model as incident checks. Distant records show filed faults, support and accounts, with the age of the report beside them. An in-person reading and an owner's signed order are identified separately where both are available.

## Host controller and layout

`check.sh` uses the production album controller, sheets, Codex and campaign model, with display and pad hardware replaced. The test visited 175 chunks and checked 1,778 text rows with the cartridge's proportional font and information glyph. The widest row measured 149 pixels. Option rows remained within 138 pixels. The controller opened 563 information links and restored the same page, reference, subject, chunk and highlighted control on B. The Realm remained byte-identical throughout those reads.

The all-titles fixture covered all 12 retained seats, all nine holdings, four wards, three crews, House and owner. It also tested maximum counters, an owner's crisis and closing accounts, an unleased workshop, a missing crew and a confirmed loss. The test visited a ward and its workshop, compared the same incumbent's name in both places, opened the equipped Open Books article, read the workshop's Crime article and retraced the entire route. With the owner away, a private failure, patrol use, support change, unreported death, unpublished letter and a coal and posting change left the corresponding readouts unchanged. The live authority and skill stopped applying on the unreported death while the filed estimate stayed available.

Run from the repository root. This uses the generated font included in a previous Trial build. Case text is generated in a scratch directory.

```sh
sh acceptance/undertaking-hours/sheets/check.sh
```

## CGB emulator replay

The pad-only `replay.py` ran on deed `51A7`. It started at the owner record, followed the ward, workshop, House, mine and crew links, then earned money, travelled to Saint Orra, leased Glassworks, retained Inez Shaw and appointed her steward. It reopened the workshop from the owner's record and reached the same Inez Shaw sheet from the assigned post. The replay made 90 information visits in 547 pad presses. Every B press restored the source tuple, an identical 160 × 144 LCD image and byte-identical Realm state. The two reading trails preserved Realm state and left both journal slots untouched. The largest sampled sprite load was 16 overall and six on one scanline. Minimum sampled SP was `DF43`, 707 bytes above the harness floor.

The binary was an isolated relink of the campaign lead's integrated Hours build `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`. Only the sheet and profile objects were recompiled for that run. GBDK placed 8,540 and 7,212 bytes respectively in their ROM banks, with no static RAM in either object. The replay and linked SHA-256 are recorded in [native.json](native.json). Selected native captures show the [owner](owner.png), [workshop](held-workshop.png), [incumbent](incumbent.png), [protective works](mine-defences.png) and [crew](crew.png).

```sh
python3 -B acceptance/undertaking-hours/sheets/replay.py /private/tmp/hours-sheet-replay
```

The replay uses the current integrated Hours build by default. Pass `--rom` with a matching `.noi` file to check a different link. Physical Chromatic and browser checks remain part of cartridge qualification.
