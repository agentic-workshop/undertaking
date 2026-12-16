# Saint's Well keeper

[ONO-314](../../../../FEATURES/ONO-314-make-the-keeper-at-saint-s-well-guide-the-three-investigations.md) uses the existing House of Hours Casebook, verdicts, appeals and heirlooms. From the Exchange, the House Patent journal reaches the keeper with **Up → A** at E7. The controller replay checks the original mask, all three patrons and their motives, the recommended file and correct chapter, the active cursor after each return, and the exact city square on exit. Inspections and cancelled reviews leave the save, finances, clock, case progress and political standing unchanged.

| Patron | Investigation at first visit | Where the first testimony begins |
| --- | --- | --- |
| The Bell Below | **The Six Coats** connects Corda's ferry and six drowned workers to wages, pensions and housing. | Dove Relay |
| The Hollow Stag | **A Gate for One Cow** lets Mrs Peel show how a pit lease closes an old drove road. | Nine Bells |
| The Moth Queen | **The Second Sitting** asks why Vey pays for Mara to sit with his late daughter's face. | Saint Orra |

## Live Moth investigation

The untouched journal starts at shift 16 and a quarter, with $39 in the House purse. From the keeper, open **Moth → The Second Sitting → Sit in Vey's studio**. Signing costs $2 and one quarter and opens the next evidence. Buy one Salt at the Exchange, return to E7, and wash the iris plate. Follow the case's journey to Iron Depot and hear Mara. Return to E7 and buy back her face. The verdict itself costs $5, gives the Pit Union six standing, removes four Glassworks standing and awards the Iris Plate. The linked appeal still needs supporting testimony. The keeper records one solved case, then recommends the locally available **The Lamp Ward**.

## Controlled fixture checks

One fixture seeds both types of completed verdict and the earned heirlooms across the three chapters. The keeper opens each chapter's six rewards. Follow the reward back to its case and hearing to reach **Forty Blank Keys**, **The Gaoler's Milk** and **A Face in Custody**. The second fixture puts two Bell cases at Verdict due. The keeper recommends the earlier **Strix's Spare Hour** because the alternate verdict can be signed in Saint Orra. The other verdict requires a journey to Iron Depot. Both fixtures are temporary emulator states. All choices after setup use the native pad, and neither fixture signs a verdict or a hearing.

## Reproduce

Run with Python and PyBoy from the project root. Supply the adjacent linked `.noi` symbols with the ROM. The output includes the ROM and journal hashes, controller inputs, per-screen state, live payments and progress, fixture state, and 160 × 144 LCD captures.

```sh
python3 -B acceptance/undertaking-edition/well/keeper/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/keeper-evidence
```
