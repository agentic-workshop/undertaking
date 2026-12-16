# Project Ono Sendai feature decomposition

## Build 002 • Steward orders and menu routes

Release `undertaking-002@r4` depends on the shipped Build 001. The [test record](acceptance/undertaking-stewards/README.md) separates Build 001 observations, Build 002 behaviour and design coverage. Review baseline work and controller paths before changing a route. Recheck every affected family after integration.

| Packet | Work | Requires ONO |
| --- | --- | --- |
| [ONO-317](FEATURES/ONO-317-measure-what-a-steward-actually-builds-on-the-signed-cartridge.md) | Measure what a steward actually builds on the signed cartridge | 296 |
| [ONO-318](FEATURES/ONO-318-let-a-steward-maintain-and-extend-a-mine-under-one-signed-limit.md) | Let a steward maintain and extend a mine under one signed limit | 317 |
| [ONO-319](FEATURES/ONO-319-show-the-steward-s-job-destination-cost-and-reason-for-waiting.md) | Show the steward's job, destination, cost, and reason for waiting | 317 |
| [ONO-320](FEATURES/ONO-320-compare-work-orders-across-mines-seeds-and-funding-conditions.md) | Compare work orders across mines, seeds and funding conditions | 318, 319 |
| [ONO-321](FEATURES/ONO-321-record-labelled-menu-transitions-from-the-cartridge.md) | Record labelled menu transitions from the cartridge | 307 |
| [ONO-322](FEATURES/ONO-322-check-the-menu-transition-system-for-detours-and-unsafe-paths.md) | Check the menu transition system for detours and unsafe paths | 307 |
| [ONO-323](FEATURES/ONO-323-draw-a-searchable-controller-map-with-reproducible-paths.md) | Draw a searchable controller map with reproducible paths | 322 |
| [ONO-324](FEATURES/ONO-324-put-patrol-hire-in-reach-and-explain-permanent-choices.md) | Put patrol hire in reach and explain permanent choices | 307 |
| [ONO-325](FEATURES/ONO-325-remove-duplicate-destinations-and-circular-action-paths.md) | Remove duplicate destinations and circular action paths | 322 |
| [ONO-326](FEATURES/ONO-326-play-the-revised-flows-from-a-new-player-s-perspective.md) | Play the revised flows from a new player's perspective | 319, 324, 325 |
| [ONO-328](FEATURES/ONO-328-play-complete-controller-journeys-against-named-player-goals.md) | Replay complete player goals from new deeds and archived journals | 317 |
| [ONO-329](FEATURES/ONO-329-explain-sale-deductions-and-settled-mine-debt.md) | Explain sales, wages and what happens when the opening debt is paid | 317, 328 |
| [ONO-327](FEATURES/ONO-327-qualify-the-steward-and-navigation-candidate-separately-from-build-001.md) | Qualify the steward and navigation candidate separately from Build 001 | 320, 321, 322, 323, 324, 325, 326, 328, 329 |
| [ONO-330](FEATURES/ONO-330-separate-safer-mining-from-patrols-and-permanent-works.md) | Separate safer mining from patrols and permanent works | 319, 324, 328 |
| [ONO-331](FEATURES/ONO-331-identify-automatic-family-payments-in-shift-results.md) | Identify automatic family payments in shift results | 328, 329 |
| [ONO-332](FEATURES/ONO-332-qualify-and-package-the-final-build-002-controller-journeys.md) | Qualify and package the final Build 002 controller journeys | 327, 330, 331 |
| [ONO-333](FEATURES/ONO-333-stage-the-verified-build-002-campaign-for-undertaking-sites.md) | Stage the verified Build 002 campaign for Undertaking Sites | 332 |

## Build 001

The [Build 001 release](acceptance/undertaking-edition/README.md), `undertaking-001@r3`, replaces player layout settings with compositions chosen for each page. The release includes the navigation audit, one Core, contextual map and machine actions, a four-door introduction on the actual city plan, permanent locations for the Well and Central Station, and repeated blind controller tests. It retains the campaign, combat, portraits and journal payload. Qualify the exact release, commit it on the working branch and flash the same bytes on Player 01. The table below the next heading describes the prior release.

| Packet | Work | Requires ONO |
| --- | --- | --- |
| [ONO-291](FEATURES/ONO-291-choose-a-fixed-composition-for-each-menu-and-preserve-working-diagrams.md) | Choose a fixed composition for each menu and preserve working diagrams | 273 |
| [ONO-292](FEATURES/ONO-292-retire-the-layout-selector-and-preserve-old-journals.md) | Retire the layout selector and preserve old journals | 273 |
| [ONO-293](FEATURES/ONO-293-show-the-build-number-on-the-cartridge-title-screen.md) | Show the build number on the cartridge title screen | 273 |
| [ONO-294](FEATURES/ONO-294-play-and-audit-menu-routes-after-automatic-sizing.md) | Play and audit menu routes after automatic sizing | 291, 292, 293 |
| [ONO-295](FEATURES/ONO-295-match-player-controls-and-field-guide-to-the-numbered-cartridge.md) | Match player controls and field guide to the numbered cartridge | 291, 292, 293 |
| [ONO-296](FEATURES/ONO-296-qualify-and-commit-undertaking-build-001.md) | Qualify and commit Undertaking Build 001 | 294, 295, 311 |
| [ONO-297](FEATURES/ONO-297-flash-and-identify-build-001-on-player-01.md) | Flash and identify Build 001 on Player 01 | 296 |
| [ONO-298](FEATURES/ONO-298-trace-the-active-views-and-the-last-change-to-each-surface.md) | Trace the active views and the last change to each surface | 291 |
| [ONO-299](FEATURES/ONO-299-play-the-existing-menus-without-a-route-sheet.md) | Play the existing menus without a route sheet | 291 |
| [ONO-300](FEATURES/ONO-300-define-a-single-controller-and-master-menu-contract.md) | Define a single controller and master menu contract | 298, 299 |
| [ONO-301](FEATURES/ONO-301-keep-the-same-core-tabs-and-destinations-from-every-live-screen.md) | Keep the same Core tabs and destinations from every live screen | 300 |
| [ONO-302](FEATURES/ONO-302-act-on-the-selected-machine-in-either-mine-lens.md) | Act on the selected machine in either mine lens | 300 |
| [ONO-303](FEATURES/ONO-303-turn-every-city-square-into-a-safe-contextual-menu.md) | Turn every city square into a safe contextual menu | 300 |
| [ONO-304](FEATURES/ONO-304-route-regional-selections-by-station-and-landscape.md) | Route regional selections by station and landscape | 300 |
| [ONO-305](FEATURES/ONO-305-bring-the-first-deed-and-loan-into-the-controller-contract.md) | Bring the first deed and loan into the controller contract | 300 |
| [ONO-306](FEATURES/ONO-306-unify-visual-selection-and-navigation-cues-across-old-and-new-menus.md) | Unify visual selection and navigation cues across old and new menus | 300 |
| [ONO-307](FEATURES/ONO-307-restore-the-right-subject-cursor-and-tab-on-every-detour.md) | Restore the right subject cursor and tab on every detour | 300 |
| [ONO-308](FEATURES/ONO-308-unify-names-and-explanatory-copy-with-the-actual-controls.md) | Unify names and explanatory copy with the actual controls | 300 |
| [ONO-309](FEATURES/ONO-309-prove-the-stable-core-and-map-selection-matrix.md) | Prove the stable Core and map selection matrix | 301, 302, 303, 304, 305, 306, 307, 308, 312, 313, 314, 315, 316 |
| [ONO-310](FEATURES/ONO-310-repeat-independent-controller-playtests-and-fix-the-findings.md) | Repeat independent controller playtests and fix the findings | 309 |
| [ONO-311](FEATURES/ONO-311-requalify-the-full-game-and-player-after-changing-routes.md) | Requalify the full game and player after changing routes | 309, 310 |
| [ONO-312](FEATURES/ONO-312-mark-saint-s-well-and-central-station-on-the-saint-orra-map.md) | Mark Saint's Well and Central Station on the Saint Orra map | 300 |
| [ONO-313](FEATURES/ONO-313-use-the-real-city-and-four-landmark-tiles-on-the-first-journey.md) | Use the real city and four landmark tiles on the first journey | 305, 312 |
| [ONO-314](FEATURES/ONO-314-make-the-keeper-at-saint-s-well-guide-the-three-investigations.md) | Make the keeper at Saint's Well guide the three investigations | 312, 303 |
| [ONO-315](FEATURES/ONO-315-make-central-station-the-home-of-rail-management-and-technology.md) | Make Central Station the home of rail management and technology | 312, 303, 304 |
| [ONO-316](FEATURES/ONO-316-bring-inez-and-remaining-special-screens-up-to-the-shared-interaction-standard.md) | Bring Inez and remaining special screens up to the shared interaction standard | 305, 306 |

## Power Menu

The menu release `undertaking-navigation@r4` covers the controller, the information architecture, the three visual settings, the live mine clock and the language of orders and help. The [controller study](acceptance/undertaking-navigation/before/README.md) supplies the original journeys. The [route contract](acceptance/undertaking-navigation/design/README.md) sets their targets. Recheck the same journeys after integration, then qualify the exact local player and cartridge. The second revision includes the requested mine spending decisions, live expense gauge, equipment state and creature cards. The third revision adds two creature studies, native forms, workplace speech, automatic resistance, Discipline ranks and an encounter replay that measures the cost to the drill. The fourth revision carries the same paid hands into away-shift incident checks. Publication and hardware writes are outside this release.

| Packet | Work | Requires ONO |
| --- | --- | --- |
| [ONO-252](FEATURES/ONO-252-trace-four-controller-journeys-before-changing-menus.md) | Trace four controller journeys before changing menus | 250 |
| [ONO-253](FEATURES/ONO-253-set-one-controller-contract-for-all-campaign-menus.md) | Set one controller contract for all campaign menus | 252 |
| [ONO-254](FEATURES/ONO-254-show-elapsed-quarters-in-both-live-mine-lenses.md) | Show elapsed quarters in both live mine lenses | 253 |
| [ONO-255](FEATURES/ONO-255-budget-the-menu-overlay-and-preserve-journal-compatibility.md) | Budget the menu overlay and preserve journal compatibility | 253 |
| [ONO-256](FEATURES/ONO-256-reach-house-holdings-city-and-region-from-core.md) | Reach House Holdings City and Region from Core | 255 |
| [ONO-257](FEATURES/ONO-257-return-one-step-or-hold-b-for-the-last-live-view.md) | Return one step or hold B for the last live view | 255 |
| [ONO-258](FEATURES/ONO-258-connect-the-paused-and-working-pit-to-the-same-menu.md) | Connect the paused and working pit to the same menu | 257 |
| [ONO-259](FEATURES/ONO-259-draw-readable-buttons-with-a-steady-focus-and-scrollbar.md) | Draw readable buttons with a steady focus and scrollbar | 255 |
| [ONO-260](FEATURES/ONO-260-frame-menus-in-half-quarter-and-full-layouts.md) | Frame menus in half quarter and full layouts | 259 |
| [ONO-261](FEATURES/ONO-261-animate-filled-curved-tabs-on-context-changes.md) | Animate filled curved tabs on context changes | 259 |
| [ONO-262](FEATURES/ONO-262-separate-actions-from-information-on-shared-sheets.md) | Separate actions from information on shared sheets | 260, 261 |
| [ONO-263](FEATURES/ONO-263-read-paragraphs-and-follow-inline-definitions-with-the-reticle.md) | Read paragraphs and follow inline definitions with the reticle | 255, 257 |
| [ONO-264](FEATURES/ONO-264-explain-mine-prices-transfers-and-accounts-with-worked-sums.md) | Explain mine prices transfers and accounts with worked sums | 253 |
| [ONO-265](FEATURES/ONO-265-teach-staff-risks-trade-and-time-in-plain-language.md) | Teach staff risks trade and time in plain language | 253 |
| [ONO-266](FEATURES/ONO-266-explain-studies-skills-goods-and-equipment-by-effect.md) | Explain studies skills goods and equipment by effect | 253 |
| [ONO-267](FEATURES/ONO-267-carry-the-reading-controls-through-the-illustrated-codex.md) | Carry the reading controls through the illustrated Codex | 263 |
| [ONO-268](FEATURES/ONO-268-clarify-mine-works-and-give-each-mine-action-one-route.md) | Clarify Mine Works and give each mine action one route | 253 |
| [ONO-269](FEATURES/ONO-269-distinguish-staff-qualifications-from-hiring-and-posting.md) | Distinguish staff qualifications from hiring and posting | 253 |
| [ONO-270](FEATURES/ONO-270-clarify-civic-trade-and-travel-decisions.md) | Clarify civic trade and travel decisions | 253 |
| [ONO-271](FEATURES/ONO-271-audit-navigation-reachability-and-explanatory-copy.md) | Audit navigation reachability and explanatory copy | 256, 258, 262, 263, 264, 265, 266, 267, 268, 269, 270 |
| [ONO-272](FEATURES/ONO-272-repeat-the-four-journeys-on-the-menu-release.md) | Repeat the four journeys on the menu release | 254, 271 |
| [ONO-273](FEATURES/ONO-273-qualify-the-menu-cartridge-and-matching-offline-player.md) | Qualify the menu cartridge and matching offline player | 272, 279, 289 |
| [ONO-274](FEATURES/ONO-274-tie-the-mine-expense-line-to-its-actual-crew-and-debt.md) | Tie the mine expense line to its actual crew and debt | 253 |
| [ONO-275](FEATURES/ONO-275-show-cash-and-the-expense-mark-at-the-edge-of-the-mine.md) | Show cash and the expense mark at the edge of the mine | 254, 274 |
| [ONO-276](FEATURES/ONO-276-warn-before-spending-into-payroll-or-emptying-the-mine.md) | Warn before spending into payroll or emptying the mine | 274, 257 |
| [ONO-277](FEATURES/ONO-277-animate-equipment-hits-and-mark-stopped-plant-in-both-lenses.md) | Animate equipment hits and mark stopped plant in both lenses | 253 |
| [ONO-278](FEATURES/ONO-278-inspect-living-creatures-from-the-field-reticle.md) | Inspect living creatures from the field reticle | 253 |
| [ONO-279](FEATURES/ONO-279-exercise-risk-warnings-creature-cards-and-offline-signals-together.md) | Exercise risk warnings creature cards and offline signals together | 275, 276, 277, 278, 271 |
| [ONO-280](FEATURES/ONO-280-explore-creature-concepts-from-the-old-gods-and-the-well.md) | Explore creature concepts from the Old Gods and the Well | 278 |
| [ONO-281](FEATURES/ONO-281-cut-the-bestiary-into-native-portrait-tiles.md) | Cut the bestiary into native portrait tiles | 280 |
| [ONO-282](FEATURES/ONO-282-rebuild-moving-creatures-at-both-mine-scales.md) | Rebuild moving creatures at both mine scales | 280 |
| [ONO-283](FEATURES/ONO-283-give-intrusions-visible-scale-and-individual-character.md) | Give intrusions visible scale and individual character | 281, 282 |
| [ONO-284](FEATURES/ONO-284-write-and-fit-the-voices-of-assigned-mine-hands.md) | Write and fit the voices of assigned mine hands | 253 |
| [ONO-285](FEATURES/ONO-285-show-anchored-speech-bubbles-in-working-mines.md) | Show anchored speech bubbles in working mines | 284 |
| [ONO-286](FEATURES/ONO-286-make-posted-hands-defend-their-gallery-automatically.md) | Make posted hands defend their gallery automatically | 274, 277 |
| [ONO-287](FEATURES/ONO-287-teach-hands-to-defend-through-house-research.md) | Teach hands to defend through House research | 286 |
| [ONO-288](FEATURES/ONO-288-animate-hands-stepping-away-from-equipment.md) | Animate hands stepping away from equipment | 282, 286 |
| [ONO-289](FEATURES/ONO-289-qualify-the-full-mine-encounter-and-crew-economy.md) | Qualify the full mine encounter and crew economy | 283, 285, 287, 288, 279, 290 |
| [ONO-290](FEATURES/ONO-290-let-posted-hands-protect-the-mine-on-away-shifts.md) | Let posted hands protect the mine on away shifts | 286, 287 |

`mine-v1@r1` is the named cohort for the emulator-qualified mine prototype. Its 11 members are ONO-003 through ONO-011, ONO-013 and ONO-014. The only external prerequisite is the completed screen study [ONO-002](FEATURES/ONO-002-explore-underground-mining-screen-concepts.md). [ONO-012](FEATURES/ONO-012-qualify-the-exact-mine-rom-on-chromatic.md) follows the candidate as a separate physical Chromatic qualification.

## The House of Hours

`undertaking-hours@r6` follows [the signed balance study](acceptance/undertaking-trials/README.md). The baseline review sets the shared constraints. Separate units of work meet at the menu, balance, journey and hardware checks. The final playtest depends on all of them. The [commission](PRD.md#the-house-of-hours) and [architecture](ARCHITECTURE.md#the-house-of-hours) state the intended experience and technical boundaries. The [campaign plan](acceptance/undertaking-hours/PLAN.md) follows each choice through its consequences.

| Packet | Work |
| --- | --- |
| [ONO-170](FEATURES/ONO-170-review-the-signed-campaign-and-commission-the-house-of-hours.md) | Review the signed campaign and commission the House of Hours |
| [ONO-171](FEATURES/ONO-171-link-a-separate-two-megabyte-house-of-hours-edition.md) | Link a separate two-megabyte House of Hours edition |
| [ONO-172](FEATURES/ONO-172-extend-working-memory-without-stealing-the-lens-or-the-stack.md) | Extend working memory without stealing the lens or the stack |
| [ONO-173](FEATURES/ONO-173-store-the-expanded-house-in-two-crash-safe-journals.md) | Store the expanded House in two crash-safe journals |
| [ONO-174](FEATURES/ONO-174-unify-context-tabs-and-vertical-reading-on-the-handheld.md) | Unify context tabs and vertical reading on the handheld |
| [ONO-175](FEATURES/ONO-175-cut-a-seven-good-alphabet-and-a-shared-menu-frame.md) | Cut a seven-good alphabet and a shared menu frame |
| [ONO-176](FEATURES/ONO-176-give-the-house-a-seat-and-a-working-cabinet.md) | Give the House a seat and a working cabinet |
| [ONO-177](FEATURES/ONO-177-recruit-a-deed-specific-company-of-leaders.md) | Recruit a deed-specific company of leaders |
| [ONO-178](FEATURES/ONO-178-earn-experience-and-shape-ranks-and-quirks.md) | Earn experience and shape ranks and quirks |
| [ONO-179](FEATURES/ONO-179-illustrate-the-hiring-hall-and-house-seals.md) | Illustrate the hiring hall and House seals |
| [ONO-180](FEATURES/ONO-180-let-families-and-institutions-remember-the-owner.md) | Let families and institutions remember the owner |
| [ONO-181](FEATURES/ONO-181-count-time-spent-doing-business-in-saint-orra.md) | Count time spent doing business in Saint Orra |
| [ONO-182](FEATURES/ONO-182-trade-into-a-changing-regional-market.md) | Trade into a changing regional market |
| [ONO-183](FEATURES/ONO-183-make-frontage-and-transport-alter-the-industrial-plan.md) | Make frontage and transport alter the industrial plan |
| [ONO-184](FEATURES/ONO-184-commission-living-mine-plans-in-place-of-the-east-order.md) | Commission living mine plans in place of the East order |
| [ONO-185](FEATURES/ONO-185-put-work-crews-on-rigs-and-towers.md) | Put work crews on rigs and towers |
| [ONO-186](FEATURES/ONO-186-fire-the-boilers-with-bought-or-mined-coal.md) | Fire the boilers with bought or mined coal |
| [ONO-187](FEATURES/ONO-187-cut-caverns-aquifers-and-hard-strata-into-the-mountain.md) | Cut caverns, aquifers and hard strata into the mountain |
| [ONO-188](FEATURES/ONO-188-paint-the-deep-rocks-and-light-rare-seams.md) | Paint the deep rocks and light rare seams |
| [ONO-189](FEATURES/ONO-189-face-new-species-and-large-creatures-with-displacement.md) | Face new species and large creatures with displacement |
| [ONO-190](FEATURES/ONO-190-reproduce-missing-equipment-at-high-density.md) | Reproduce missing equipment at high density |
| [ONO-191](FEATURES/ONO-191-make-permanent-machinery-part-of-the-mine-tile-map.md) | Make permanent machinery part of the mine tile map |
| [ONO-192](FEATURES/ONO-192-animate-miners-and-oversize-bodies-within-scanline-limits.md) | Animate miners and oversize bodies within scanline limits |
| [ONO-193](FEATURES/ONO-193-keep-a-casebook-of-interlocking-frontier-histories.md) | Keep a casebook of interlocking frontier histories |
| [ONO-194](FEATURES/ONO-194-give-the-bell-its-witnesses-and-lost-hours.md) | Give the Bell its witnesses and lost hours |
| [ONO-195](FEATURES/ONO-195-give-the-hollow-stag-its-disputed-crossings.md) | Give the Hollow Stag its disputed crossings |
| [ONO-196](FEATURES/ONO-196-give-the-moth-queen-her-exchanged-lives.md) | Give the Moth Queen her exchanged lives |
| [ONO-197](FEATURES/ONO-197-bind-the-families-by-competing-civic-petitions.md) | Bind the families by competing civic petitions |
| [ONO-198](FEATURES/ONO-198-award-heirlooms-and-advance-the-summit-through-story.md) | Award heirlooms and advance the summit through story |
| [ONO-199](FEATURES/ONO-199-score-the-house-city-crises-and-three-old-gods.md) | Score the House, city, crises and three Old Gods |
| [ONO-200](FEATURES/ONO-200-teach-the-new-game-through-the-codex-and-first-shift.md) | Teach the new game through the Codex and first shift |
| [ONO-201](FEATURES/ONO-201-give-the-expanded-cartridge-its-own-offline-player.md) | Give the expanded cartridge its own offline player |
| [ONO-202](FEATURES/ONO-202-show-the-cost-and-outcome-before-the-owner-commits.md) | Show the cost and outcome before the owner commits |
| [ONO-203](FEATURES/ONO-203-balance-opportunities-across-the-map-and-through-time.md) | Balance opportunities across the map and through time |
| [ONO-204](FEATURES/ONO-204-play-a-dynasty-through-crises-and-all-four-outcomes.md) | Play a dynasty through crises and all four outcomes |
| [ONO-205](FEATURES/ONO-205-audit-hardware-budgets-art-audio-and-visible-machine-limits.md) | Audit hardware budgets, art, audio and visible machine limits |
| [ONO-206](FEATURES/ONO-206-deliver-a-reproducible-house-of-hours-playtest.md) | Deliver a reproducible House of Hours playtest |

### Character and security sheets

The second revision includes the following linked work.

| Packet | Work |
| --- | --- |
| [ONO-207](FEATURES/ONO-207-give-every-managed-asset-a-comparable-character-sheet.md) | Give every managed asset a comparable character sheet |
| [ONO-208](FEATURES/ONO-208-make-four-types-of-danger-forecast-the-actual-incident.md) | Make four types of danger forecast the actual incident |
| [ONO-209](FEATURES/ONO-209-keep-staff-loyal-and-resist-corruption.md) | Keep staff loyal and resist corruption |
| [ONO-210](FEATURES/ONO-210-invest-in-lasting-defences-for-every-holding.md) | Invest in lasting defences for every holding |
| [ONO-211](FEATURES/ONO-211-prove-the-register-against-actual-service-and-survival.md) | Prove the register against actual service and survival |

### Shared research and tactical choices

The third revision connects research, equipment and contextual reading to the campaign and makes all combined checks prerequisites of delivery.

| Packet | Work |
| --- | --- |
| [ONO-212](FEATURES/ONO-212-unify-twenty-four-disciplines-under-one-house-patent-book.md) | Unify twenty-four disciplines under one House patent book |
| [ONO-213](FEATURES/ONO-213-apply-engineering-patents-on-the-live-mine-clock.md) | Apply engineering patents on the live mine clock |
| [ONO-214](FEATURES/ONO-214-read-plan-and-buy-research-in-six-branches.md) | Read, plan and buy research in six branches |
| [ONO-215](FEATURES/ONO-215-equip-complementary-field-and-office-skills.md) | Equip complementary field and office skills |
| [ONO-216](FEATURES/ONO-216-fit-a-special-purpose-to-a-working-holding.md) | Fit a special purpose to a working holding |
| [ONO-217](FEATURES/ONO-217-prove-a-complete-tactical-combination-on-each-branch.md) | Prove a complete tactical combination on each branch |
| [ONO-218](FEATURES/ONO-218-open-the-exact-codex-entry-beside-each-stat.md) | Open the exact Codex entry beside each stat |
| [ONO-219](FEATURES/ONO-219-verify-information-and-back-navigation-from-every-sheet.md) | Verify information and back navigation from every sheet |
| [ONO-220](FEATURES/ONO-220-make-the-field-panel-a-route-into-the-same-registers.md) | Make the field panel a route into the same registers |
| [ONO-221](FEATURES/ONO-221-write-and-validate-the-case-graph-across-all-four-cycles.md) | Write and validate the case graph across all four cycles |
| [ONO-222](FEATURES/ONO-222-follow-public-and-private-testimony-to-the-summit.md) | Follow public and private testimony to the summit |
| [ONO-223](FEATURES/ONO-223-test-work-orders-against-difficult-actual-geology.md) | Test work orders against difficult actual geology |
| [ONO-224](FEATURES/ONO-224-verify-paid-labour-and-fuel-by-both-clocks.md) | Verify paid labour and fuel by both clocks |
| [ONO-225](FEATURES/ONO-225-prove-simultaneous-dense-placements-giant-motion-and-staff.md) | Prove simultaneous dense placements, giant motion and staff |
| [ONO-226](FEATURES/ONO-226-exercise-all-three-journal-generations-before-a-new-save.md) | Exercise all three journal generations before a new save |
| [ONO-227](FEATURES/ONO-227-compare-signed-transactions-across-time-boundaries.md) | Compare signed transactions across time boundaries |
| [ONO-228](FEATURES/ONO-228-rehearse-a-new-owner-s-first-hour-and-recovery.md) | Rehearse a new owner's first hour and recovery |
| [ONO-229](FEATURES/ONO-229-check-long-run-economic-stability-across-professions.md) | Check long-run economic stability across professions |
| [ONO-230](FEATURES/ONO-230-make-the-edition-inspectable-without-a-development-environment.md) | Make the edition inspectable without a development environment |
| [ONO-231](FEATURES/ONO-231-close-the-loop-on-scope-evidence-and-unresolved-hardware-questions.md) | Close the loop on scope, evidence and unresolved hardware questions |
| [ONO-232](FEATURES/ONO-232-authorise-coal-deliveries-at-a-price-ceiling.md) | Authorise coal deliveries at a price ceiling |
| [ONO-233](FEATURES/ONO-233-give-long-study-a-return-in-service-and-capital.md) | Give long study a return in service and capital |
| [ONO-234](FEATURES/ONO-234-keep-the-signed-receipt-at-the-last-bell.md) | Keep the signed receipt at the last bell |
| [ONO-235](FEATURES/ONO-235-hear-eight-appeals-at-the-gaols-and-on-mount-orra.md) | Hear eight appeals at the gaols and on Mount Orra |
| [ONO-236](FEATURES/ONO-236-let-a-veteran-acquire-a-second-disposition-through-service.md) | Let a veteran acquire a second disposition through service |
| [ONO-237](FEATURES/ONO-237-bind-two-house-offices-to-a-public-article.md) | Bind two House offices to a public article |
| [ONO-238](FEATURES/ONO-238-trace-a-veteran-and-two-offices-across-a-full-career.md) | Trace a veteran and two offices across a full career |

The [operating study](acceptance/undertaking-hours/balance/) and matched late signatures exposed three more decisions. Revision 4 adds an optional coal bid, a reason to invest in Banking and Recruiting, and a record of the last transaction. All three are required for the local kit. Revision 5 links an optional court of appeal to each institution. Earlier rulings follow their witnesses to prison or to the survey house on Mount Orra. Revision 6 follows a veteran across two appointments and asks what the House will stand for when two of its officers act together.

### The playable journal

`undertaking-journal@r1` follows the 69 cartridge packets in `undertaking-hours@r6`. A tester can try the choice that led to a recorded screen, change the order and carry a different result into the next shift. The follow-up uses the same cartridge. The first kit remains available for comparison.

| Packet | Work | Test |
| --- | --- | --- |
| [ONO-239](FEATURES/ONO-239-keep-touch-controls-aligned-inside-a-saved-visit.md) | Correct single taps in embedded visits | Open and close the save book, export a copy and retain two-button play |
| [ONO-240](FEATURES/ONO-240-let-a-tester-play-from-any-recorded-screen.md) | Recreate a chosen screen from its journal and controller history | Match all 1,017 displays, stop before the next choice and give the player control |
| [ONO-241](FEATURES/ONO-241-verify-and-bind-the-playable-journal-to-the-offline-kit.md) | Combine the campaign, field book and journal | Rebuild and test the extracted kit, including an alternate receipt read back in a second emulator |

### Your First Shift

Start the player's guide on the road to Saint Orra. Give the exhaustive material its own volume. Keep the traveller's cartridge and the subsequent illustrated edition identifiable by their individual hashes.

| Packet | Work | Test |
| --- | --- | --- |
| [ONO-242](FEATURES/ONO-242-keep-every-hiring-portrait-whole.md) | Complete faces with a stable identity | Inspect 49 printed cards, exercise the native tile banks and compare the original seven and seal |
| [ONO-243](FEATURES/ONO-243-teach-the-campaign-through-a-first-shift.md) | Write the progressive guide and move the detailed reference to the Playthrough Atlas | Replay the lessons and commission repeated fresh reads of every chapter, then check both complete PDFs |
| [ONO-244](FEATURES/ONO-244-qualify-the-illustrated-playtest.md) | Check the new cartridge, its visits and saves | Link from source, verify both cores, timing and player handovers, then check the extracted kit |
| [ONO-245](FEATURES/ONO-245-start-player-01-on-a-clean-house-of-hours-cartridge.md) | Deliver the earlier qualified release on Player 01 | Verify the original write receipt and record the separate Cart Clinic confirmation |

### Clock Edition

`undertaking-clock@r1` covers ONO-246 through ONO-250. The first four tasks run independently. ONO-250 combines their tests, playthroughs and teaching examples. `undertaking-portrait-player01@r1` records the preceding device operation separately. [Release and review](acceptance/undertaking-shift-clock/README.md)

| Packet | Work | Test |
| --- | --- | --- |
| [ONO-246](FEATURES/ONO-246-carry-the-shift-dial-through-the-house.md) | Visible shift clock | Check the quarter, date, placement and two pit lenses. |
| [ONO-247](FEATURES/ONO-247-repaint-the-founding-cast-and-the-well.md) | Founding portraits and the Well | Compare whole portraits, masks, animation and every returned hire. |
| [ONO-248](FEATURES/ONO-248-make-actions-and-consequences-easier-to-read.md) | Decision screens | Check quotes, direct actions, back navigation, odds and deadlines. |
| [ONO-249](FEATURES/ONO-249-explain-the-cash-that-changes-at-the-bell.md) | Cash at the bell | Reconcile the first sale, transfer, bid and later receipt. |
| [ONO-250](FEATURES/ONO-250-verify-and-deliver-the-clock-edition.md) | Clock Edition playtest | Verify all four changes together, bind the books and deliver the offline kit. |
| [ONO-251](FEATURES/ONO-251-reflash-the-illustrated-roster-on-player-01.md) | Player 01 portrait write | Record the earlier 185fe5a6 write separately from the Clock Edition. |

## Balance trials

`undertaking-trials@r1` starts from the signed Pit Books commit `3306184`. JC requested the trials on 14 December. Test each change on its own before combining them. The reference campaign and main branch stay in place. [Playtest terms](PRD.md#balance-trials) · [Results](acceptance/undertaking-trials/README.md) · [Try paired shifts](acceptance/undertaking-trials/release/Saved-shifts.html)

| Packet | Work |
| --- | --- |
| [ONO-158](FEATURES/ONO-158-set-up-the-balance-trials-on-the-signed-branch.md) | Set up the balance trials on the signed branch |
| [ONO-159](FEATURES/ONO-159-settle-exchange-lots-against-shelf-demand.md) | Settle Exchange lots against shelf demand |
| [ONO-160](FEATURES/ONO-160-price-large-idle-holdings-in-saint-orra.md) | Price large idle holdings in Saint Orra |
| [ONO-161](FEATURES/ONO-161-make-repeated-chapel-visits-cost-more-tonic.md) | Make repeated Chapel visits cost more Tonic |
| [ONO-162](FEATURES/ONO-162-extend-mature-seams-after-the-first-sale.md) | Extend mature seams after the first sale |
| [ONO-163](FEATURES/ONO-163-authorise-one-eastern-gallery-for-a-steward.md) | Authorise one eastern gallery for a steward |
| [ONO-164](FEATURES/ONO-164-keep-trial-charters-and-existing-journals-separate.md) | Keep trial charters and existing journals separate |
| [ONO-165](FEATURES/ONO-165-compare-two-mines-with-industry-and-officer-orders.md) | Compare two mines with industry and officer orders |
| [ONO-166](FEATURES/ONO-166-measure-ordinary-victories-and-city-ownership-separately.md) | Measure ordinary victories and city ownership separately |
| [ONO-167](FEATURES/ONO-167-choose-and-review-the-trial-rules-on-the-cartridge.md) | Choose and review the trial rules on the cartridge |
| [ONO-168](FEATURES/ONO-168-play-the-trials-on-the-handheld-emulator-and-offline-player.md) | Play the trials on the handheld emulator and offline player |
| [ONO-169](FEATURES/ONO-169-qualify-the-combined-balance-trial-and-its-controls.md) | Qualify the combined balance trial and its controls |

## Reading the pit books

`undertaking-pit-books@r4` addresses the drop in the apparent Ichor count after running shifts. Keep the [Surveyors rules](PRD.md#reading-the-pit-books) and check both reads on the same deed. [Playtest 6de07564](acceptance/undertaking-pit-books/release/README.md) · [Ichor walkthrough](acceptance/undertaking-pit-books/film/Ichor.mp4)

| Packet | Work |
| --- | --- |
| [ONO-149](FEATURES/ONO-149-tell-drilled-reserves-from-goods-in-the-warehouse.md) | Show reserves, delivered goods and the pit till separately. |
| [ONO-150](FEATURES/ONO-150-follow-ore-and-cargo-through-one-and-three-shifts.md) | Replay the decline in reserves and the arrival of trade goods. |
| [ONO-151](FEATURES/ONO-151-qualify-the-clarified-pit-books-on-the-cartridge.md) | Check the native image, browser player and returning journals. |
| [ONO-154](FEATURES/ONO-154-keep-the-pit-readout-in-its-two-page-banks.md) | Remove unused copies of the readout from other ROM banks. |
| [ONO-155](FEATURES/ONO-155-show-the-whole-shift-order-on-the-pit-receipt.md) | Compare local sales with the change in stored goods over the entire order. |
| [ONO-157](FEATURES/ONO-157-watch-the-fate-of-the-ichor-at-nine-bells.md) | Show the real cartridge screens for extraction, storage and a working Tonic order. |

## Two mines and the price of Saint Orra

`undertaking-economy@r4` follows the owner's report that two working mines can finance a city takeover. The reference is the [Surveyors cartridge](acceptance/undertaking-survey/README.md) (`ce9aaf07`). Record the opening and the time spent running each mine before proposing changes to extraction or delegated orders. Keep experimental rules on the host during this study. [Findings](acceptance/undertaking-balance/README.md) · [Interactive accounts](acceptance/undertaking-balance/book/Accounts.html)

| Packet | Question |
| --- | --- |
| [ONO-141](FEATURES/ONO-141-follow-two-mines-from-a-fresh-deed-to-the-council.md) | What does a House actually pay from its first accident through the election? |
| [ONO-142](FEATURES/ONO-142-measure-mine-lifetimes-and-officer-interventions.md) | When does a working mine stop shipping, and what can its officer prevent? |
| [ONO-143](FEATURES/ONO-143-compare-mining-income-with-rival-investments.md) | How do a second pit, industry, town property and rail compare with waiting? |
| [ONO-144](FEATURES/ONO-144-price-the-path-from-two-leases-to-political-office.md) | What can money buy in Saint Orra and what still stands in the way of office? |
| [ONO-145](FEATURES/ONO-145-trial-longer-seams-and-bounded-officer-orders.md) | Which change gives a steward more time between decisions while keeping the owner in charge? |
| [ONO-146](FEATURES/ONO-146-audit-working-capital-and-trade-after-the-accident.md) | Which loans, wages and trades change the cost of expansion? |
| [ONO-147](FEATURES/ONO-147-reconcile-the-local-and-archived-surveyors-builds.md) | Do the local and archived builds play the same route? |
| [ONO-148](FEATURES/ONO-148-open-the-two-mine-accounts-for-inspection.md) | Can a player inspect and repeat the result? |
| [ONO-152](FEATURES/ONO-152-measure-the-cost-of-delaying-the-reckoning.md) | What does it cost to keep buying streets after the Sleeper wakes? |
| [ONO-153](FEATURES/ONO-153-price-a-large-sale-against-actual-demand.md) | How should a large delivery affect the next bid? |
| [ONO-156](FEATURES/ONO-156-trace-the-cost-of-a-standing-order-at-physic-row.md) | How much Ichor does an automated Tonic workshop use and how much attention does it save? |

## Surveyors balance trial

The native game remains fixed at ce9aaf07. Compare two investments under the cartridge rules and look for a dominant strategy across deeds.

| Packet | Work |
| --- | --- |
| ONO-138 | Compare an express with the cheaper junction on every deed |
| ONO-139 | Test the cost of reaching a distant address in every town |
| ONO-140 | Open the two survey trials to comparison across all deeds |

## The Surveyors

Survey the next line or lease before making a commitment. ONO-130 through ONO-135 share the existing version 5 journal. ONO-135 assembles and checks the cohort. ONO-136 and ONO-137 document the ordinary and largest network trials on that cartridge.

| Packet | Work |
| --- | --- |
| ONO-130 | Find the cheapest rail connection and shortest itinerary |
| ONO-131 | Compare railway petitions and follow every leg |
| ONO-132 | Trace a buildable approach to a distant block |
| ONO-133 | Play a branch connection and compare a diversion |
| ONO-134 | Survey and extend a neighbourhood at street level |
| ONO-135 | Qualify the Surveyors and earlier journals |
| ONO-136 | Ride the line and walk Harrow Avenue |
| ONO-137 | Test the largest unsent petition |

## The Sixth Bell

The next cartridge trial connects ward politics to track investment. ONO-124 through ONO-129 share the existing version 5 journal. ONO-129 assembles and checks the cohort after the other tracks meet.

| Packet | Work |
| --- | --- |
| ONO-124 | Settle one family tender per ward each sixth bell |
| ONO-125 | Engrave the station at the sixth bell |
| ONO-126 | Book family freight from the Exchange and railway |
| ONO-127 | Explain family rail orders and rival support in the Codex |
| ONO-128 | Play the same shipment for profit and political support |
| ONO-129 | Qualify the Sixth Bell cartridge and returning Houses |

## Exchange and district controls

The [Reach controller trial](acceptance/undertaking-reach/balance/README.md) measured 61 inputs to clear a surplus and found that further taps could follow another economic order. The same playtest exposed a restart and two district recovery problems. These follow-up packets use the version 5 journal and a saved railway business on shift 64.

| Packet | Work |
| --- | --- |
| ONO-118 | Settle a quoted Exchange lot in one order |
| ONO-119 | Choose a quantity, show the result and stop repeated A from crossing an error |
| ONO-120 | Explain ward bids, political costs and recovery |
| ONO-121 | Preserve the tutorial preference on restart |
| ONO-122 | Review the changes end to end on cartridge and the shared player |
| ONO-123 | Offer optional visits to real signed shifts, isolated from ordinary saves |

## Saint Orra and the Reach

On 13 December 2026 JC requested a procedural city, visible neighbourhood control, a scrollable region, player-built railways and contextual lessons. The [Reach cartridge](acceptance/undertaking-reach/README.md) builds on the illustrated Codex. The [design](PRD.md#saint-orra-and-the-reach) and [memory plan](ARCHITECTURE.md#street-and-railway-surveys) keep both editions compatible on import.

| Packet | Work |
| --- | --- |
| [ONO-108](FEATURES/ONO-108-survey-the-extended-reach-and-preserve-old-deeds.md) | Survey the extended Reach and preserve old deeds. |
| [ONO-109](FEATURES/ONO-109-shape-saint-orra-by-deed-and-district.md) | Shape Saint Orra by deed and district. |
| [ONO-110](FEATURES/ONO-110-engrave-streets-and-contiguous-house-influence.md) | Engrave streets and contiguous House influence. |
| [ONO-111](FEATURES/ONO-111-commission-railways-across-the-reach.md) | Commission railways across the Reach. |
| [ONO-112](FEATURES/ONO-112-draw-the-scrolling-hex-railway-atlas.md) | Draw the scrolling hex railway atlas. |
| [ONO-113](FEATURES/ONO-113-guide-the-first-deed-through-play.md) | Guide the first deed through play. |
| [ONO-114](FEATURES/ONO-114-extend-controller-replays-for-the-reach.md) | Extend controller replays for the Reach. |
| [ONO-115](FEATURES/ONO-115-open-the-countryside-to-new-enterprises.md) | Open the countryside to new enterprises. |
| [ONO-116](FEATURES/ONO-116-teach-the-city-and-railways-in-the-house-books.md) | Teach the city and railways in the House books. |
| [ONO-117](FEATURES/ONO-117-qualify-the-reach-on-cartridge-and-in-the-player.md) | Qualify the Reach on cartridge and in the player. |

## The House campaign

[`undertaking-campaign@d000a433`](acceptance/undertaking-campaign/ONO-057.json) extends ONO-056. JC requested a parallel campaign build on 12 December 2026. ONO-057 reviews 34 parallel packets, integrates the changes and qualifies one ROM plus a temporary-bookmark variant. The review includes the new opening, paged books, credit checks and machine sockets. The original cartridge, the first-journey playtest and the hosted observer keep their own build identities. [Campaign gate](gates/UNDERTAKING-CAMPAIGN.md) · [How to play](mine/campaign/README.md)

| Packet | Work |
| --- | --- |
| [ONO-058](FEATURES/ONO-058-meet-officers-in-hand-drawn-animated-portraits.md) | Draw six animated faces and map the roster to them. |
| [ONO-059](FEATURES/ONO-059-run-the-campaign-cartridge-in-the-offline-player.md) | Embed the same cartridge in an offline player with a journal round trip. |
| [ONO-060](FEATURES/ONO-060-audit-campaign-compatibility-with-the-supplied-codex-cartridge.md) | Check the supplied Codex cartridge assumptions, boot and memory banks. |
| [ONO-061](FEATURES/ONO-061-playtest-the-house-from-the-pad-and-catalogue-regressions.md) | Find and replay defects through normal pad input. |
| [ONO-062](FEATURES/ONO-062-exercise-the-campaign-cameras-in-motion.md) | Compare 1× and 3× motion and state at matched ticks. |
| [ONO-063](FEATURES/ONO-063-discover-the-territory-beyond-the-leases.md) | Author and play nine linked inquiries across 27 wild locations. |
| [ONO-064](FEATURES/ONO-064-reduce-detailed-camera-latency-during-a-shift.md) | Profile the heaviest detailed pans and measure safe improvements. |
| [ONO-065](FEATURES/ONO-065-score-the-frontier-and-the-awakening-on-the-chromatic.md) | Compose and measure a native score, effects and mute control. |
| [ONO-066](FEATURES/ONO-066-measure-agency-and-solvency-across-economic-strategies.md) | Compare career choices and solvency over seeds. |
| [ONO-067](FEATURES/ONO-067-keep-three-mature-mines-in-the-cartridge-journal.md) | Keep three mature mines in the cartridge journal. |
| [ONO-068](FEATURES/ONO-068-play-a-working-mine-down-to-bedrock.md) | Play a working mine down to bedrock. |
| [ONO-069](FEATURES/ONO-069-show-the-playtests-in-an-offline-screenshot-album.md) | Show the playtests in an offline screenshot album. |
| [ONO-070](FEATURES/ONO-070-let-the-sleeper-collect-on-the-decisions-of-the-house.md) | Let the Sleeper collect on the decisions of the House. |
| [ONO-071](FEATURES/ONO-071-keep-mine-objects-at-full-scale-in-the-detailed-view.md) | Keep mine objects at full scale in the detailed view. |
| [ONO-072](FEATURES/ONO-072-give-the-three-mine-districts-different-light.md) | Give the three mine districts different light. |
| [ONO-073](FEATURES/ONO-073-operate-an-automated-ward-from-the-house.md) | Operate an automated ward from the House. |
| [ONO-074](FEATURES/ONO-074-play-the-working-shaft-on-a-second-cgb-core.md) | Play the working shaft on a second CGB core. |
| [ONO-075](FEATURES/ONO-075-teach-the-return-to-the-house-at-the-broken-lift.md) | Teach the return to the House at the broken lift. |
| [ONO-076](FEATURES/ONO-076-enforce-a-repeat-theft-and-contest-the-writ.md) | Enforce a repeat theft and contest the writ. |
| [ONO-077](FEATURES/ONO-077-watch-the-deep-shift-run-at-full-scale.md) | Watch the deep shift run at full scale. |
| [ONO-078](FEATURES/ONO-078-balance-away-shifts-against-shifts-at-the-pit.md) | Balance away shifts against shifts at the pit. |
| [ONO-079](FEATURES/ONO-079-keep-the-shaft-visible-while-loaded-freight-moves.md) | Keep the shaft visible while loaded freight moves. |
| [ONO-080](FEATURES/ONO-080-preserve-the-previous-journal-on-a-missed-write.md) | Preserve the previous journal on a missed write. |
| [ONO-081](FEATURES/ONO-081-mark-long-journeys-and-changes-of-scale-in-the-world.md) | Mark long journeys and changes of scale in the world. |
| [ONO-082](FEATURES/ONO-082-switch-mine-scale-with-the-two-face-buttons.md) | Switch mine scale with the two face buttons. |
| [ONO-098](FEATURES/ONO-098-price-repeat-lending-from-the-last-signed-accounts.md) | Price repeat lending from the last signed accounts. |
| [ONO-099](FEATURES/ONO-099-show-the-true-cost-and-return-to-the-corrected-order.md) | Show the true cost and return to the corrected order. |
| [ONO-100](FEATURES/ONO-100-carry-a-signed-campaign-between-playtest-builds.md) | Carry a signed campaign between playtest builds. |
| [ONO-101](FEATURES/ONO-101-let-the-first-shift-run-before-the-drum-bursts.md) | Let the first shift run before the drum bursts. |
| [ONO-102](FEATURES/ONO-102-turn-the-pages-of-the-house-ledgers.md) | Turn the pages of the House ledgers. |
| [ONO-103](FEATURES/ONO-103-define-the-goods-and-the-currencies-of-power.md) | Define the goods and the currencies of power. |
| [ONO-104](FEATURES/ONO-104-trace-the-seven-goods-through-a-living-machine.md) | Trace the seven goods through a living machine. |
| [ONO-105](FEATURES/ONO-105-install-working-upgrades-in-refinery-and-factory-sockets.md) | Install working upgrades in refinery and factory sockets. |
| [ONO-106](FEATURES/ONO-106-play-the-workshop-and-credit-changes-to-the-end.md) | Play the workshop and credit changes to the end. |
| [ONO-057](FEATURES/ONO-057-carry-the-house-from-the-first-lease-to-the-sleeper.md) | Integrate the three operating pits, regional chart, growing city, credit, staged mail, politics, endgame, save format and both native mine lenses. |

## Illustrated field Codex

**Built for JC’s cartridge playtest on 12 December 2026.** The [brief and native layout studies](references/undertaking/codex/README.md) set out one linkable reference for the title, mine and House. Keep the playtest ROM available while the reader changes. [ONO-096](FEATURES/ONO-096-qualify-and-package-the-illustrated-codex.md) integrates ONO-083 through ONO-095 on top of the qualified campaign. The [Codex gate](gates/UNDERTAKING-CODEX.md) separates the cartridge and offline tests from a later hardware observation, ONO-097.

The catalogue, pad model, typography, mine specimens and House illustrations proceeded in parallel. Four subject collections feed the compiler. The real pad replay validates the linked reader from all three entrances. The [catalogue](mine/campaign/codex/catalogue/README.md) explains how to add a subject, change a rule or link a new article.

| Packet | Deliverable | Depends on |
| --- | --- | --- |
| [ONO-083](FEATURES/ONO-083-index-the-codex-by-subject-and-by-name.md) | Index the Codex by subject and by name. | ONO-036, ONO-056 |
| [ONO-084](FEATURES/ONO-084-navigate-articles-and-return-to-the-selected-line.md) | Navigate articles and return to the selected line. | ONO-036 |
| [ONO-085](FEATURES/ONO-085-set-a-consistent-illustrated-page-at-native-size.md) | Set a consistent illustrated page at native size. | ONO-036, ONO-056 |
| [ONO-086](FEATURES/ONO-086-show-working-mine-sprites-beside-their-explanations.md) | Show working mine sprites beside their explanations. | ONO-036 |
| [ONO-087](FEATURES/ONO-087-reuse-house-portraits-and-chapter-illustrations.md) | Reuse House portraits and chapter illustrations. | ONO-056 |
| [ONO-088](FEATURES/ONO-088-explain-the-gauges-and-troubleshoot-a-working-pit.md) | Explain the gauges and troubleshoot a working pit. | ONO-083 |
| [ONO-089](FEATURES/ONO-089-trace-an-absent-holding-from-order-to-dispatch.md) | Trace an absent holding from order to dispatch. | ONO-083 |
| [ONO-090](FEATURES/ONO-090-connect-credit-and-refining-to-the-city-economy.md) | Connect credit and refining to the city economy. | ONO-083 |
| [ONO-091](FEATURES/ONO-091-reveal-the-mountain-without-spoiling-the-deed.md) | Reveal the mountain without spoiling the deed. | ONO-083 |
| [ONO-092](FEATURES/ONO-092-compile-and-check-the-linked-reference-book.md) | Compile and check the linked reference book. | ONO-083, ONO-085 |
| [ONO-093](FEATURES/ONO-093-draw-the-linked-book-on-the-cartridge.md) | Draw the linked book on the cartridge. | ONO-084, ONO-085, ONO-086, ONO-087, ONO-092 |
| [ONO-094](FEATURES/ONO-094-open-the-same-book-from-the-title-mine-and-house.md) | Open the same book from the title mine and House. | ONO-093 |
| [ONO-095](FEATURES/ONO-095-read-every-article-from-the-game-boy-pad.md) | Read every article from the Game Boy pad. | ONO-088, ONO-089, ONO-090, ONO-091, ONO-094 |
| [ONO-096](FEATURES/ONO-096-qualify-and-package-the-illustrated-codex.md) | Qualify and package the illustrated Codex. | ONO-057, ONO-095 |
| [ONO-097](FEATURES/ONO-097-read-the-codex-on-a-physical-chromatic.md) | Read the Codex on a physical Chromatic. | ONO-096 |

## Campaign on the web

[ONO-107](FEATURES/ONO-107-stage-the-verified-house-campaign-in-the-sites-wrapper.md) stages the reviewed cartridge with the existing offline player inside the Sites wrapper. The choice is explicit. The single-mine build and publication workflow retain their current defaults. This local packaging check depends on ONO-096 and leaves the handheld test independent.

## The first journey to town

[ONO-056](FEATURES/ONO-056-play-the-first-journey-to-town-and-negotiate-a-repair.md) builds on the [mine and zoom work](#undertaking-zoom-build) through ONO-052. Its separate `house` target joins the working lift to a seeded city view, conversations, delayed reports and four financing terms. The creditor collects from the existing truck sales. A later boiler fault tests a first appointment. The [guide](mine/house/README.md) and [receipt](acceptance/undertaking-house/ONO-056.json) cover this playtest. The regular cartridge, hosted player and physical device gate retain their existing release identities.

## Undertaking opening and the living mine

`undertaking-opening@r1` unites three commissioned features. The native reading screen, surface and cave animation, and title have independent packets. The final integration replays them on the same 128 KiB cartridge and verifies the model, handheld budgets, browser play and coverage. [Build scope](dispatch/build-scopes.json)

| Packet | Deliverable |
| --- | --- |
| [ONO-036](FEATURES/ONO-036-read-the-illustrated-mine-codex-across-the-handheld-screen.md) | Full-size reading screen, larger type and restoration of a paused shift |
| [ONO-037](FEATURES/ONO-037-animate-a-graduated-mine-sky-and-visiting-tunnel-wildlife.md) | Graded sky lighting, celestial arcs and transient wildlife following open passages |
| [ONO-038](FEATURES/ONO-038-enter-undertaking-through-a-shaft-built-title-and-two-pad-choices.md) | Shaft-built sign from a screenshot-referenced study, New Game and Read Codex |
| [ONO-039](FEATURES/ONO-039-qualify-the-undertaking-opening-reading-screen-and-living-mine.md) | Reproducible ROM, native and browser playthroughs, state model, timing and code coverage |

[ONO-047](FEATURES/ONO-047-program-the-undertaking-opening-cartridge-in-player-01.md) records the subsequent Player 01 write requested by JC. Its receipt identifies the same ROM as the emulator qualification.

## Field guide and purchasing power

`mine-field-guide@r1` contains ONO-035. The spending lane traces the exact allowance at the selected site. The instrument lane draws eight native gauges. The guide lane adds a paused illustrated reference to Start. Host fixtures, the generated session graph and a pad-only native replay qualify the three together. [Feature contract](FEATURES/ONO-035-explain-purchasing-power-in-the-mine-field-guide-and-brass-gauges.md)

## Enrichment and tactical workings

The adopted cohort is `mine-enrichment@r1`. The five design packets establish the accepted enrichment direction; implementation and exact-ROM qualification remain governed by their individual records. Each lane has a separate critic before implementation and before closure. The [integration gate](gates/MINE-ENRICHMENT.md) ties their outputs to one ROM.

| Lane | Design | Implementation and proof |
| --- | --- | --- |
| Procedural art | ONO-021, visual vocabulary | ONO-022, seeded rock, topsoil, smoke, creature varieties and animation |
| Mineral properties | ONO-023, ore catalogue and frequency | ONO-024, recognition at native scale, rare behavior, inspection and depletion |
| Economy and research | ONO-025, investment paths | ONO-026, visible capabilities, commissioning costs and two viable paths to deeper workings |
| Tactical layout | ONO-027, layout diagrams and occupancy rules | ONO-028, rails through plant and multi-drill freight. ONO-029, raised turrets, moving shots and arcs. ONO-034, free-depth tunnels and a rock buffer on both sides of each two-cell cut |
| Steam plant | ONO-030, boiler siting and threat policy | ONO-031, plant dispatch, readable output, hostile targeting, breakdown and recovery |

Free-row galleries and drill retirement extend this cohort: retirement pays half the actual installation basis after final assigned cart service, preserves rail, lamp and downstream cargo, and cannot duplicate ore or refund. The settlement follows gross sales, research and installed boilers. [Settlement](references/enrichment/settlement.md) · [State model](references/mine-enrichment-state-machine.md)

ONO-032 qualifies the combined ROM on host, native emulator and browser. ONO-033 reflashes that exact cartridge image into Player 01. [Feature packets](FEATURES/) · [Named build](dispatch/build-scopes.json)

## Undertaking zoom build

The `undertaking-zoom@r1` build covers the seven packets below. JC requested their implementation on 2026-12-11. Its two views show the same mine at 1× and 3×. The field guide supplies the common reference for the capacity spike and art studies. The native projection, pad and model, and atlas lanes have separate write scopes. The Undertaking qualification supplies the candidate baseline for integration. [Working plan](references/undertaking/zoom.md) · [Acceptance gate](gates/MINE-ZOOM.md)

| Packet | Deliverable | Depends on |
| --- | --- | --- |
| [ONO-040](FEATURES/ONO-040-prove-native-capacity-for-the-detail-view.md) | Native capacity spike for two-axis streaming, compositing and fallbacks. Record the adoption decision and measured limits. | ONO-035 |
| [ONO-041](FEATURES/ONO-041-design-detailed-mine-art-across-every-family.md) | Art inventory, native studies, pivots and compositing treatments by family. | ONO-035 |
| [ONO-042](FEATURES/ONO-042-stream-the-projected-mine-on-both-native-camera-axes.md) | 24 × 24 px metatile renderer, bounded streaming and scanline-safe object allocation. | ONO-040 |
| [ONO-043](FEATURES/ONO-043-model-zoom-selection-navigation-and-settled-readback.md) | Same-site pad controls, refocus, view-state model and settled telemetry. | ONO-040 |
| [ONO-044](FEATURES/ONO-044-author-and-export-the-detailed-mine-atlas.md) | Complete editable detail atlas and deterministic native export. | ONO-040 and ONO-041 |
| [ONO-045](FEATURES/ONO-045-integrate-both-native-views-with-the-undertaking-cartridge.md) | Combined cartridge with Undertaking entry and reading, both field views and matched observers. | ONO-039 and ONO-042 through ONO-044 |
| [ONO-046](FEATURES/ONO-046-qualify-zoom-visuals-state-equivalence-and-hardware-budgets.md) | Independent exact-ROM checks for visuals, geometry, command and freight equivalence, and timing and memory budgets. | ONO-045 |

The subsequent Player 01 cartridge write is recorded in [ONO-048](FEATURES/ONO-048-flash-the-qualified-undertaking-zoom-build-to-player-01.md). The [programmer receipt](acceptance/undertaking-zoom/hardware/player-01-flash.json) identifies the qualified ROM and the selected device.

### Player 01 feedback on the 3× view

After the ONO-048 write, the operator reported sluggish refresh and visible small and large sprites together. The repair build `undertaking-zoom-fix@r1` contains ONO-050 through ONO-053. Its comparison ROM is the cartridge installed in Player 01. [Native QA findings](acceptance/undertaking-zoom-qa/README.md) · [Build membership](dispatch/build-scopes.json)

| Packet | Work |
| --- | --- |
| [ONO-049](FEATURES/ONO-049-audit-3x-refresh-and-sprite-composition-during-play.md) | Replay the field continuously, isolate object and background layers, and review scanout against authored art. |
| [ONO-050](FEATURES/ONO-050-give-each-3x-mine-object-a-single-stable-sprite.md) | Publish one stable full or compact object silhouette per entity, including during active simulation. |
| [ONO-051](FEATURES/ONO-051-keep-the-mine-visible-during-continuous-3x-camera-movement.md) | Keep useful terrain visible while moving the camera and measure held-input and mode-switch refresh. |
| [ONO-052](FEATURES/ONO-052-correct-3x-equipment-silhouettes-and-gameplay-cues.md) | Correct static and animated layer ownership, equipment tier art, and the readability of loaded vehicles and threats. |

[ONO-053](FEATURES/ONO-053-qualify-the-corrected-3x-view-in-motion-and-on-chromatic.md) integrates the three repair lanes and checks the exact replacement ROM on Player 01. The [corrected ROM and qualification results](acceptance/undertaking-zoom-fix/README.md) identify the build for the handheld retest. ONO-012 covers the original first playable.

## Mine development revision

The emulator-qualified presentation revision, `mine-panels@r1`, delivers [ONO-020](FEATURES/ONO-020-open-centred-brass-framed-menus-in-compact-pixel-type.md). The engraved window opens over the field, the HUD and menus share one font, and the runtime models the reveal. [Opening sequence](acceptance/mine-panels/animation/opening-contact-sheet.png) · [Qualification](acceptance/mine-panels/ONO-020.json)

`mine-works@r1` comprises three packets. Construction and interface development can proceed in parallel. The integration packet binds the two to one tested native build.

| Packet | Deliverable |
| --- | --- |
| [ONO-017](FEATURES/ONO-017-excavate-and-equip-a-mine-from-selected-cells.md) | Paid cell-level development, lighting, landing selection and a functioning physical freight route. |
| [ONO-018](FEATURES/ONO-018-operate-a-compact-site-palette-and-mine-office.md) | Contextual A orders and a Select Mine Office for Economy and Research, drawn on the cartridge. |
| [ONO-019](FEATURES/ONO-019-qualify-the-developed-mine-and-contextual-overlays.md) | Native pad playthrough, menu timing, budget and model measurements, coverage and browser replay for the exact new revision. |

All three packets passed independent review on the 32 KiB revision. The [play guide](mine/README.md), [native playthrough](acceptance/mine-works/integration/native-review.md) and [qualification record](acceptance/mine-works/ONO-019.json) identify that historical revision and its evidence. The earlier Player 01 build has a [player-confirmed boot](acceptance/mine-v1/hardware/player-01-boot-observation.json). Physical gameplay checks remain open.

## Dependency map

The common contract and native art can start in parallel. Once the contract is ready, world generation, placement, freight, combat, research, interface, model tooling and the coverage harness can each start from the declared interfaces and fixtures. Each owner writes their own module and coordinates transitions in the shared executable model owned by ONO-013. Integration binds the production modules, checks their shared transitions and runs the full source coverage and ROM replay.

```mermaid
flowchart LR
    study["ONO-002 Screen studies"]
    contract["ONO-003 Mine contract"]
    art["ONO-009 Native art"]
    world["ONO-004 World"]
    placement["ONO-005 Placement"]
    freight["ONO-006 Freight"]
    combat["ONO-007 Combat"]
    research["ONO-008 Research"]
    pad["ONO-010 Pad and viewport"]
    model["ONO-013 State models"]
    coverage["ONO-014 Coverage harness"]
    rom["ONO-011 Integrated ROM"]
    device["ONO-012 Physical qualification"]
    study --> contract & art
    contract --> world & placement & freight & combat & research & pad & model & coverage
    art & world & placement & freight & combat & research & pad & model & coverage --> rom
    rom --> device
```

| Feature | Work and owner boundary | Acceptance gate |
| --- | --- | --- |
| [ONO-003 Mine contract](FEATURES/ONO-003-specify-the-mine-prototype-and-architecture.md) | PRD, architecture and common interfaces for simulation, models, rendering, and measurement | [MINE-CONTRACT](gates/MINE-CONTRACT.md) |
| [ONO-004 Seeded section](FEATURES/ONO-004-generate-the-seeded-mine-section.md) | Deterministic shaft, strata, deposits, starting facilities and generator fixtures | [MINE-WORLD](gates/MINE-WORLD.md) |
| [ONO-005 Construction](FEATURES/ONO-005-validate-construction-and-placement-atomically.md) | Collision, support, route and unlock validation with atomic placement and rejection fixtures | [MINE-PLACEMENT](gates/MINE-PLACEMENT.md) |
| [ONO-006 Freight and economy](FEATURES/ONO-006-run-freight-and-the-surface-economy.md) | Cargo custody through cart, crane and lift, surface sale, labour, steam and money | [MINE-FREIGHT](gates/MINE-FREIGHT.md) |
| [ONO-007 Threat and defence](FEATURES/ONO-007-run-capped-deep-threats-and-mine-defence.md) | Scheduled capped threats, combat, effects on infrastructure, defence and failure | [MINE-DEFENCE](gates/MINE-DEFENCE.md) |
| [ONO-008 Research](FEATURES/ONO-008-implement-both-research-paths-and-advanced-builds.md) | Movement and extraction, armour and firepower, and advanced construction | [MINE-RESEARCH](gates/MINE-RESEARCH.md) |
| [ONO-009 Native art](FEATURES/ONO-009-produce-native-victorian-mine-artwork.md) | Cartridge-ready tiles, sprites and HUD with native capture and visual review | [MINE-ART](gates/MINE-ART.md) |
| [ONO-010 Pad and viewport](FEATURES/ONO-010-build-pad-only-controls-and-the-scrolling-renderer.md) | Context actions and the 16-row viewport with fixed two-row HUD across offsets 0 through 48 | [MINE-INTERFACE](gates/MINE-INTERFACE.md) |
| [ONO-013 State models](FEATURES/ONO-013-keep-the-runtime-state-machines-graphable.md) | Fragment schema, graph generation and comparison to runtime traces | [MINE-MODEL](gates/MINE-MODEL.md) |
| [ONO-014 Coverage harness](FEATURES/ONO-014-exercise-interlocking-scenarios-and-measure-code-coverage.md) | Host HAL fixtures, seeded state scenarios and coverage threshold checks | [MINE-COVERAGE-HARNESS](gates/MINE-COVERAGE-HARNESS.md) |
| [ONO-011 Integrated ROM](FEATURES/ONO-011-integrate-the-mine-rom-and-functional-replay.md) | Exact candidate, aggregate state model, functional replay, budgets and at least 90% each for executable lines and branches taken | [MINE-ROM](gates/MINE-ROM.md), [MINE-COVERAGE](gates/MINE-COVERAGE.md) |
| [ONO-012 Physical qualification](FEATURES/ONO-012-qualify-the-exact-mine-rom-on-chromatic.md) | Exact ROM proof on a Chromatic cartridge and device session | [MINE-CHROMATIC](gates/MINE-CHROMATIC.md) |

## First playable and evidence

[ONO-015](FEATURES/ONO-015-follow-a-live-ore-shipment-alongside-the-cartridge.md) follows the accepted ROM and state model. It delivers the browser freight observer alongside the playable mine, with its own [acceptance gate](gates/MINE-LIVE-FREIGHT.md).

[ONO-016](FEATURES/ONO-016-highlight-ore-holders-in-the-mine-and-step-through-freight-handoffs.md) adds the on-mine cargo markers and handoff playback. Its [gate](gates/MINE-HANDOFF-STEP.md) checks that the stopped cartridge, displayed graph and highlighted holders agree.

[ONO-054](FEATURES/ONO-054-package-the-cartridge-player-for-chatgpt-sites.md) packages the qualified cartridge and browser freight observer for ChatGPT Sites. The wrapper uses the existing emulator, player and replay evidence.

[ONO-055](FEATURES/ONO-055-update-the-hosted-undertaking-player-on-changes-to-main.md) publishes the private Site and delivers qualified player releases from GitHub `main`. [Named build](dispatch/build-scopes.json)

All 11 members of `mine-v1@r1` passed their emulator-build gates. Local commit `aeadd79` contains that first cartridge. Its [candidate acceptance](acceptance/mine-v1/ONO-011.json) and [state graph](references/mine-v1-state-machine.md) document the original build. Physical qualification is the separate ONO-012 packet.

The first playable checkpoint is a ROM the reviewer can boot and drive with the pad through a recognizable vertical mine. Capture its exact binary, seed and tested interactions in `acceptance/mine-v1/`. A checkpoint can record results for the behaviours already present. Candidate acceptance under ONO-011 requires every member’s gate, the complete mock-driven state scenarios, the aggregate state graph, emulator replay and both coverage thresholds. ONO-012 records physical observations against that exact candidate.

Use each packet for write scope, validation and evidence requirements. Record commands, observed outcomes and the actual reviewer. Bind runtime evidence to the source inputs or exact ROM SHA-256 as appropriate.

## Program records

[ONO-001](FEATURES/ONO-001-establish-project-records-and-the-modretro-knowledge-wiki.md) owns the setup and wiki boundary. The framework seed packets track Notespike document health. They sit outside `mine-v1@r1`.

The [registry](dispatch/feature-registry.yaml) and [dependency graph](dispatch/dependency-graph.yaml) are canonical. The [named build record](dispatch/build-scopes.json) gives cohort membership.

```sh
./.notespike-bin/notespike build show . mine-v1
./.notespike-bin/notespike build progress . mine-v1 --revision 1
./.notespike-bin/notespike next .
```
