# Trade and travel playtest

**Build** Review ROM for ONO-299 and ONO-310. **Player role** 15-year-old strategy player. Resumed Glass for White Stair at F7 Exchange, shift 20, with $32 and three Glass. Used PyBoy controller input, the LCD and in-game Field Notes.

| Action | Expected | Observed |
| --- | --- | --- |
| Open the Exchange from F7 and compare asks | See available goods and what the House holds | A Enter opened the market directly. Glass was $22, Salt $10 and Seal sold out. Opening Glass showed two for sale, three held and a $14 first-unit sale price. [Exchange](01-exchange.png) |
| Open a buy quote, cancel, then sign a one-unit sale | Cancel preserves cash, stock and time. A sale updates them once | The buy quote projected 3 → 4 Glass and $32 → $10. B returned to Glass. The sale quote began at three Glass, $32 and 0/4 time used. Signing earned $14, leaving two Glass and $46 and advancing a quarter shift. [Buy quote](02-cancelable-buy.png) · [Sale receipt](03-sold-one.png) |
| Compare Glass freight and cancel Express | See the load, costs, deadline and alternative before committing | Express offered $34 net after a $3 fee, one shift and a family stamp for two Glass. The review quoted $27 for selling two at the Exchange in a quarter shift. B returned to the highlighted Express row with $46 and no time advance. [Express](04-express-review.png) |
| Open White Stair from Freight and book a train | See trip time and fare before departure and arrive at the named stop | Map White Stair opened K14. A Route opened a free, one-shift Journey arriving at shift 21. Set out landed at an Outlying stations menu with $47. The station name reappeared on the regional map. [Outbound review](05-outbound-journey.png) · [Arrival](06-arrival.png) |
| Return to Saint Orra from the regional map | Select the city and confirm the trip | Followed the drawn rail northwest to G09. A Route showed no fare and arrival at shift 22. Checked Terms and the Routes entry, then returned to Journey and departed. The city map opened at F7 Exchange on shift 22 with $50. [Return review](07-return-journey.png) · [Routes entry](08-routes-entry.png) · [City](09-returned-to-city.png) |
| Review tenders and buy one Glass through Core | Reach wider offers and the same shop, then return to the selected menu | Select opened Core. Trade → Freight tenders offered Current and Next. Eberl's current invoice showed $33. Next showed No line and said the offer opened in two shifts. Offer dates and stations identified Vein Abbey for the next offer. Trade → Exchange opened the full shop. Signing one buy took holdings from two to three and $50 to $29. Three B presses from the receipt returned to the highlighted Exchange row in Trade. [Core](10-core-trade.png) · [Tender dates](11-tender-dates.png) · [Purchase receipt](12-bought-one.png) |

## Player friction

- The compact Details and Field Notes footer puts U/D next to a link icon and Select Core. Right did nothing in the Shift clock entry. In Routes, Down moved through inline links before it reached page 2. A player looking for the continuation has to discover which control moves it.
- The Journey and Express reviews mark the main action with a small square. The footer carries the button meaning. Both market receipts showed the exact trade result.
- Arriving at White Stair showed Outlying stations and no city return row. Regional map restored the location name. Finding the city required following the rail on the map.

The [controller replay](replay.py) verifies 12 unscaled 160 × 144 LCDs. Pass the review ROM path to replay.py with a Python interpreter that has PyBoy and Pillow. The replay uses a temporary copy of the journal.
