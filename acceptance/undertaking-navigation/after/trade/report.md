# ONO-272 Trade playtest

I resumed the Glass for White Stair practice journal as a simulation player new to the Power Menu. I started at Saint Orra Exchange with $32, three Glass, nine Cinder and an unused Shift 20. I played two routes from that same journal using the Game Boy pad in PyBoy 2.9.0. The pilot ROM SHA-256 begins `5cd0c4e95e98`.

I could price a batch, a patent, a local sale, a quay job and an Express shipment before signing. I made one Coil and took the quay job. Cancelling quotes preserved stock, money, time and my selected rows.

## What I did

| Goal and expectation | Controls and result | Recovery |
| --- | --- | --- |
| Compare the local price of two Glass with a shipment. I expected the lot quote to show quantity, cash and time. | At the Exchange I chose Glass → Sell lot, then pressed Right for two. The quote showed $28 earned, three Glass becoming one, cash $32 becoming $60, and 1/4 shift with 0/4 used. The Glass lot’s **Compare freight for Glass** opened the Signal Office’s offer for White Stair. **Express net $35** opened a quote showing $38 gross, $3 fee, one shift, standing 50 to 51, one family stamp, and the local $28 and 1/4 shift on the same screen. The offer expires in four shifts. Signing ends the current shift. | B restored Express, then Compare freight for Glass, then Glass in the Exchange. Cancelling both quotes preserved the starting balance, time and stock. |
| Follow the product chain and unlock Coil. I expected the patent requirement to lead to its cost. | Select from the Exchange opened Core. On Trade I chose **Workshop recipes**. The pipe map showed Glass, Tonic and Coil, held quantities and ingredients. Tonic took Salt and Ichor, with zero Salt held. Coil took one Glass and one Cinder, with both in stock. **Metallurgy I required** at Engine Hall opened the patent. **Review purchase** showed $20, $12 remaining and 1/4 shift with 0/4 used. I signed and opened **Read the patent** from the receipt. The patent explained that rank I opens the Coil recipe and that the batch premium applies to owned workshops. | B returned through the receipt and the patent to the selected workshop row, which had become **Make one**. In a separate check, holding B on the patent screen went directly to the Exchange street at the same cash, time and stock. |
| Make one Coil and keep my place. | The Engine Hall quote showed one Glass and one Cinder in, one Coil out, $4 per batch and 2/4 shift with 1/4 used. I cancelled, reopened the same quote and signed. The workshop highlighted **Make another batch**. The recipe map confirmed one Coil held, with Glass down from three to two and Cinder from nine to eight. The replay recorded $8 and 3/4 used at Shift 20. | Cancel returned to **Make one**. After signing, B restored the Coil node, then **Workshop recipes** on the Trade tab. |
| Review the Coil lot and take paid work. I expected the job information before committing. | Coil → Sell lot offered $31, taking cash from $8 to $39, and warned that signing would ring the shift bell. I cancelled. **Review quay work** opened a separate $9, one-shift quote with an explanation that the shift’s other entries can change the balance. I pressed A on **Take the job**. The clock went from Shift 20 to 21 with 3/4 still used. The Coil buy and sell prices changed from $39/$31 to $32/$24, and stock stayed at one. The next quote showed the House balance at $18, a $10 increase. | B cancelled the sale on the selected sell row. The signed job returned directly to **Review quay work**, where A let me check the new balance. On the independent Glass route, B also cancelled the job quote with no charge or elapsed time. |
| Read freight rules and return to the chosen product. | The Coil freight reading correctly carried the Rail Works, Fir Cross and two-Coil load into the office, showing one held and three shifts until expiry. **Sixth Bell waybill** → Terms → **Prices and conditions** explained one piece per family every six shifts, the invoice premiums and the separate sponsorship rule. On the Glass freight reading I pressed A on the linked **shifts** term and read the Shift clock field note. | B restored the freight reading from its inline definition. From the Coil rules, B restored **Sixth Bell waybill**, **Compare freight for Coil**, and Coil in the Exchange. Reading and returning left cash and time unchanged. |

## Where I hesitated

- The quay result returned to the lot with an updated clock and prices. The lot showed no receipt or balance. I could confirm the new balance by opening the quote again or backing out to the Exchange. The quote prepared me for the difference between gross pay and the net change. The result screen gave me no accounting for that difference.
- The Freight terms reading used **Both $79 Pays +$28** for Glass and **Both $49 Pays +$48** for Coil. I could tell which shipment, quantity and expiry the reading covered. I could not tell what **Both** combined or what the second amount included from those labels. I could make the Glass decision from the Express review. Coil’s **Once linked +$55** left me looking for how it related to the **Pays +$48** line.

## Compared with Clock Edition

The [earlier trade playtest](../../before/trade/report.md) reported that A on the Work row immediately advanced the shift, that freight was several screens away from the Glass price, and that **Refine in Glassworks** was ambiguous. Here **Review quay work** has a cancellable quote before **Take the job**, **Compare freight for Glass** reaches a like-for-like two-unit quote, and **Make Glass** and **Make Coil** name their outputs. The patent link still restored the workshop selection. The earlier city and Reach travel journey was outside this trade replay.

## Reproduce

Run the [pad replay](replay.py) from the project root with PyBoy 2.9.0. Use a ROM with its adjacent `.noi` file. The tool reads the original practice journal into memory, uses controller input for both journeys and stops each emulator session with saving disabled.

```sh
UNDERTAKING_HOURS=1 PYTHONPATH=mine/campaign:mine/tools/replay \
  python3 acceptance/undertaking-navigation/after/trade/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/trade-proof
```

The replay writes 57 native LCD captures and an `observed.json` state and input log. Key captures include `glass_comparison/06-two-glass-quote.png`, `glass_comparison/18-express-quote.png`, `glass_comparison/23-metallurgy-held-exit.png`, `coil_and_quay/14-coil-quote.png`, `coil_and_quay/24-quay-quote.png`, `coil_and_quay/25-quay-signed.png`, and `coil_and_quay/31-waybill-terms-reading.png`.
