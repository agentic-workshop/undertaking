# The 21-Ichor lot on the cartridge

At the Exchange on shift 22, deed **51A7** holds **$323 and 21 Ichor**. The public shelf holds eight. I replayed the first 347 gestures of the [recorded controller route](../../../undertaking-balance/pad/pad.tsv) on the [signed Pit Books cartridge](../../../undertaking-pit-books/release/6de07564/undertaking.gbc) and [saved at the counter](source/signed-shift-22.png), before signing the sale.

| Signed charter | Bid for the first and last pieces | Sale proceeds | Purse after sale | Elected on shift 24 | Closing cash on shift 27 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original rules | $19 and $19 | [$399](classic/journey/receipt.png) | $722 | $601 | [$618](classic/journey/warden.png) |
| Exchange bids only | $19 and $4 | [$208](market/journey/receipt.png) | $531 | $410 | [$427](market/journey/warden.png) |
| All five trials | $19 and $4 | [$208](all/journey/receipt.png) | $531 | $407 | [$422](all/journey/warden.png) |

The sale raises lifetime receipts by its full proceeds and takes the public shelf from 8 to 29. Held Ichor falls from 21 to zero. The shift, crisis clock, random state and expenses stay fixed through the sale. Four pieces each fetch $19, $15 and $9, and the final nine fetch $4. Cancelling a one-piece quote leaves the original purse and stock. Pressing A again on a signed receipt leaves the sale unchanged. Splitting the combined-trial lot into [11 pieces for $163](split/receipt-11.png) and [10 for $45](split/receipt-10.png) produces the same balances and stock in the same shift. The Journal restores the original $323 and 21 Ichor, with [the same $208 quote](split/quote-after-restore.png).

All three journeys study twice, buy one Seal, one Glass and one Coil for $103, pay $7 to reopen the Glassworks and post the $18 Council bond. All end as the Warden on shift 27 with four resolve, 160 ore sold and zero goods made. The Exchange rule accounts for $191 of the closing cash difference. The combined charter receives $5 less than the Exchange-only charter over the remaining five shifts. Idle-holdings upkeep reduces what those blocks pay in rent. All three books record $587 in lifetime expenses. These deeds start from a late import, with existing ore and officers. The [two-mine and steward trials](../../steward/README.md) exercise those rules from their relevant starting positions.

## Play the comparison

Load a copy of the [original-rules visit](classic-v6.sav), the [Exchange-only visit](market-v6.sav) or the [all-rules visit](all-v6.sav) into the trial cartridge. Each file is an 8 KiB battery journal with two genuine version 6 records written by the cartridge. Each holds the same complete pre-sale House and mine records. The only differing payload byte is the signed rule mask.

Choose Enter, then Resume the House. Saint Orra opens with F7 Exchange selected. Press A to enter. On the Exchange, press Down twice and A for Ichor, then Down and Left to quote the full lot. A signs and B cancels. From the receipt, B returns to the Ichor counter. Start opens the Journal. On its second leaf, **Return to saved shift** brings back the pre-sale visit. The [version 5 source journal](source-v5.sav) also opens in the signed Pit Books cartridge. The trial cartridge asks which terms to sign when it imports that journal.

## Replay

From the repository root, with the trial cartridge built at `mine/build/campaign-trial/undertaking.gbc`, run with Python 3, PyBoy 2.9.0 and Pillow. The default output directory is this one. The optional `--out` argument writes a fresh set of observations elsewhere for comparison. An alternate trial ROM can be supplied with `--trial` alongside its matching `.noi`.

```sh
python3 -B acceptance/undertaking-trials/journeys/exchange/replay.py --out /tmp/undertaking-exchange-replay
```

The [trace](trace.json) records cartridge and journal hashes, four-frame pad holds and their start frames, LCD captures and the account readings. Playback uses the controller for every state change. Account and SRAM reads verify what the cartridge did. The Warden continuation pauses tutorial tips through the Journal so the comparison can take the same route across all three charters.
