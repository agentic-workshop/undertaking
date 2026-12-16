# Build 002 verification

**Build 002 passed qualification.** All [91 suites](../release/verification.json) passed on cartridge `07faf1b9efd4c6c9864aa0c93accc648d2909a384999734a2dcd8dee3136249c`. The [independent rebuild](../release/build-proof.json) reproduced the ROM, symbols, link report and HTML from a clean source archive. All six incremental edits changed their intended outputs and restoring the inputs restored the original bytes. These results cover the emulator, browser and host. Player 01 has no Build 002 hardware verdict.

[Summary](../release/summary.json) · [Archive checks](kit-qa.json) · [All test records](../release/Undertaking-Build-002-07faf1b9-checks.zip?raw=1) · [Developer kit](../release/Undertaking-Build-002-07faf1b9-developer-tests.zip?raw=1)

## What the player did

[19 journeys](journeys.json) covered 123 milestones, 1,140 controller inputs and 2,001 recorded assertions. The starting positions were a blank cartridge and twelve different practice journals. The 23 power-on sessions include three resumes from in-game saves and a separate no-rail comparison. The scripts started from a copy of the specified journal. They used pad inputs for play. The tests read game state to check results. Broader diagnostic suites also use controlled fixtures.

Each step has a reviewed button sequence, expected screens and authorised orders, plus the expected House receipts, expenses, balance, location and time. The player must reach the named subject. For instance, the west drill must lose its hand while the east drill keeps its hand. A return to a generic crew screen would not prove that. [The itinerary](../journeys/itineraries.tsv) pins specific game outcomes to 49 milestones.

| Question | Evidence from the linked game |
| --- | --- |
| Does the paid note still claim a share? | An [earlier candidate](lcd/before-paid-agreement.png) with ROM prefix `ce602f1e` displayed the deduction rule after payoff. Now the [first sale](lcd/first-truck-bank-deduction.png) explains the $7 bank charge. The [statement](lcd/sale-interval.png) separates costs posted at different times. The [paid note](lcd/clear-the-founding-debt.png) confirms deductions stopped. After a cold restart [another truck](lcd/keep-the-next-truck-sale.png) brought the till to $36 after $4 wages. |
| What does Safer mining change? | Both [one project](lcd/safer-mining-0-quote.png) and [standing](lcd/safer-mining-1-quote.png) name the next job and its price. Cancel returns to the same row. [Service](lcd/service-points-to-patrols-and-works.png) directs the player to the [Protection tab](lcd/service-offers-patrols-and-permanent-works.png) to pay for patrols or permanent improvements. |
| What prevents a Wage court? | The [vault quote](lcd/compare-pay-chest.png) names the alternative lost at this holding. The [patrol refusal](lcd/check-patrol-shortfall.png) leaves $9 in the House. [Sending $14](lcd/protect-next-payroll.png) funds a [fresh review](lcd/recheck-funded-patrol.png). The [forecast](lcd/verify-two-checks.png) then shows two paid checks. All [12 patrol runs](patrol.json) passed, including both permanent choices in each pair. |
| Is another order of actions legitimate? | A new playtest agent transferred the $14 before buying either improvement. [Core](lcd/prefund-final.png) shows the same $11 House and $14 mine. The scripts test the two orders separately. They do not force a real player to use either route. |
| Does a job actually change the world while the player is away? | At [Shift 10](lcd/laid-rails.png) Inez laid rail. She [dug a gallery](lcd/cut-gallery.png) the next shift and [installed a drill](lcd/fit-drill.png) at 13,8 the shift after. [The roster](lcd/three-posted-drills.png) confirms the third post. [The order tests](steward.json) include the linked Build 001 save and a cold reload. |
| What did Eberl actually repay? | The [Shift report](lcd/loan-offers.png) identifies Eberl, $37 repaid and $11 profit. The House gained $80 including other income less expenses. A [matched cancellation](lcd/loan-control.png) independently confirms the remaining $43. The [side-by-side comparison](1440-loans.png) is in the book. |

The [seven independent trails](blind.json) passed 232 checks, including the alternative transfer order, four family offers and the no-loan comparison. See [playtest observations](../playtests/) and the [blind case view](390-case.png). The scripts catch regressions in known routes. Whether a new player understands the next choice still needs observation.

The [four additional family runs](repayments.json) make 884 checks over 243 button inputs. They cover a [four-family order](lcd/four-family-repayments-restored.png), staggered maturities, a paid job and a [loss on a renewal](lcd/renewal-loss-repayment.png). The controller checks read each amount and compare it with the underlying accounts. A later shift must remove the paid entries. Separate [cash-limit cases](lending.json) set a high opening balance before the final bell. With $65,492 before the bell, other transactions leave room for [only $3 from Eberl](lcd/partial-loss.png). The game reports a $23 loss on the $26 loan.

[Five additional browser replays](browser-receipts.json) repeat the four family routes and the complete Safer mining, vault and patrol route. All 41 menu images must match the native cartridge at every RGB555 pixel. These checks add 295 inputs. The tab-return test allows 24 display frames for the Orders tab to finish moving before taking its comparison image.

## What could fail

The [controller proof](model-manifest.json) rejects five altered copies of the new receipts. One replaces loan profit with the entire change in House cash. The others change the patrol cost, alter the button recording or damage one of two LCD captures. The original files remain untouched.

[22 route tests](route-tests.txt), [12 ledger tests](ledger-tests.txt) and [37 transition tests](model-tests.txt) exercise good and bad paths. The native run also attempts an invented choice and an impossible balance. They must fail at the named step with the LCD preserved. The model deliberately changes the selected commodity and the focus after Back. It must reject both changes for the expected reason. A broken replay exits unsuccessfully and records the first failing step.

## How much navigation was exercised

[Controller atlas](../release/Menu-Atlas.html) · [View by goal](atlas-goals.png) · [Coverage by journey](coverage.md) · [Build comparison](comparison.json) · [Proof manifest](model-manifest.json)

| Starting position | Earlier explorer states | Earlier explorer moves | Forms | Contextual explorer states | Contextual explorer moves |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 2,491 | 5,377 | 363 | 812 | 11,130 |
| Civic | 2,938 | 6,552 | 441 | 1,081 | 15,875 |
| Staff | 2,734 | 6,023 | 410 | 959 | 13,420 |

Both explorers ran against Build 002. All six queues closed. Their equivalence rules differ. A totals row across both state columns would double-count related states. Together with thirteen targeted routes and the scripted journeys, the combined model holds 32,240 context records and 59,776 transitions. It checked 21,530 exact destinations and 12,188 matched returns, with 42 reused probes recorded separately.

Of 113 source entries, 89 were expanded and 21 were observed on arrival. Three were declared boundaries. `NONE` is the inactive screen value. `PRIMER` resolves to the manual. Start in a working Hours mine opens the Journal before generic `FIELD_PAUSE` can take control. The [live field trace](field.json) covers the [construction quote](lcd/unsigned-turret-quote.png) and inspection, including returns. See [the field notes](../navigation/observe/field.md).

The signed comparison records 37 failed observations across repeated contexts. These include 20 duplicate actions, 12 ambiguous labels, four Risk detours and one forward cycle. The candidate records zero contract errors. The two models share eight journal identities and have different coverage. The counts describe those samples. The [follow-up replay](plans-orders.json) checked every one of the six projected Plans and Orders warnings in both directions. All 18 arrival tabs hid the reciprocal choice. Back restored the caller in all 12 runs. Ten informational cycles remain visible in the model.

## Browser, timing and hardware limits

The [offline browser replay](browser-player.json) started all 19 journeys on the same ROM. Of 177 decision and milestone comparisons, 174 matched every RGB555 pixel. The remaining three live shaft images allow differences only inside the specified animation regions, with a 640-pixel ceiling. The entire HUD and reticle centre must still match. The [browser certificate](browser-verification.json), [journey book checks](book.json) and [atlas checks](atlas.json) cover desktop and phone layouts and report no network requests or script errors. [The PDF audit](guide-check.json) verified 37 pages, 93 full game screens, five clock crops and 200 internal links.

Across 35 timing scenarios, the maximum measured live tick took 24 display frames. Worst directional response was six frames. Peak sprite use was 34 total and ten on a scanline. The [link report](../release/link.json) records 206 objects, 2,017 cross-bank calls and four free bytes in fixed work RAM. That last figure measures a fixed allocation region. It does not measure stack space. The rebuild recorded nine compiler warnings. The live tick and single-line sprite peaks reached their budgets. Recheck them on future artwork, controller and simulation changes.

## Recheck the distribution

Run `python3 -B acceptance/undertaking-stewards/qualification/check_export.py` to verify the loose files, four ZIP manifests, all recorded suite digests and the links between the evidence, game and developer kit. Add `--portable-results PATH` after running the extracted developer kit with `--browser`. The [recorded comparison](kit-qa.json) matched the full checkout byte for byte on six outputs, including the browser replay and the player book. Timestamps in unit test logs and host peak memory can vary between runs.
