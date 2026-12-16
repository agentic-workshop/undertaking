# Lesson route evidence

The routes below were played on candidate `185fe5a6` in PyBoy 2.9.0 with normal pad inputs. The harness read game state with the linked symbols for its assertions. Selected native LCD frames and hashes, route sizes, journal results and SHA-256 values of the original traces are in the [trace summary](trace-summary.json). Its source paths identify files inside the original run bundle. This archive contains the original summaries. The final lesson page also adds a tenth starter, The widow’s claim. Its browser checks cover the starters and save lifecycle.

## The edition in the guide

The final [controller run](whole-route/README.md) starts with an empty battery. It makes the first cut at 11,8 and sells one Ichor before buying Haulage. Skipping the optional Glassworks practice leaves a tutorial flag unset. All 31 Red Abbey screens matched, but the corresponding save differed by six bytes across the two slots. The carried House displayed one additional Quill card at Glassworks. Closing it required one more A press. The later common screens and final summit save matched. The earlier town route below records the original lesson snapshots.

## One deed through the first four chapters

The original run replayed four main chapters and eight inspection or alternative routes with the earlier release’s exact pad schedules. All 422 native LCDs and the sampled gameplay state matched their references. All 12 output journals cold-resumed through **Enter → Resume the House** with the saved clock and deed verified and the SRAM bytes intact. There were nine distinct saves. The drill inspection, initial patent-gate inspection and Red Abbey preview inherited previously signed journals.

| Chapter | Main run | Signed result |
| --- | --- | --- |
| A spare hand | New guided deed. Saw the lift break, signed the Bank Repair Note, fitted the drum and watched the first truck unload six ore for $30 gross. Payroll took $4, the note took $7, and the till reached $61. Drew $37, retained Inez for $8, posted her for $0, then hired a $3 spare hand. | Shift 2, 0/4. House $27, pit $28, ten sacks, one worker posted and one idle. |
| Four ore sold | Carved the east branch and fitted two cuts, lamp, rail and drill for $23. Posted the spare hand. After an unaffordable coal quote, drew pit surplus and signed for four sacks. The bell immediately burned two. Two ore drills sold four ore for $20, paid $3 wages and $5 on the note, and sent $8 to the House. | Shift 4, 0/4. House $31, pit $28, eleven sacks. |
| Back from town | Took the one-shift road to Saint Orra, bought the $2 bakehouse testimony and $18 Haulage I, sold one Ichor to afford one Cinder, then took the one-shift road back. Paid $2 and one Cinder to warm the tally box. Reviewed the $3 debt-books lead. | Shift 7, 1/4. House $39, pit $28, five sacks, two pieces of evidence, Haulage I. |
| A second mine | Bought four sacks, sent $24 to the pit, and fitted the $10 fast cart. Filed a standing bid and worked one paid gang. Inspected the one-shift road to Red Abbey. | Shift 9, 0/4. House $51, pit $28, five sacks and $30 still due on the Repair Note. |

The inspection and alternative runs checked the starting drill and fuel order, a save before the second-drill refill, Inez’s $31 coal-face work order and hand-hewing, the fast cart’s patent lock, the first ferry clue, a cold boiler restart and Red Abbey’s unsigned lease quote. The coal-face branch reached zero sacks and cut one on the next shift after fitting the staffed rig. The cold-boiler branch bought four sacks for $12 and resumed with three after relighting. The Red Abbey preview checked a filled four-sack standing bid at $3 per sack. It did not sign the lease. The main bread route stops at the next testimony quote.

### Reading pace

Separate runs on the same cartridge tested longer waits at the normal CGB rate, 59.7275 frames per second. After closing **News travels by horse**, Inez’s report opened after roughly 11 seconds (651 frames), with the break at field tick 32 and the report at tick 42. After closing **Follow the freight**, the first sale arrived after about 21 seconds (1,258 frames). The field display showed the till fall from $42 to $38 at payroll and then jump to $61 when six ore sold. The top-line ore counter reports ore dug.

One experiment pressed **B** 1.51 seconds after that first sale. The books showed 13 sacks. The same staff and surplus decisions yielded Shift 2, 0/4 with House $27, pit $28 and eleven sacks. The faster archived checkpoint has ten sacks at that clock. Both paths left Inez in charge and one hand idle. In **Fuel locker**, **B** returns to **Crew**, where **Start** opens the save menu. In the open mine, **Start** pauses field time.

| Build timing | End clock | House / pit | Sacks | East drill |
| --- | --- | --- | ---: | --- |
| One second per input on the exact Shift 2 copy | 4, 2/4 | $3 / $44 | 7 | 12/12 HP, two ore cut |
| Two seconds per input on the exact Shift 2 copy | 5, 2/4 | $3 / $82 | 4 | 12/12 HP, four ore cut |
| Five seconds per input with no field pauses | 9, 2/4 | $3 / $89 | 0 | 0/12 HP after an extended look |
| Five seconds per input with field pauses from the early-sale save, then six seconds live | 2, 2/4 | $3 / $29 | 10 | 12/12 HP, two ore cut |

The timed runs checked the value of pausing to read and of using the current pit till, arrears and bunker counts. An open field can advance production, wages, fuel use and attacks, while the paused field, order panels and books stop field time. Signed book actions can still spend quarters and close a shift. These observations are from scripted emulated waits on one deed.

## Take Red Abbey

Both runs started on the exact **A second mine** journal. They bought four sacks at Nine Bells for $12, worked two $18 local jobs and travelled one shift with $75 House cash. A $53 lease left $22 and opened Red Abbey with $28 in its own till, sixteen sacks and a posted drill at column 7, depth 8, with 12/12 HP. After one paid job, the titles listed both mines as open. Red Abbey’s statement recorded three ore, $15 gross and $2 costs. Its first Cinder appeared in the warehouse. Nine Bells’s last signed report was one shift old. The remote work order read its live bunker at one sack.

| Branch | Checked action | Cold-resumed result |
| --- | --- | --- |
| Remote top-up | Bought four sacks remotely for $4 and signed at Red Abbey. The replay recorded 139 inputs and 31 LCDs. | Shift 13, 3/4. House $49, Nine Bells five sacks, Red Abbey fourteen, one Cinder, $10 note balance. Red Abbey’s steward seat stayed vacant. |
| Second steward | Started the branch after the first Cinder report. Retained Otto Dorn for $12 and posted him at Red Abbey for one quarter and $0. This closed the shift. Darkness forecast dropped from 17 to 9 in 64. Nine Bells’s bid filled for $4 and Inez kept her post. The replay recorded 195 inputs and 39 LCDs. | Shift 14, 0/4. House $45, Nine Bells three sacks, Red Abbey twelve, two Cinder, $5 note balance. |

These runs checked the first operating shift, the report delay, the separate bunkers and both signed saves. They did not test an extended second-mine campaign.

## The widow’s claim

All three native runs started from the signed Shift 13, 3/4 Red Abbey refill journal with $49 House cash. The route used **Regional map**, **Right** twice and **Down** once to highlight Saint Orra. **A → Set out** took one shift and arrived at F7 Exchange. From **Deed → Casebook & relics → Petitions → Bread on the Tally**, **Compare the debt books** cost $3 and the final quarter of Shift 14. **Return to the file** showed **Verdict due** at Shift 15 with $66.

| Verdict | Verified receipt | Standing recorded in the transcript |
| --- | --- | --- |
| Demand wages in coin | $5 paid and $61 left. The widow buys bread in her own name. | Pit Union 58 → 65. Eberl 50 → 46. |
| Guarantee the bakehouse | $3 paid and $63 left. The baker returns the boots and changes the price at week’s end. | Eberl 50 → 56. Pit Union 58 → 55. |

Both receipts granted **Aster’s Blue Tally**. It could strike up to $20 from city debt. In the original lesson state there was no city debt. Nine Bells paid the last $10 on the separate Repair Note before either verdict. The bakehouse run returned to Nine Bells to verify the current **Due $0** after the dated copy in Saint Orra still showed $10. An independent privilege run took a city loan, used the tally to reduce that balance from $56 to $36 and confirmed the House purse stayed at $109. No new save was signed on these routes. The lesson browser run checked entry, exports and reset against the same Red Abbey starter.

## One more vote

The Council replay generated its Shift 49 journal from an earlier archived battery with ordinary pad actions, then restored it cold. The lesson used 127 inputs and 17 native LCDs. It started with $125, one Seal, two live votes, Glassworks support at 2/5 and Tremors at 94. Canvassing cost $14 and one shift. A parallel $9 receipt left $120. Glassworks rose to 3/5, the Council counted three votes, and the bell brought Tremors to 95 and started the 28-shift countdown. The $36 election quote could be read and cancelled without changing state. Signing at Shift 50, 1/4 left $84 in the House, retained the Seal and opened the road objective. The read-only planner consumed no time. The lesson ended in office without travelling, signing a summit plan or choosing an ending. It never used the save command after entry, and the original starter SRAM was unchanged.

The working standalone Council visit had a static embedding check. The shared lesson page separately cold-resumed its starter in Chromium. The Council route through election was played in PyBoy.

## Glass for White Stair

Preparation replayed the White Stair track and Glass purchase and produced a byte-identical Shift 20 starter. That starter has three panes and $32. Each native fork checked its quote and results, then signed a new save. For the exchange and freight choices, opening and cancelling the quote left the working Realm bytes unchanged. Reopening the signed forks confirmed their saved state.

| Fork | Verified result |
| --- | --- |
| Sell two at the Exchange | Shift 20, 1/4. House $60, one pane left, shelf four, Eberl standing 50. The freight stamp remains available, as do the one-pane Invoice and Club commission. |
| Ship two on Eberl’s Express | Shift 21, 0/4. House $68, one pane left, shelf two, standing 51. The order used the freight stamp, leaving Invoice and Club commission unavailable for this book. The receipt credits $35 after fees. The House increased by $36 because a separate passenger receipt added $1. Demand rose by $2 and later fell to +$1 and +$0. |
| Craft | Bought Salt and fired one Glass batch. Shift 20, 3/4. House $18, four panes, eight Cinder and zero Salt. |

Both sales kept the player in Saint Orra. Patron, oath, leverage and ward support stayed as they had been. The Express changed Eberl’s standing by one point without passing a threshold. The ordinary sponsorship offer was unavailable because this deed held no ward lease during the visit.

## The cavern watch

PyBoy played two starts and two equipment choices. One start restored the Shift 66, 3/4 lesson journal. The other began from the earlier gallery journal and matched the recorded `Pre giant` frame at 18,435 on the illustrated cartridge, with 58 field ticks before the wave. All four runs saw **WAVE 4 / HOSTILES 0** and returned to Nine Bells with the original batteries intact.

The ordinary staffed turret went from 14/14 to 5/14 HP. The $6 repair restored 14/14. The upgraded option used a $4 west cut and $20 Arc Turret, kept the gunner posted and held 20/20 HP through the same wave. The lift held 20/20 in both fights. The replay waited for the defeat animation and checked completed construction, spend, staffing and final HP. It did not check later waves.

## Two quiet watches and A House patent

- **Red Abbey on site.** Miss Cato, the lamp rail and two patrol checks were already active at Shift 16, 2/4. Darkness, Wilds, Politics and Crime initially read zero in 64. The quiet checks at Shifts 19 and 32 consumed both watches. Afterwards the local forecast was **4 / 7 / 0 / 1**. Previewing the $12 renewal showed **2 / 0 / 0 / 0**. Previewing recall showed **7 / 13 / 3 / 7** and zero repair authority, down from three. The route cancelled both quotes and kept Cato. It did not exercise the original appointment and purchases that predate the starter.
- **Red Abbey from town.** A separate restore went to Saint Orra and read **0 / 9 / 1 / 3** at Shift 17. The forecast included the rail and omitted active patrol cover. The actual on-site count remained two.
- **Lamp Round.** Inez served as Master of Works and steward at Nine Bells. The replay paid $15 for Drainage I and $24 for Ventilation I, then equipped the unlocked Lamp Round with the final quarter. Darkness across the three checks was **3 → 1 → 0**. Wilds, Politics and Crime remained **2 / 0 / 2**. The test reached Shift 17 and verified **Set and in service**. It did not move or promote Inez. All three House replays preserved their starter batteries.

These results cover scripted native routes on one cartridge build. Browser tests checked lesson startup and journal behavior. The route runs did not test physical hardware.
