# ONO-326 blind controller playtests

Two independent playtest agents used the native pad and read the LCD on Build 002 beta, ROM SHA-256 `f1d974e550ac2c4e513154aa173b2fc04576c9f7abf041f03f1c29fdd15da4c8`. They worked from existing saves. The first player aimed to keep a mine working and growing while away, then check and stop its spending. The second aimed to inspect danger, compare permanent protection, and hire and track a patrol.

The beta and Cinder observations below are exploratory evidence. The release replay passed those four recorded controller routes on ROM SHA-256 `07faf1b9efd4c6c9864aa0c93accc648d2909a384999734a2dcd8dee3136249c`. The final pass used the recorded inputs. For a new session with a human player, use [the blind cases](../release/Player-Journeys.html#playtest) and [observer sheet](../journeys/PLAYTEST.md).

## Issues found in the first Build 002 trials

Two more independent test agents received a goal, a starting save and the controller keys. They used only the rendered game screens and pad inputs to find a route. The automated replay then compared the visible screens with the linked game state. The original four routes and the three new recordings passed [232 checks](../qualification/blind.json). The [journey book](../release/Player-Journeys.html) includes the alternative outcomes. These observations come from agents. A human playtest can still reveal a different interpretation.

### Funding the vault before purchase

The player first tried the steward’s **Protection** priority. That offered a gallery project. **Service & patrols → Protection → Permanent works and gear** brought up the two permanent choices. The player read both offers, returned to Mine works, sent $14 of spare cash to the House and then reopened the vault order. The House had $41 to pay $18 for the vault and $12 for the patrol. [Core showed $11 in the House and $14 in the pit](../qualification/lcd/prefund-final.png). This matched the route that attempted the patrol first and encountered a $3 shortfall.

The [controller recording](patrol-prefund.pad) guards both the Protection tab entry and the remembered choice after visiting the transfer screen. The final release uses **Safer mining** for the steward’s priority. **Protection** is the tab that sells patrols and permanent improvements.

### Comparing a loan with the same shifts without it

At the Exchange, the second player scrolled to **Letters of credit**, opened the Debts view, then changed to the Advances tab. The player compared all four $26 notes. Eberl offered $37, Grau $40, Falk $35 and Lutz $38. The goal specified Glassworks, so the player chose Eberl. The file showed one shift left on Shift 25. At Shift 26 Eberl offered a new loan and had granted one leverage.

| House cash | [Signed](loan-offers.pad) | [Cancelled](loan-control.pad) |
| --- | ---: | ---: |
| Before review | $199 | $199 |
| After the decision | $173 | $199 |
| Shift 25 | $212 | $238 |
| Shift 26 | $292 | $281 |
| Change during Shift 26 | +$80 | +$43 |

Both runs started with the same journal. The signature used one extra quarter. Both passed four shift boundaries and incurred the same other costs. [The comparison](../qualification/1440-loans.png) isolates the $37 return and $11 net gain. The script checks balances, claim, maturity and leverage. The primary journey also verifies the repayment in the dispatch log.

The player expected to collect the money manually. The original shift total combined repayment with other activities. The release now explains automatic payment at review and on the signed note. It shows the family, cash credited and gain or loss beside the total change in House cash.

### Fresh controller review

Two new agents used the native LCD and controls on the final wording pass (ROM prefix `1efd22f3`). The lender first looked at the Exchange and freight. They found Letters of credit under Trade, chose Eberl, ran three shifts and then one. They identified $37 back and $11 profit from that last screen. The second player reached the vault review through Service and the Protection tab, cancelled, signed a Yield order, worked a shift and then bought the vault and patrol. That player later mistook the $8 projected shortfall after sending all cash for a current debt. The transfer review showed $14 still in the mine before that proposed withdrawal. This part of the study did not establish the exact payroll reserve by player observation alone.

The release ROM adds handling for the House cash ceiling. [Controller trials](../qualification/repayments.json) repeat the ordinary payment case and test four families, a paid shift, a renewal loss, switching tabs and Back. [Patrol tests](../qualification/patrol.json) check the Protection tab, the cancelled priority and actual payroll reserve. These are emulator observations by agents. The blind cases remain available for human playtests.

## Growth, travel and spending

From Practice 07 Red Abbey, the owner hired a third hand, reviewed the existing $3-per-sack standing coal bid, and signed Standing / Yield for Nine Bells. The review gave a $100 lifetime limit, a $12 House cash reserve, and a $4 estimate for the next job. Hiring cost $3.

The owner set out for Saint Orra and arrived one shift later for no fare. Inez Shaw laid rails during travel. Two further turns at Saint Orra cut a gallery and fitted and staffed a drill. Cumulative work charges were $4, $7 and $19. Coal fell from five to three to one sack before the standing bid bought four sacks for $12. The tracked House charges for hiring, work and coal totaled $34. Crew details quoted $4 per away shift and $12 at the mine with three hands. Read-only replay measurements confirmed the pit paid $4 on each of the three away shifts.

From Saint Orra the owner withdrew both the work order and the coal bid. Each withdrawal was free and took no time. The owner then unstaffed the drills and discharged the crew to bring payroll to zero. The final shift left work spending at $19 and coal spending at $12. The fitted equipment remained in the mine after work stopped.

The owner initially looked under Core → Work → Mine works, which offered a visit, and then opened a filed statement through Holdings. The filing could be a shift old and did not have live work details. Holdings → Nine Bells → Steward → Read work order showed current results. The same holding could be reached from Read dispatches. Work-order Terms showed “1 More below”; reading the full coal warning took seven Down presses in a follow-up check. The tester first tried fewer presses and saw the same screen, then opened a Mine hands note with A.

This run contains **one journey**, Nine Bells to Saint Orra. Advancing shifts in Saint Orra is recorded separately.

## Patrols, permanent works and presence

From the Four Ore Sold checkpoint, the learner followed Service & patrols to the forecast and permanent works. The $16 Wage court and $18 Pay chest vault offered different benefits and shared one irreversible choice. The learner canceled the court preview, built the vault in the local run, and hired a $12 patrol with two checks. Previewing the patrol and reading terms left the balance and coverage unchanged.

In a fresh run the learner opened the city map from Core, examined the Exchange, and chose Set out. Only Set out moved the bookkeeper from Nine Bells to Saint Orra. While away, the Nine Bells forecast directed the owner to visit to hire and omitted patrol coverage. The learner could still build the Wage court remotely. The learner found Nine Bells on the region map, reviewed and confirmed the return journey, and hired from Service → Protection. After a third journey back to Saint Orra, the remote forecast still omitted patrols. The staffed patrol was still on the holding record.

The learner also ran a separate check sequence from the city map without confirming travel. Nine Bells still treated the bookkeeper as present and allowed local patrol hire. One check was consumed by shift 10. By shift 20 the mine was in arrears and the forecast said checks would resume after service. One check remained.

The learner's travel run contains **three journeys**, Saint Orra, Nine Bells, and Saint Orra again. Opening City or Find on map and running office shifts left physical presence unchanged. The local and check sequences contain no journeys.

## Native beta LCD evidence

- [Work-order Terms](beta-lcd/yield-terms.png), [filed statement](beta-lcd/filed-statement.png), [drill fit](beta-lcd/fit-drill.png), and [coal purchase](beta-lcd/automatic-coal.png).
- [Local patrol forecast](beta-lcd/patrol-forecast.png), [remote forecast with the patrol still retained](beta-lcd/active-patrol-remote-details.png), and [paused check in arrears](beta-lcd/check-paused.png).

## Cinder verification

The same controller inputs passed all 119 assertions on both the original beta and Cinder, ROM SHA-256 `1baa275702c6034e477b9cf40ef89480480be8bc0fef09389a4725449a76408d`. Cinder showed the separate coal charge and current away payroll in the first Standing / Yield Terms viewport. Down moved the visible highlight through links. Service & patrols exposed Forecast and patrols on its opening tab. [Cinder Terms](cinder-lcd/yield-terms.png) · [Cinder forecast entry](cinder-lcd/forecast-entry.png)

## Replay

Use the project's PyBoy environment. Pass the linked ROM and keep its matching `.noi` beside it.

```sh
python3 -B acceptance/undertaking-stewards/playtests/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /private/tmp/undertaking-blind-replay
```

Choose a single case with `--route` and the stem of any `.pad` file in this folder. Supply both `--route loan-offers --route loan-control` to run the matched repayment comparison. Supply a new output directory each time. The suite boots the original checkpoint into an in-memory cartridge, sends controller input and reads state at named screen captures. It does not modify the input ROM, symbols, saves or game memory. Each case writes native 160 × 144 LCDs and the run writes observed values, assertion results and input hashes to `report.json`. A failed assertion exits nonzero.

The `.pad` trails use A/B, `u/d/l/r` for directions, `s/e` for Start/Select, `wN` to wait frames, and `@name` to capture and observe a screen. The test evaluates accounting, travel, patrol coverage and work outcomes alongside the LCD evidence. Menu position changes can require a route update.
