# Reading the manual as a first-time player

[Reader reports](reports.zip) · [Proof hashes and report index](proofs.json) · [Book records](../books/README.md)

These are simulated first-time readers. They are independent Sol 6.2 agents in clean contexts. No children took part. The brief asked each reader to play the role of a 15-year-old who enjoys detailed simulation games, wants to get to the fun and may need to teach a younger friend. Readers had the PDF, with no access to game sources, earlier critiques or answers. They read in order and stopped every few pages to say what they would do, what they expected to see and where the instructions left them guessing. They looked for phrases that sounded artificial or asked a player to interpret a clue to learn a control.

The reports are evidence of comprehension and include mistaken assumptions and disagreements. A prediction in these notes is separate from an [emulator result](../lessons/README.md). Each full round used a new pair. The eighth pair returned for the two targeted checks after their full reads.

## Versions

| Read | Pages | Decisions |
| --- | ---: | --- |
| Earlier guide and opening sample | 302 for the earlier guide | Give the inventory and spoilers to the Atlas. Follow one House through the first sale and the first signed shift. |
| 1 | 113 | Separate the device instructions. Put cash, crew, coal and the saved shift beside the relevant actions. |
| 2 | 117 | Show the mine pointer, account changes and the route back from optional exercises. |
| 3 | 125 | Expand the campaign routes for defence, trade and office. Make the cost of a confirmation visible before the player accepts. |
| 4 | 133 | Follow the same House from a new deed to Warden. Check both verdicts and explain the working majority. |
| 5 | 135 | Rehearse the last trip. Show the trial costs, goods and deadline. Check the choices available on a cartridge with one active save. |
| 6 | 136 | Replace Eberl’s Glass in the same lesson. Check the early widow verdict, the pit transfer and the new lease count. |
| 7 | 136 | Put the one-save decision at the start. Distinguish the election save from the summit retry. Add the way back to campaign jobs after optional chapters. |
| 8 | 136 | Two readers each recorded 34 four-page stops. Both could teach the opening and follow the main path. They flagged several side routes and save and recovery instructions. |
| Print checks | 136 | Recheck the 14 revised pages and destinations, then the three remaining copy changes. The proof index lists exactly which pages changed. |

## What the last pair found

- **Pages 16, 52 and 56.** The drill fault sent a player to a turret exercise. Payroll help opened the first-sale recovery page. A lease refusal pointed a cartridge player to a separate practice session. The new directions give the drill repair on the current page, link payroll to the wage explanation and let the player earn money at Red Abbey.
- **Pages 74 and 81.** A turret needs two spare steam units and an Arc Turret needs three. The guide advises keeping the standard model at 8/6. The Glass lesson now separates a fresh batch from the batch after a local sale. The latter ends with two panes and $47. [Screen checks](../lessons/field-checks/README.md)
- **Pages 103–104 and 112–113.** The supply table includes an optional Tonic. The instructions now give the alternative shopping list, batch quantity and final count. The raid link goes to the repair procedure. The election footer returns to the three paths.
- **Pages 121–123.** Players who want to return to the election can keep their earlier save. Players who want to retry the summit can save on arrival. The tutorial tip before Trial 1 has an explicit close instruction. [Restore Shift 32](../lessons/field-checks/lcd/keep-save-08-before-election-restored.png) · [Restore Shift 33](../lessons/continuation/lcd/warden-08-summit-restored.png)
- **Pages 2, 3, 54 and 109.** Show how cartridge players can follow the chapter route. Tell keyboard players when to click the game to restore focus.

Some small lettering in the native game captures needs zoom on a narrow display. The instructions repeat the key labels and results in print. The game’s Options screen still says “until you sign”. Page 131 explains the action that actually overwrites a saved House. The handheld keeps one active save.

## Atlas

Five separate reports cover the reference, journeys and the checks immediately before a decision. The last pass included the full page range. The final corrections clarified the opening, survey and replay directions on pages 21, 27 and 270. The [technical checks](../books/checks/gazetteer-check.json) cover the complete Atlas.

## Inspect a report

```sh
readers=acceptance/undertaking-first-shift/readers
unpack=$(mktemp -d)
python3 -B -m zipfile -e "$readers/reports.zip" "$unpack"
cat "$unpack/shift-paper-r8.md"
cat "$unpack/shift-pc-r8.md"
```

The archive preserves the original wording. Page numbers in an earlier critique refer to that proof. The index records each proof’s digest and the checksums of the independent reports.
