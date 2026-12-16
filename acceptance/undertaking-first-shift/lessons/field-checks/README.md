# Supplementary Undertaking field checks

These controller runs used PyBoy 2.9.0 on 15 December 2026 with the illustrated `185fe5a6` cartridge and its linked symbols. The original traces used normal pad input and read game state for assertions. [Controller schedules and original trace digests](controller.json)

## Run shifts and read the right total

The two runs started from **A spare hand** at Shift 2 with $27 House cash, 55 ore at the drill and 2 Ichor. In **Mine works → Run the works**, both **Run one shift** and **Run three shifts** immediately advanced time. The receipt showed the full order's production and the change in House cash. The later Pit statement described the last shift, and its next Accounts page showed the warehouse total.

| Order | Receipt | Result | Last Pit statement |
| --- | --- | --- | --- |
| Run one shift | Sold 2 ore, +1 Ichor, +$5 | Shift 3, $32 House, 53 ore left, 3 Ichor | 2 ore, $10 gross, $5 costs, 1 Ichor |
| Run three shifts | Sold 6 ore, +3 Ichor, +$15 | Shift 5, $42 House, 49 ore left, 5 Ichor | 2 ore, $10 gross, $5 costs, 1 Ichor |

## Keep or replace the signed shift

On the tested cartridge, **New deed with tutorial**, **Sign the deed**, **Ride to a new frontier** and **Replay seed** start fresh play while the last signed save stays available. Opening the new Guide also leaves it intact. The cold restart still reached Shift 2 with $27 and Inez Shaw posted after testing the same seed and an Options change from `51A7` to `61A7`.

At **A NEW DEED**, press **B** to cancel before signing. If the new opening has already begun, cold-restart to reach **Resume the House**. The opening Inez screen has no restore command. From the House books, **Start → Right → Return to saved shift** opens **BREAK THE SEAL**. This review defaults to **Cancel**. **Down, A** on **Restore the House** deliberately discards unsaved play and opens the last signed shift.

Pressing **A** on **Save to cartridge** writes immediately. **SIGNED AND SEALED** is the receipt. In the fresh run, the first write changed the restore point to Shift 0 with $0 and a vacant steward’s seat. Both a cold restart and an in-game restore from unsaved Shift 1 selected this new entry. The previous Shift 2 record physically remained in the other SRAM block after that write, with no ordinary restore option to select it. The test did not check torn writes or physical power loss.

## Decide the widow’s claim

From the signed Red Abbey refill at Shift 13, 3/4, travel to Saint Orra, then open **Deed → Casebook & relics → Petitions → Bread on the Tally**. **Compare the debt books** costs $3 and one quarter, which closes Shift 14. **Return to the file** shows **Verdict due** at Shift 15 with $66.

| Verdict | Price and cash | Standing recorded in the original transcript |
| --- | --- | --- |
| Demand wages in coin | $5, leaving $61 | Pit Union 58 → 65. Eberl 50 → 46. |
| Guarantee the bakehouse | $3, leaving $63 | Eberl 50 → 56. Pit Union 58 → 55. |

Both choices award **Aster’s Blue Tally**. The original starter had no city loan for it to strike. Nine Bells paid the last $10 of its separate Repair Note by the bell before the verdict. The dated city copy still showed $10. Returning to Nine Bells verified **Due $0**. A separate branch took an Exchange Bank loan, used the tally to reduce that city debt from $56 to $36, and confirmed that the House purse stayed at $109 and the privilege was recorded. All three branches played on isolated copies.

## Choose a public or private inquiry at Vesna Baths

From **A spare hand**, take the one-shift road north from H08 to G08. **A → Set out** reaches Vesna Baths at Shift 3, with $27 and 2 Ichor. Both decisions advance one shift. The control run chose **Run the works → Run one shift** at the Baths without settling the inquiry.

| Action | Direct payment and goods | Read at Shift 4 |
| --- | --- | --- |
| File for public inquiry | Receive $9, 2 Ichor and 1 note | $41, 5 Ichor and 1 note. Map marks the Baths **Filed**. |
| Buy her eye wash | Pay $5 and receive 1 Tonic | $27, 3 Ichor and 1 Tonic. Map marks the Baths **Private**. |
| Run one shift, leave inquiry open | No inquiry payment or goods | $32 and 3 Ichor. |

The $5 and 1 Ichor delivered by ordinary Nine Bells mail explain the difference between the direct quote and the resulting total. The filed shift sold two ore for $10, paid $3 wages and paid $2 on the Repair Note. The following shift's revenue and cargo remained in transit. Both settlement receipts offer **Follow Bellows** and **Follow Orchard**. The open inquiry says to file all three stops for leverage. A private deal removes that bonus. The check reached the follow-up choices. It did not complete the chain or measure the bonus. [Inquiry implementation](../../../../mine/campaign/country.c)

## Inspect copper, Foxfire and water

From **The cavern watch** on deed `51A7`, take command, place the reticle on the deposit and press **A**, then choose **INFO**. The runs captured both visible phases of the marked cell, the normal field, the order menu and the native survey card.

| Target | Field position | Read on INFO |
| --- | --- | --- |
| Cleavable Copper | Column 13, depth 33 | Drill row 32, grade 2, 19 ore, $8 per ore, **HEAVY: 4 ORE PER CUT**. |
| Foxfire | Column 14, depth 53 | Drill row 52, grade 3, 104 ore, $12 per ore, **+8 STOCK / +2 TICKS**. |
| Aquifer | Column 8, depth 23 | **AQUIFER** at the reticle. No ore grade, price or quantity. |

The copper and Foxfire cells had no machine. These runs checked survey information on one deed. They did not build or run a new machine, mine those deposits or act on the aquifer.

## Coal face alternate and the three saved achievements

The route starts on the generated coal-face save at Shift 8, 3/4 with $58 House, $28 pit, four coal and staffed west and coal drills. **Hew coal by hand** brings four sacks for $0 and spends two quarters. Hire the third hand for $3, transfer $24 to the pit and use **Take command**. Order **TUNNEL** at 11,8 and 12,8, **LAMP** at 12,8, **RAIL** at 11,8 and **DRILL** at 12,8. The five direct orders cost $23 from the pit. Use **Hands, rigs and coal → Stations → Post an idle hand** to staff the new drill for $0 and one quarter. All three posts stayed staffed. Away wages were $4 per shift. The field payroll for three hands is $12 every 96 field ticks.

| Achievement | Continued decision | Cold-resumed state |
| --- | --- | --- |
| [Three posted hands](checkpoints/coal-first-three-posts.sav) | Post the east drill and sign at Nine Bells. | Shift 10, 0/4, $45 House, $28 pit, eight coal. |
| [Back from the tally box](checkpoints/coal-first-rejoined.sav) | Go to Saint Orra, pay $2 for bakehouse testimony, $18 for Haulage I and $17 for Cinder. Return to Nine Bells, spend $2 and one Cinder to warm the box, and sign. | Shift 13, 0/4, $30 House, $28 pit, eight coal, Haulage I, **Evidence taken**. |
| [Fast cart and standing bid](checkpoints/coal-first-works.sav) | Work a gang, buy four coal for $8, file a bid up to $3 per sack, fund the pit, fit the $10 fast cart at 11,8 and work another gang. | Shift 15, 3/4, $43 House, $28 pit, ten coal and all three posts staffed. |

At standard pace, the coal drill cut two sacks each working shift while the boiler used two through the town errand. The standard route finished with two units left in the seam. A run adding 45 frames between field inputs completed at Shift 14, 0/4 with $53 and seven sacks. A run adding 90 frames between field inputs bought four sacks for $12 before travel and completed at Shift 14, 1/4 with $35 and six sacks. The seam had emptied in both slower runs and the coal rig remained posted. The three archived saves represent the standard route.

## Council and the Warden finish

**Canvass route.** Begin with **One more vote** at Shift 49 with $125, two counted wards and the last Glass. Review Eberl's audience and press **B** to keep the Glass. The quote would trade it for one leverage, raise Eberl 55 → 67 and cut Falk 62 → 58. **Compare ward support** shows Glassworks at 2/5 and **Guard** shows 4. Read **Tremors 94** on Trade’s Industry page. **A** on **Canvass +1 $14 1 shift** commits immediately. Ordinary receipts add $9, leaving $120. The bell brings three live votes and starts the 28-shift crisis. Read **Time to sign** on the Election tab. **Stand for Lord Provost → Sign** spends $36 and one quarter, leaving $84 and keeping the Seal. Warden shows Glass, Coil and Seal on hand. Its planner says three bells before the last trial. Usurper says five. Switching paths returns to the first provisions page. Scroll down to the road again. The main run checked the unsigned Mount Orra offer without travelling.

**Alternate audience route.** Signing the audience costs one Glass and one quarter. Glassworks support stays at 2/5. Guard rises 4 → 6 and canvass price falls to $11. A separate signature spends the favour and one quarter to bring support to 4/5. The crisis is still dormant. The election signature starts it and leaves $89 and 28 shifts at Shift 49, 3/4. Warden now says **Glass Need 1 Held 0**. This fork stops at the missing provision. It did not shop for replacement Glass or start a trial.

**Warden finish.** On the main route, choose **Read the three paths**. Scroll down to **Road to Mount Orra**, press **A** on **Mount Orra 1 shift** and choose **Set out**. Sign **Save to cartridge** at the summit before choosing **Seal the mountain**. The arrival save is Shift 51, 1/4, with 27 crisis shifts left, $84 and the three tribute goods. **A** on **Seal the mountain** starts the rite immediately. **A** on each tribute spends it immediately. Start, Select and B leave an active trial in place. Give Glass, Coil and Seal in that order.

| Stage | Clock | Resolve |
| --- | ---: | ---: |
| Start the rite | 27 | 8 |
| Give Glass at Trial 1 | 26 | 8 |
| Give Coil at Trial 2 | 25 | 7 |
| Give Seal at Trial 3 | 25 | 5 |

**THE WARDEN** and **Read the last ledger** confirmed the ending at Shift 53, 1/4 with $93 and Resolve 5. The ending has no save command. **Another undertaking → Return to saved shift → Restore the House** restored the pre-rite summit save, including all three goods. A separate cold resume matched it. The main Council route, alternate audience and finish each matched their independent native reproduction. No alternative ending was played in this check.

## Reproduce with the archived inputs

Run from the checkout with Python 3.13.3, PyBoy 2.9.0 and Pillow 13.0.0. The verifier reads the bundled ROM, linked symbols and starter journals. Every replay uses a disposable in-memory SRAM copy. It compares selected native LCD PNG hashes, input schedule digests and the complete resulting SRAM. The coal source and newly signed test saves are generated from the preceding controller routes when needed. No output files are required.

```sh
python3 -B acceptance/undertaking-first-shift/lessons/field-checks/replay.py
```

To select a check, append a route name such as `vesna/control`, `save/title-first-save`, `coal/works` or `council/summit-cold`. See `controller.json` for all names. Its original trace paths are relative identifiers from the run bundle. The two supplementary coal cold checks use the same two-input boot sequence as the recorded rejoined cold check. The works route uses the Shift 13 rejoined journal supplied by its driver. Its original trace's generic source field identifies the earlier coal seed.

The final run verified 41 routes, 2,252 inputs and 182 LCDs. It matched the complete SRAM digest after every route. Browser wrappers, audio, physical hardware and power-loss behaviour lie outside this supplement.

Five routes check instructions added after the first reader trials.

- `abbey/lamp` starts with **Two quiet watches**. After 103 presses the [lamp receipt](abbey-lamp.json) shows **Shaft lamp rail Built** and **Iron shaft grille Blocked**. The battery is unchanged. The check covers the purchase and the exclusion before saving.
- `election/save` starts with the [Shift 32 House](../continuation/checkpoints/51A7-shift-32-three-votes.sav). It saves from the Council and presses B twice to return. After 21 presses the [election run](../continuation/election-save.json) shows the House paid the $18 bond and kept $115.
- `glass/batch` starts with three panes at Shift 20. [Buy one Salt](lcd/batch-bought.png) and [make one Glass](lcd/batch-made.png). The House has $18 and four panes at Shift 20, 3/4.
- `glass/after-local` first [sells two panes](lcd/after-local-sold.png). [Buy one Salt](lcd/after-local-bought.png) and [make one Glass](lcd/after-local-made.png). The [new shift](lcd/after-local-clock.png) starts with $47 and two panes. The extra quarter from the sale means the batch crosses the bell and the House receives $1 in fares.
- `election/keep-save` starts with the same Shift 32 three-vote save. Leave the [summit menu](lcd/keep-save-06-at-the-summit.png) open, choose Seal the mountain and dismiss [Keep your resolve](lcd/keep-save-tip-397.png). Win the trials. The [restore offer](lcd/keep-save-07-return-to-saved-shift.png) names Shift 32. [Restoration](lcd/keep-save-08-before-election-restored.png) returns to the Exchange and the $133 pre-election balance. The battery stays byte-identical to the input.

## Separate repair check

The opening accident stops the lift. The starter drill is healthy. The [good drill](damaged-drill/02-natural-healthy-orders.png) offers no repair. To check the recovery steps on page 16, the tester set only that drill’s HP to zero in a disposable PyBoy session after loading **A spare hand**. The [damaged drill](damaged-drill/03-fixture-damaged-orders.png) offered REPAIR. Accepting the [quote](damaged-drill/04-fixture-repair-quote.png) restored [12/12 HP](damaged-drill/05-fixture-repaired-info.png) and reduced pit cash from $28 to $20. The [test record](damaged-drill/evidence.json) distinguishes this artificial condition from the 41 controller-only routes. The cartridge and the distributed saves were unchanged.
