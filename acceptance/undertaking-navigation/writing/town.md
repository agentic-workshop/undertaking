# ONO-270 civic, market and freight checks

The objective opens the ward register directly at the current tally. From a ward, that ward appears first. Outside Saint Orra, the tally uses filed votes and the objective offers a ride review. The Council shows the tally and how many votes are missing before opening the election review. Canvass terms show the election tally separately from the conditions for waking the Sleeper.

The Exchange names the first unit prices and offers Glassworks, Engine Hall and freight from its Glass counter. Engine Hall names the required patent before a player opens it. The freight review shows the load, destination, amount paid, fee, net payment, time, stamp and comparable local sale. A map action opens a map without departing. A distant trip opens its own review. The case file shows its state, next witness and prerequisites before general help.

## Isolated cartridge replay

Built Clock Edition source in a private directory using GBDK and `make -j 8 HOURS=1 campaign-hours-rom`. Only the feature's owned source edits were applied to the private baseline. PyBoy 2.9.0 used pad input against copies of the practice journals. The shared build and the journals were left alone. The isolated ROM SHA-256 is `8d4cc1bd5ed329a22bdefd0ed487271416efca82bacc40752fd40063f2bb981c`. Frame images are 160×144. The late tally was shortened after viewing the first build so it clears the dial.

| Practice journal and route | Result and balance |
| --- | --- |
| One More Vote. Objective, Ward votes, Physic Row, back | The objective showed 2/3. The live register showed one more vote was needed. It opened with Physic Row first when entered from that ward. The objective returned at Shift 49 and $125. [Objective](town-civic-goal.png) · [Ward register](town-civic-votes.png) |
| One More Vote. Review Physic Row canvass, then cancel | The review showed $16 due, $109 before the bell if signed, support moving from 3/5 to 4/5, and 1 shift. Election votes and the Sleeper warning appeared separately. Cancellation kept Shift 49, $125 and the 2/3 tally. [Canvass review](town-civic-canvass.png) |
| The Widow's Claim. Case file, How cases work, back | The file showed Rumour, Hear Sister Liv at Ash Chapel, and the prior verdict needed. Opening and closing the rules kept Shift 13 and $49. [Case file](town-civic-case.png) |
| Glass for White Stair. Glass, local sale for two, cancel, workshop and patent, back | The local quote showed $28 for two Glass in a quarter shift. The routes opened Glassworks to make Glass and Engine Hall to make Coil, with Metallurgy I required. Before and after, Shift 20 and $32. [Glass counter](town-trade-glass.png) |
| Glass for White Stair. Freight, Express, cancel, Map White Stair, trip review, cancel | Express showed $38 gross, a $3 fee, $35 net in one shift and one family stamp, next to the $28 local sale in a quarter shift. Map browsing and the one-shift trip review preserved Shift 20 and $32. Back restored White Stair and the same freight row. [Express review](town-trade-express.png) · [Travel review](town-trade-trip.png) |
| Glass for White Stair. Review Express again and sign once | The receipt recorded two Glass shipped and a $35 net freight payment. The balance after the bell was $68 and the clock read Shift 21. Cash increased $36 in total, which includes $1 from other activity at the bell. [Signed freight receipt](town-trade-express-signed.png) |

The integrated cartridge still needs its work-review and map controls checked. At Glass, pressing A on Review quay work should show the current pay and one shift before signature. Cancelling should keep $32 and Shift 20, while signing once should match the reviewed pay and advance once. Verify the current-city and distant-travel prompts through Core with the same route labels and return positions. The isolated review still used the baseline shared footer and therefore showed the old generic bell text.
