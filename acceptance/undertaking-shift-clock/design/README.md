# How the player learns the House

The first sale pays for a decision. The player has to work out which purse holds the money, who should run the mine, and how long the next order takes. Later, the same questions apply to a new holding or the last vote before the mountain. Use the same visual cues each time. The story can be strange. The action, price and result need to be plain.

## Independent design review

Two Astra reviewers read *Your First Shift* and the *Playthrough Atlas* independently. One examined the composition, colour and legibility of the native screens. The other followed the owner's choices and checked whether the accounts explained the outcomes. They reviewed the first integrated build `3b46a404` again. The following changes and final checks carry those findings through to H.

| Observation | Decision and evidence |
| --- | --- |
| The old staff strip could make a person at work look different from the person hired. | [Pair the paintings with their interviews](../art/gallery/README.md). Use the original names, trades, clothing and settings. Keep the four-ink ramps local to whole features of a face. No interchangeable facial parts. |
| The Well depends on negative space and movement. | Keep the original drawing. Shape highlights around the eyes and cheek and clear a corner for the clock. [Compare the eight motion states in both scenes](../art/appearances/README.md). |
| Repeated dates used the space a player needed for decisions. | [The permanent dial](../dial/README.md) gives the current time. A report retains the date it was filed. A trip retains its arrival date. The last-shift forecast remains separate. |
| A paid job could consume the last shift without warning. An offer that rescues the House could display a misleading warning. | Identify immediate work and its time. Quote the public and private inquiry separately. The [648 offer checks](../controls/surveys/host.txt) cover 21 blocked offers, three rescues and 40 three-shift costs. |
| A repeated A press could commit a canvass before the owner saw the cost. | Open a review first. Holding A keeps the quote open. B restores the prior ward and row. [Check the signature, outcome and warning](../playtest/journeys/README.md). |
| A patrol total alone conceals how much the steward contributes. | Compare alternatives in quiet checks out of 64. A remote forecast avoids a precise local total where consumption is unknown. [Red Abbey results](../controls/decisions/README.md) |
| A buyer sees the signed price and a different balance a moment later. | Separate the signed purse and the balance after settlement. Show where the money went. [Exchange and first load](../accounts/README.md) |
| A deposit on the fourth quarter can return by post before the player can build. | In H the valid quote warns before signing. The [paid-work replay](../playtest/first-shift/paid-work/README.md) proves that cancelling is free and a second transfer at the start of the new shift funds the drill. |

## Reading the manual

Six independent Sol readers used fresh contexts and the perspective of a 15-year-old strategy player. They read the 136 pages in order and recorded what they understood every four pages. These are simulated reader reviews. They do not establish how a group of real teenagers would play.

1. The first pair looked for unexplained currency, menu changes, large jumps in difficulty and decorative language in the way of an instruction. The revision introduces the two purses and two clocks through the first sale. The rock lesson directs the player to **INFO**, **LEFT** and the price per unit.
2. The second pair tested whether a player could leave, return or take an alternate route. New instructions cover [saving before the second hire](../playtest/first-shift/skip-hand/README.md), [the coal route](../playtest/lessons/coal-install/README.md), [Corda and the boiler](../playtest/first-shift/detours/README.md), the two verdicts, campaign supplies, outstanding orders and an export before a choice.
3. The final pair read as a short-session cartridge owner and a browser player. A misdirected recovery footer, a hidden return from the Glass lesson, two links that assumed two mines, and the Warden-only instructions at the end all needed correction. [The return from the Baths](../playtest/lessons/baths-return/README.md) and the pit transfer now have independent controller checks. Both readers passed the revised routes. The last copy edit clarified the two optional points about browser size and breaking an oath. The [print check](../books/checks/manual-usage-check.json) then passed on the final PDF.

**Boundaries.** Emulated RGB555 is a useful colour reference. Check the hardware panel before making a final call on the darkest shadow colours. At a few transition frames the previous complete animation pose stays visible. Narrow footers can abbreviate vertical movement to **U/D**. The scrollbar and the help page retain the direction.
