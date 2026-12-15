# ONO-233 Banking renewals and recruitment intake

*Undertaking, the House of Hours*, deed `51A7`. Banking adds $1 per rank to a repeat family note backed by the latest signed output from the relevant ward or an operating pit. Recruiting gives a newly signed officer 3 XP and 3 loyalty per rank. The House pays the existing discounted signing fee.

## Signed model checks

| Rank | First family note | Idle or failed renewal | Backed renewal | Recruiting fee | Starting XP | Starting loyalty |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | $37 | $22 | $37 | $13 | 0 | 60 |
| I | $37 | $22 | $38 | $12 | 3 | 63 |
| II | $37 | $22 | $39 | $11 | 6 | 66 |
| III | $37 | $22 | $40 | $10 | 9 | 69 |
| IV | $37 | $22 | $41 | $9 | 12 | 72 |
| V | $37 | $22 | $42 | $8 | 15 | 75 |

Every note cost $26 at signature and settled exactly once after four shift bells. Unfiled production and output from another ward left the renewal at $22. Reports from the correct ward and an operating pit each qualified. Raising Banking and losing signed output while a note was outstanding left the face value fixed. Pending-note and short-purse refusals preserved the House record.

The fixture gave a serving regent and a new recruit the same lesson. The regent gained XP from the shift; the recruit kept the intake grant once. The grant survived the restore hook. Short funds, a repeated signature and signing the same person after retirement left the record byte-identical. A different recruit received their own grant in the vacated seat. Ranks III–V supplied enough experience to buy the first promotion. Rank V reached the loyalty threshold that adds one point of authority before promotion or posting.

Classic and Trial checked the first and repeat terms of all eight families. Both editions kept their family rates for backed notes and the $22 return from unbacked notes.

## Cartridge text and build

The Patent Book lists the premium and intake grant next to their existing discounts. The interview and retainer show starting XP and loyalty. The prospective interview includes the loyalty contribution to authority at rank V. The finance book and confirmation show the premium for a supported renewal, and the active note shows its locked face value.

The fixture measured and painted 612 pages from the production builders. The largest prose row was 146 pixels and the largest selectable row was 132 pixels. The macOS host linker reported alignments in packed cartridge tables. All six changed modules compiled with GBDK within the 15,500-byte working bank budget. The earlier Codex check passed at 150 pixels maximum, and the six-branch combination suite passed its 120 rank transitions and its matched combinations.

## Reproduce

From the repository root, with Node.js and a C99 compiler. The script compiles banked GBDK objects when the SDK is installed locally or `LCC` names its compiler.

```sh
sh acceptance/undertaking-hours/returns/run.sh
python3 -B acceptance/undertaking-hours/glossary/check.py
sh acceptance/undertaking-hours/combinations/run.sh
```

[Model and page checks](check.c) · [Earlier-edition probe](legacy.c) · [Observed output](host-output.txt)

The note fixtures set the signed report inputs and let the production campaign issue, age and collect the notes. This evidence covers the host model, text compositor and individual native objects. Linked ROM and controller evidence belong to the integrated qualification.
