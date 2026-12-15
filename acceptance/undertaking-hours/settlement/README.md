# ONO-227 · Signed settlement across shifts

## Cartridge

The House of Hours candidate `187d1f27` was replayed in PyBoy 2.9 using the pad and two unmodified Exchange v6 journals. The harness reads the cartridge's accounts and screen rows for assertions. It makes no memory edits. [Sources, pad input and observed balances](trace.json)

| Scenario | Observed result |
| --- | --- |
| Same-shift purchase and reversal | Three Salt came off the shelf and went back before the bell. Stock and shelf returned to their initial counts, the purse lost $21, and two quarters elapsed. |
| Large lot | Cancelling an 11-Ichor sale preserved the accounts, shelf, random stream and clock. Signing the same $69 lot took one quarter. Another A on the receipt left all recorded values unchanged. [Review](signed/large-lot-review.png) · [Receipt](signed/large-lot-signed.png) |
| Matched closing bell | Two replays started with $109, a $4 Bank debt and three quarters elapsed at shift 22. Each received $6, paid the $4 debt, processed identical mail and closed at shift 23. Signing the Pit Union's $8 audience left $103 and no elapsed quarters. An ordinary shift left $111 and carried three quarters. The audience raised Union standing by 14, and an immediate repeat was refused. [Review](signed/audience-review.png) · [Receipt](signed/audience-signed.png) |
| Interest and maturity | The same opening balance funded a $26 advance quoted to repay $37. The closing bell left $85 after the separate $4 Bank payment. The note book counted three remaining shifts and posted its $37 and one leverage at shift 26 exactly once. [Advance review](note/note-review.png) · [Receipt](note/note-signed.png) |
| Paid city service | Buying D4 cost $11 and took one shift. At the following closing quarter, a cancelled service transfer kept the B4 lamps, inventory and purse. Signing cost $6 and one Cinder, moved the concession to D4 and raised Glassworks and Union standing. The bell independently posted $8 in receipts, leaving $39 from an opening $37. [Review](service/service-review.png) · [Funded concession](service/service-funded.png) |
| Last crisis shift | The election replay reached shift 69, three quarters elapsed and $444. The last 11-Salt sale warned of the ending and preserved the $15 signed credit while the final bell posted another $4. Another A left the receipt and ending unchanged. B opened the final account at shift 70. [Review](crisis/last-lot-review.png) · [Receipt](crisis/last-lot-signed.png) · [Ending](crisis/final-account.png) |

The earlier candidate `eef7ce4a` skipped a dedicated final audience receipt and told the lender four shifts remained after the closing bell. In `187d1f27`, the same audience shows $436 at signature and $440 after the bell. The signed advance reads three shifts until collection. [Last audience review](crisis-audience/last-audience-review.png) · [Terminal receipt](crisis-audience/last-audience-result.png) · [Last bell checks](../last_bell/README.md)

## Host model

The test links the production campaign and Hours code. It sets controlled starting conditions for dues, stock, credit and the crisis. [Harness](host.c) · [Output](host.txt)

- A $6 service order consuming one Coil produced the same complete Realm as the same signature followed by a normal bell. That shift delivered $23 and two Cinder, collected $4 in rent, paid $4 to the Bank, and recorded the crisis ending once. A missing ware refused the service without mutation.
- The Bank advanced $48 against $56. The first family note cost $26 and paid $37 once at maturity. A repeat issued without productive backing returned $22. Four missed Bank instalments took standing from 50 to 30 and raised a $4 debt to $24. Time-only amends restored standing after the cooldown and another default. Eight paid shifts funded the $29 recovery, leaving $43 and a cleared note.
- Every one of 2,079 same-shift reversals lost money across three deeds, all seven wares and quantities up to 99 at Brokerage V. In 21 comparisons across the buying notice, the largest profit was $16 on a ten-unit lot after a shift of price exposure. The allied Club offered $19 for a $20 purchase and refused a second commission on the spent stamp before the next tender book.
- The last-shift railway invoice credited its signed $34 alongside a $17 delivery and $1 in fares. The invoice ran one shift and carried the previous three quarters. Further orders after the ending preserved the Realm. A two-piece express order credited $40, took its $3 fee and posted $24 in mail and fares on the same bell. The expired destination refused a second signature across the sixth bell.

## Reproduce

From the repository root after an Hours build, run the host harness and controller replay. Supply `--rom` with the path to an archived cartridge and keep its matching `.noi` beside it. The Python environment needs PyBoy 2.9.

```sh
sh acceptance/undertaking-hours/settlement/host.sh
python3 -B acceptance/undertaking-hours/settlement/replay.py "$(mktemp -d)" --require-corrected-receipts
```

The controller evidence covers the emulated cartridge. This packet has no browser or physical hardware observations.
