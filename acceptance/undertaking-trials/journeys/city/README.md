# Saint Orra ownership trial on the cartridge

Both PyBoy routes cold-boot the genuine [shift 11 journal](../../../undertaking-balance/pad/visits/shift-11.sav) for deed **51A7**. The House has **$277**, two signed working pit statements and zero city deeds. Each route signs its own terms when importing the version 5 journal. `control` signs with every trial off. `combined` signs with all five trials on, with caps of **2 Tonic per Chapel offering** and **$2 idle upkeep per ward per shift**.

The route buys the four workshops, studies once, sells eligible raw lots at the Exchange from shift 22, and buys the cheapest available connected block. It keeps the same policy for repairing wards, obtaining Glass, Coil and Seal, and budgeting return travel and extra time for the summit. It stocks up for each Chapel visit at the price expected for that visit. This can change purchase quantities and later opportunities across the two terms. Neither route returns to a mine, borrows, earns wages or sponsors a concession after loading the journal. All transactions use the Game Boy pad. The driver reads the cartridge’s plan buffer to choose legal frontages and validates each chosen price on the live deed card.

## Measured outcomes

Both routes held all **126 purchasable addresses** on shift **145** and kept them through the Warden on shift **150**. The catalogue contains four workshop leases and 122 block deeds. The calibrated combined terms left **$396**, compared with **$1,719** under the same policy with the trials off. Both finished with 19 shifts left on the crisis clock and four resolve. The combined finishing shift, holdings, cash, 28 Tonics used and $716 in upkeep matched the native ownership run for this journal. [Combined city plan](combined/city-before-election.png) · [Combined Warden](combined/score.png) · [Control Warden](control/score.png)

| Observed outcome | Control | Combined |
| --- | ---: | ---: |
| All purchasable addresses | Shift 145, $1,685, T24 | Shift 145, $386, T24 |
| Council election after $36 bond | Shift 147, $1,687, T22 | Shift 147, $372, T22 |
| Warden | Shift 150, $1,719, T19 | Shift 150, $396, T19 |
| Lowest settled purse | $121 | $107 |
| Raw lot receipts | $479 | $260 |
| Net ward cash received | $3,100 | $2,398 |
| Idle upkeep recorded by the wards | $0 | $716 |
| Chapel trips and offerings | 4 trips, 16 offerings | 4 trips, 16 offerings |
| Tonics bought and cost | 21, $438 | 35, $782 |
| Tonics paid at the Chapel | 16 | 28 |
| Recorded pad presses | 2,707 | 2,779 |

The fourth block in Engine Hall cost $7 in both routes. Its combined quote took idle net rent from $2 to $1 after $1 upkeep. Control rent stayed at $2. At the 21st block in Seal Court, the $8 deed quoted $4 idle net under the $2 cap. The control showed $6 rent. The purchase and precinct account show the same terms. Upkeep in the table is cumulative ward spending after subtracting the signed block and repair charges. Ward cash excludes upkeep and amounts still in the courier pipeline. [Fourth block combined quote](combined/fourth-block-quote.png) · [Fourth block control quote](control/fourth-block-quote.png) · [Mature estate quote](combined/mature-estate-quote.png) · [Mature estate account](combined/mature-estate-post.png)

Both routes entered Ash Chapel for the second visit on shift 99 with T10. The first offering took the combined charter from 11 to 9 Tonics and the control from 6 to 5. Both rose to T15 without spending a shift. Each charter bought 80 shifts across four visits and spent eight of those shifts making the round trips. Combined prices by visit were **1, 2, 2, 2**. [Combined offer](combined/chapel-2-quote.png) · [Combined after one offering](combined/chapel-2-first-offering.png) · [Control after one offering](control/chapel-2-first-offering.png)

At shift 22, the combined charter sold 23 Ichor for $216 against the Exchange shelf. The control sold 21 at a flat $19 for $399. The lot totals include the other raw sales on shifts 22 and 23. [Combined Ichor quote](combined/ichor-lot-quote.png) · [Combined Ichor receipt](combined/ichor-lot-post.png) · [Control Ichor receipt](control/ichor-lot-post.png)

[Combined ledger](combined/ledger.csv) · [Control ledger](control/ledger.csv) · [Combined address register](combined/addresses.csv) · [Combined proof](combined/proof.json) · [Control proof](control/proof.json)

## Play a saved decision

| Save | Combined terms | Control terms | Cartridge action |
| --- | --- | --- | --- |
| Fourth block | [SRAM](combined/fourth-block.sav) | [SRAM](control/fourth-block.sav) | Open D12, Orchid Gardens, from the city map. Compare its rent quote, then sign or decline the $7 deed. |
| Repeat Chapel | [SRAM](combined/repeat-chapel.sav) | [SRAM](control/repeat-chapel.sav) | Open Ash Chapel from the saved visit and make one offering. The clock gains five, with the visit’s Tonic cost visible on the card. |
| Council victory before the ascent | [SRAM](combined/before-ascent.sav) | [SRAM](control/before-ascent.sav) | Ride to the summit, choose Seal the Mountain, then pay the displayed offerings for the Warden or resist for the Empty Chair. |

Each `.sav` is an 8 KiB snapshot of the battery after signing through the actual cartridge journal. The cold-load test opens each snapshot twice, checks the persisted rule selection without signing again, and exercises both routes from the same bytes. Importing the original archive and loading a native version 6 visit are separate tests.

## Reproduce

Run from the repository root with PyBoy 2.9.0 and the 2/2 trial cartridge plus its matching `.noi` symbols. Select any new output directories. The `--rom` argument lets you point at a preserved cartridge and matching `.noi`. The proof files bind the actual ROM and source journal hashes.

```sh
export UNDERTAKING_TRIAL=1
city=acceptance/undertaking-trials/journeys/city
python -B "$city/play_city.py" /tmp/city-combined --rules 31 --chapel-cap 2
python -B "$city/play_city.py" /tmp/city-control --rules 0
python -B "$city/verify_city.py" /tmp/city-combined
python -B "$city/verify_city.py" /tmp/city-control
python -B "$city/verify_visits.py" /tmp/city-combined
python -B "$city/verify_visits.py" /tmp/city-control
```

`verify_city.py` replays the literal four-frame holds from a cold boot. It compares the LCD pixels, each saved battery and the final battery without loading the navigation driver or reading game symbols. `verify_visits.py` then opens the native saves from the title and exercises their advertised decisions. The [initial 3/3 profile](initial-profile.md) records the measurements from the earlier build. Both are emulator observations for this deed and opening journal.
