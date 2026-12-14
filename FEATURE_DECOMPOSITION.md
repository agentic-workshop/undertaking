# Project Ono Sendai feature decomposition

`mine-v1@r1` is the named cohort for the emulator-qualified mine prototype. Its 11 members are ONO-003 through ONO-011, ONO-013 and ONO-014. The only external prerequisite is the completed screen study [ONO-002](FEATURES/ONO-002-explore-underground-mining-screen-concepts.md). [ONO-012](FEATURES/ONO-012-qualify-the-exact-mine-rom-on-chromatic.md) follows the candidate as a separate physical Chromatic qualification.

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
