# Undertaking player journeys

Build the offline journey book with Python 3.10 or later. The journey runner produces the reports and native LCD captures the book uses.

```sh
python3 -B acceptance/undertaking-stewards/journeys/review/build_book.py \
  --journeys /path/to/journeys \
  --conformance /path/to/flow-proof/conformance.json \
  --alternatives /path/to/blind/report.json \
  --output /path/to/player-journeys.html
```

Choose **Open blind playtest** for a goal without the recorded solution. Each archived journal has a **Download starting save** link. Save your own House and export it before importing a practice file. Blank starts use deed 51A7 with Tutorial off. In **Observer notes**, record the choice, the player’s expectation, the input and the result. The **Download case notes** button creates a text file for that case and includes the ROM fingerprint. The page keeps the notes only while it is open. Use **Reveal recorded route** when the player is finished. **Blind playtest case** takes you back to the notes.

Open or share the generated HTML. It embeds the screenshots, style and navigation. Omit `--conformance` and `--alternatives` when you have only the player replay. The second option adds the verified comparison runs for Nine Bells protection and Eberl’s loan. The cartridge stamp shows the ROM and symbol fingerprints and the emulator version. The generator checks that the reports and optional proof refer to the same cartridge and that each milestone PNG matches its recorded checksum.

Choose a goal and start from the listed journal or a fresh cartridge. Follow **Play this step** from top to bottom. A count next to a direction means to tap it that many times. The route includes Back, tab changes, travel, movement in the live mine and restarts. Each step shows how many inputs the replay used and how many the reviewed route allows, when that limit is available. The LCD captions describe where the route stops. Supplemental images show choices or receipts recorded during the step and use their own recorded checksums when available. The chapter’s review question follows the route.

The House ledger and time rows show the change over the entire milestone, including any shift-bell settlements. Where a milestone opens an archived journal, the book uses the restored account as its starting point. The railway comparison runs twice from the same starting journal. Restart at the point marked in the directions for the second run. The controller tape lists every recorded event. Exact frames and focus are available under **Checks and trace**, along with transition proof when supplied.

If a run stopped at a failed milestone, the book displays the failed check and its available LCD. When adding or changing a route, review the chapter and outcome wording in `editorial.py` against the new replay. Journeys and milestones without a written note use the recorded goals and checks. The [controller atlas](../../navigation/atlas/README.md) can show the wider transition graph.
