# ONO-182 · The House of Hours Exchange

The Exchange posts a four-shift buying notice. The deed sets the local specialty and private demand. Healthy wards with three votes and sufficient standing can raise a public order. Regional consignments lift demand until it fades at the bell. Reported mine or workshop production lowers rates and brings more stock. The forecast shows the present and next shift using current reports. Coal is sold to the pit by the sack at the rate shown in the forecast and on the bunker ticket.

Each piece in a lot moves the shelf through one price step. A purchase and its immediate reversal use the same step, with a smaller bid than ask. Brokerage raises the bid by one dollar per rank. Exchange frontage adds a dollar to refined bids. Metallurgy pays a premium on each genuine Glass or Coil batch made at a leased works. Simply holding or reselling either ware earns no crafting premium.

Opening, editing and cancelling a ticket cost no time. One signed lot costs one quarter at any quantity. The purse, goods and price steps on the receipt are those at signature. A shift may then close and post separate income, expense or mail.

## Model check

Run from the project root with the generated trial font header available. The check links production Exchange pricing, trade, ticket drawing, clock and survey modules. It supplies controlled provider functions for standing, freight, frontage, patent levels and the deterministic deed stream. The simulated shift boundary posts an independent $13 bill, delivers two Ichor and closes the crisis in the receipt scenario.

```sh
scratch=$(mktemp -d /private/tmp/hours-market.XXXXXXXX)
cc -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
  -ffunction-sections -fdata-sections -Wl,-dead_strip \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  acceptance/undertaking-hours/market/check.c \
  mine/campaign/survey.c mine/campaign/trade.c mine/campaign/exchange.c \
  mine/campaign/hours/market.c mine/campaign/hours/clock.c -o "$scratch/check"
"$scratch/check"
```

| Observation | Result |
| --- | --- |
| Ichor sold from shelf 5 | A 21-unit quote was $109. Eleven units were $91 and the remaining ten were $18 with no shift between signatures. |
| Ichor bought from shelf 32 | A 21-unit quote was $204. Eleven units were $88 and the remaining ten were $116. |
| Invalid orders | Empty shelf, short cash, full storage and full purse left the complete model unchanged. |
| Capacity and reversal | Each ware could trade 99 units. Across 693 shelf steps at Brokerage V and qualifying frontage, each immediate reversal lost money. |
| Price drivers | Buying notices rotated, shelves replenished, coal rates changed, and civic support, freight and working production moved the quoted rate. All five Brokerage ranks and the Metallurgy award changed settlement. |
| Closing ticket | The receipt showed $130 and a $30,000 to $30,130 purse even after the $13 bill and two-unit delivery. Cancelling or pressing A again on a receipt consumed no time. |
| Native text metrics | 10,332 rows measured with the cartridge advances. The widest text and choice were both 132 px before margins. |

The standard v5 Exchange regression passed 5,544 lot comparisons, 40,000 capacity checks and 41,139 atomic refusals. The v6 layout suite passed 5,928 counter and patron scenarios and 256,868 page layouts. Its host link emitted warnings for the packed pointer tables. Candidate `eef7ce4a` compiled with GBDK to 5,062 bytes for the market, 3,868 bytes for trade, 4,553 bytes for the Exchange counter and 6,838 bytes for the borough pages.

This evidence covers host behavior and native compilation. Full cartridge controller, offline player and hardware checks require the integrated edition.
