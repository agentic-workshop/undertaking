# ONO-089 · The House and travel

Run `node acceptance/undertaking-codex/house/check.mjs` at the repository root.
It measures the [16 articles](../../../mine/campaign/codex/entries/house/index.mjs)
with the cartridge face and runs [model.c](model.c) against the campaign host
sources in a temporary directory. Set `HOST_CC` to select a C compiler.

## Checks

All 36 leaves fit, including the Shaw portrait and train plate. The widest
body row occupies 139 of 150 pixels. **No dividend** opens Pit dividends.
Its first link leads to **Dated statements**, whose first link leads to
**Dove Relay**. All bodies are public and fixed. No House leaf has a second
version for an occupied slot or a pending event. The reader replay checks
the actual title screen separately.

| Deed | First pit | Saint Orra | Ash Chapel | Northwest city door |
| --- | ---: | ---: | ---: | --- |
| 51A7 | 23 | 17 | 30 | Glassworks |
| CAFE | 12 | 18 | 4 | Cinder Club |

Hex numbers start at zero in the upper left. Both maps have eight landmarks,
27 leads and a central Exchange. The four corners, pin and lease markers
come from `campaign/display.c`. The first street and mine tick 32 belong to
`house/story.c`. The shift numbers below belong to the later campaign.

## The delayed statement

The model sets the date and opening capital, leaves the first lift out of
service and leases Orphan Hill on 51A7. The East gallery and the ordinary
drill work the generated seams. At shift 30 the owner sets out for the next
pit. The dated report, cargo and cash come from `campaign/shifts.c` and
`campaign/letters.c`. No test writes a dispatch or changes the ore.

| Now | Report | Next mail | Ore on file | House | Salt |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 33 | 32 | 3 | 68 | $438 | 10 |
| 34 | 32 | 2 | 68 | $438 | 10 |
| 35 | 32 | 1 | 68 | $438 | 10 |
| 36 | 33 | 3 | 62 | $464 | 12 |

The six units sold for $30. Charges took $4. The $28 pit reserve remained
intact. The House received $26 and two Salt together at shift 36.

## The steward's bill

`campaign/estates.c` charges the House $8 to retain Inez. At a pit she has
authority 4. The model uses the same severity-four incident three times.
With $17 she pays $11 locally and leaves $6. A vacant post with $17 and a
staffed post with $16 both leave a fault and spend nothing. Only the first
run records a rescue. The Journal instructions follow `campaign/desk.c`
and `campaign/journal.c`. A rescue cannot sign a journal.
