# ONO-152 · The cost of delaying the reckoning

In Undertaking R8, two developed pits fund entry into Saint Orra. The wards pay for most of the city after the mines go quiet. The Chapel buys the time needed to turn those rents into another round of deeds. It is possible to own every buyable address and finish the Warden rite on ordinary funds.

## What happened on the signed 51A7 deed

The archived cartridge replay resumed the two developed pits at shift 11 with $277. The route leased four workshops for $156, kept the wards open and bought 122 blocks for $1,000. It bought 21 Tonics for $450, offered 15 and finished with six in the warehouse. Three Chapel visits used six travel shifts and added 75 crisis shifts. Workshops and blocks delivered $3,344 in total after town arrival. The pits delivered $191 over the same interval. There were no additional paid work shifts or visits to either pit.

| Archived pad route | Addresses | Warden shift | Cash | Rents received | Repairs and cost | Accepted inputs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No Chapel | 64 of 126 | 80 | $849 | $1,498 | 21, $263 | 841 |
| Regular Tonic | 126 of 126 | 151 | $1,436 | $3,344 | 43, $557 | 1,772 |

The route with Chapel took 31,635 LCD frames, compared with 15,421 without it. These measures include reviewing orders, travel, upkeep, the election and all three trials. The native host replay below chooses the cheapest eligible frontage while the pad run chooses the closest eligible address. Their balances and dates can differ. Both found a legal route to 126 holdings from the same signed purse. [Pad ledgers for no Chapel](../pad/land/no-chapel/ledger.csv) and [regular Tonic](../pad/land/full/ledger.csv).

## Why the loop keeps paying

A healthy leased workshop produces rent each shift. Extra frontage adds block rent up to twice ward support before any concession bonuses. At the second and fifth blocks a ward can also gain one support. A $6 to $14 base asking price gets further modifiers from the deed, competing bidders and shared frontage. Closures and lost support can shut off block rent and invalidate a sale. The player must then repair or canvass. Ward receipts already sent may still be in transit when the game ends. [Street quotes and rents](../../../mine/campaign/streets.c), [workshop account rules](../../../mine/campaign/shifts.c).

Each successful Chapel order uses one Tonic, adds five crisis shifts and advances no calendar time. The order is available only from Ash Chapel, after awakening, at T28 or below. A successful order at T28 reaches T33. The native Chapel accepts additional batches on later trips. The market can restock one Tonic on even turns, to a supply cap of three. Five shifts per Tonic is enough time for over two replenishment opportunities. A purchase plan can therefore reach its stock target over several town shifts. The 51A7 pad route paid an average of about $21 per unit purchased. Its mature district could cover that from one good shift of rent. [Chapel order](../../../mine/campaign/sleeper.c), [market stock](../../../mine/campaign/trade.c).

## Compared policies

Each new campaign signs a Growth Note, repairs the opening lift, withdraws the available proceeds, develops the home gallery, takes the red pit lease and installs its gallery. Native public works cover any shortfall during this opening and while claiming the four workshops. Post-lease shortfalls can only be bridged by waiting for receipts. The separate signed 51A7 run imports both SRAM slots from the archived shift-11 replay and restores them through the native codec. A prepared run adds $256 to the purse once at city arrival, outside the posted ledger. Ordinary runs use the real purse.

Each policy buys the cheapest live, adjoining, unheld block. It repairs closed wards, restores support and stocks the Seal, Glass and Coil from the public market. It switches from acquisition to finishing when it holds the complete buyable catalog or must reserve shifts for election and the trials. The reserve is the travel quote to the summit plus six shifts. It takes another Chapel trip only if the current inventory at the current offering price can cover travel and extend that window.

| Policy | Offering rule |
| --- | --- |
| No Chapel | Make zero visits and buy no Tonic. |
| Regular Tonic | Buy towards six held and offer up to T33 when the summit window draws near. |
| Two offerings | Use at most two native offerings over the entire campaign. |
| Escalating | Pay one Tonic per offering on the first visit, two on the second, three on the third and so on. The native order spends the first unit. The test surrenders the extra purchased units after a successful order. |

The rent stress cases retain 75%, 50% or 0% of incoming ward payments under the regular Tonic policy. They leave rents earned on the signed ledgers and the rest of the industry, support, stock, incident and clock code in play. The test carries fractions between deliveries to avoid rounding down every small envelope. These receipt cuts model reduced spendable income. They specify neither a proposed tax nor an alternative upkeep design.

## Running the same signed purse through the controls

| Native host policy | Receipts retained | Extra purse | Addresses | Last shift and outcome | Final purse | Tonics used |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| No Chapel | 100% | $0 | 72 | 86, Warden | $737 | 0 |
| Two offerings | 100% | $0 | 79 | 96, Warden | $833 | 2 |
| Regular Tonic | 100% | $0 | 126 | 150, Warden | $1,240 | 16 |
| Escalating | 100% | $0 | 126 | 150, Warden | $896 | 32 |
| Regular Tonic | 75% | $0 | 126 | 150, Warden | $465 | 16 |
| Regular Tonic | 50% | $0 | 74 | 122, devoured | $38 | 6 |
| Regular Tonic | 50% | $256 | 126 | 151, Warden | $27 | 16 |
| Regular Tonic | 0% | $0 | 15 | 210, unfinished | $6 | 0 |

The regular full-rent run earned $3,100 in received ward rent against $2,328 of total town outlay. Even the 75% case repeated its entire order sequence. Escalation increased Tonic spending from $438 to $782. It preserved the full city and the same ending shift, but finished with nine crisis shifts left compared with 19. At half receipts on ordinary funds, 23 shifts went to waiting for income and the player never stood for office. The zero-rent case paid $462 in city expenses from $468 in opening cash and fresh pit receipts. It spent 185 shifts waiting for funds and never woke the Sleeper. The prepared half-receipts run could pay its expenses, but the lowest purse measured after an order's spending was $3. No run from this signed save worked for wages after arrival.

## The 1,024 other deeds

These counts include 124 to 128 buyable addresses out of the fixed 143 map cells, depending on the deed. Each row applies the same policy to every sampled founding.

| Ordinary purse | Receipts retained | Median addresses | Median final shift | Warden | All addresses and Warden |
| --- | ---: | ---: | ---: | ---: | ---: |
| No Chapel | 100% | 64 | 78 | 1,016 | 62 |
| Two offerings | 100% | 69 | 89 | 1,001 | 59 |
| Escalating | 100% | 108 | 147 | 704 | 179 |
| Regular Tonic | 100% | 126 | 165 | 1,016 | 1,016 |
| Regular Tonic | 75% | 126 | 169 | 949 | 947 |
| Regular Tonic | 50% | 46 | 179 | 39 | 8 |
| Regular Tonic | 0% | 11 | 210 | 0 | 0 |

The ordinary regular-Tonic policy finished with median cash of $979.50. It collected a median $3,210 in ward receipts and $212 from the pits. It spent a median $629 on 50 repairs and $500 on Tonic. Median offerings were 20 over five visits and 20 travel shifts. Filling the warehouse met a median seven Tonic stock refusals and zero Tonic cash refusals. The escalating schedule raised the median Tonic spend to $781.50 and stock refusals to 21. Its median ending purse was $643.50. The ordinary founding needed a median three town work shifts before all four workshop leases were secured.

All 62 no-Chapel completions and all 59 two-offering completions owned the entire buyable catalog by the time the Sleeper awoke. Natural awakening needs two qualifying wards in addition to sufficiently high agitation and four charters. The latest no-Chapel awakening occurred at shift 146. Regular Tonic secured 956 additional full catalogs after awakening.

With $256 of prepared cash, regular Tonic reached both goals on all 1,024 deeds at full or 75% rent, and on 99 of them at half rent. At half rent with ordinary funds, 466 campaigns were still unresolved at the study cap. With zero rent, every campaign was still unresolved at the cap on both purses. The prepared zero-rent policy bought a median 21 addresses despite the head start. Its additional holdings and every campaign expense are counted even where the ending remained unfinished.

## Reproduce

From the repository root, run with Python 3.12 or newer and a C99 compiler.

```sh
python3 -B acceptance/undertaking-balance/chapel/run.py
```

The runner checks the R8 ROM and signed SRAM hashes. It builds the pinned model commit in a temporary directory. It compares the complete order sequence signature, clock, outlay, territory and ending with a build using the original receipts code in every full-rent run. Its separate gate replay checks the required Chapel location, an awake Sleeper, a Tonic in hand, and expiration after a verified T28-to-T33 offer. Refused orders preserve money, clocks, holdings and inventory. The native host verification covers 14,448 replays, including 8,256 matched to the original receipts code. The named deeds are 51A7, EC1C, FD10, 0045, 66D5, 0000 and FFFF. The sweep uses 1,024 additional deeds from the 16-bit space with odd stride 40,503 starting at `0x9E37`.

For a transaction trace on the saved deed, use `--trace signed repeat 0 100`. Substitute a hexadecimal deed in place of `signed` for a fresh game. The last two arguments are extra cash at arrival and the ward receipts percentage. Zero in a milestone field means the run did not reach it. A run at the 210-shift study limit with no ending is unfinished. In the CSV, ending codes 0, 1 and 4 indicate unfinished, Warden and devoured. Recorded purchases, money and upkeep remain in the results even if the player misses the summit.

[Named and signed cases](representative.csv), [seed summaries](results.json), [Chapel boundary checks](gates.csv).
