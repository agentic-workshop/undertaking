# Glass for White Stair

The House is in Saint Orra at shift 20 with $32 and [three panes of Glass in stock](opening-stock.png). The direct line to White Stair is open. Eberl needs two panes for the Signal Office and has four shifts left before the Sixth Bell.

## Play from the checkpoint

Load the signed `market-visit/book.sav` journal and continue the deed. Both selling and shipping leave one pane for a later Coil.

1. Press **Select**, open **Trade**, and scroll down to **Exchange and College**. Choose **Trade at the Exchange → Glass → First to sell**. Press **Right** once to set the [lot to two panes](local-offer.png). Review the amount and time. Press **B** to keep the quote unsigned.
2. Press **Select**, open **Works**, and scroll down to **Rail and roads**. Choose **Consignment Office → Eberl → Express** to see the [shipping offer](express-offer.png). The quote gives the booking fee, proceeds, demand and family standing. Press **B** to go back or **A** to sign.
3. Reload the original journal to try the other order. From the Glass counter, open **Prices and forecast** to see the effect on the shelf and the next bid.

## Native results

Both orders start with the same signed journal. The purchase and railway commission had already been paid.

| Two panes of Glass | At the Exchange | Express to White Stair |
| --- | --- | --- |
| Signed settlement | [$28 proceeds](local-receipt.png) | [$38 gross, $3 fee, $35 paid to House](freight-receipt.png) |
| Time charged | 1 quarter | 1 shift |
| Glass left in House stock | 1 pane | 1 pane |
| Eberl standing and seal | 50, seal available | 51, seal spent for this book |
| House purse at shift 21 | $61 at quarter 1 | $68 at quarter 0 |
| Exchange at shift 21 | [Shelf 4, ask $21, bid $13, freight +$0](local-forecast.png) | [Shelf 2, ask $24, bid $16, freight +$2](freight-forecast.png) |

The local signature posts $28 immediately with the purse at $60. An independent shift then posts $1 in railway fares, so both forecasts can be read at shift 21. The freight signature closes the shift and posts the same $1 fare alongside its $35 net delivery. The shipped panes leave the House without going onto the local shelf. The freight demand premium is visible separately from shelf pressure. After a cold boot, the premium falls to [$1 at shift 22](freight-demand-fades.png) and reaches $0 at shift 23. The family seal stays spent and the [remaining pane survives the reload](freight-stock-restored.png).

## Origin and replay

The visit follows `deed → commission → leases` on deed `51A7`. Paid quay work and the two mines fund the [$47 line commission](white-stair-track.png). Buying one piece of Cinder fills the third quarter at shift 19. The [three-pane Glass quote](glass-purchase-quote.png) has a $21 first ask, $22 last ask and $64 total. Resizing the draft and pressing **B** preserves every byte of the live Realm. Signing the lot closes the shift. The [receipt](glass-purchase-receipt.png) retains the $29 purse at signature and the new shift posts $3 independently. Cancelling the express quote also preserves the complete Realm before the checkpoint is saved.

| Stage | Parent journal | Inputs | End shift and quarter |
| --- | --- | ---: | --- |
| `market-visit` | `leases` | 262 | 20 and 0 |
| `market-exchange` | `market-visit` | 108 | 21 and 1 |
| `market-express` | `market-visit` | 83 | 21 and 0 |
| `market-exchange-check` | `market-exchange` | 83 | 21 and 1 |
| `market-express-check` | `market-express` | 201 | 23 and 0 |

Each stage boots the cartridge and uses recorded pad presses. The cold checks reopen the saved warehouse and live forecast. The Exchange check returns a byte-identical battery. The Express check verifies the saved premium before advancing two shifts and signing another journal.

[play_market.py](play_market.py) ran in PyBoy 2.9.0 on candidate11 ROM SHA-256 `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`. Put the matching `book.sav` and `trace.json` from `leases` in `OUT/leases/` and use the matching `.noi` next to the ROM. The replay writes all five traces, signed v7 journals and native 160 × 144 LCD captures under `OUT`.

```sh
python3 -B acceptance/undertaking-hours/journeys/market/play_market.py OUT --rom /path/to/undertaking.gbc
```
