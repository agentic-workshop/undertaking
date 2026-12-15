# ONO-235 · The Court of Appeal

From **Select → Deed → Court of Appeal**, open a petition. The Witness tab identifies the claimant, the original verdict, the supporting investigation and the place of hearing. The Ruling tab compares the two sentences. Neither opens a new mandatory step on the way to the Council.

There are four hearings at Inkwell and Ashgate gaols and four at the Upper Survey House. The [eight hearings](model/README.md) give all eight institutions a petitioner. The production model checked both earlier verdicts and both rulings in each hearing. It refused an incomplete file, the wrong place, a short purse, full stores and a repeated order without taking a fee or a quarter.

## Nella Venn’s appeal

On deed `51A7` the [sealed file](pad/sealed-appeal.png) was waiting for Corda’s evidence. I took the ferry at Dove Relay and brought his testimony from *The Six Coats* to Saint Orra. At shift 17, the same bakehouse hand gave a different account under each earlier decision in *Bread on the Tally*. In the [coin branch](pad/public-witness.png) Nella kept the widow’s blue slips. In the [guarantee branch](pad/private-witness.png) she rubbed out the baker’s new price.

| Earlier decision | Order and receipt | Fee | Award | Pit Union | Exchange Bank | Cash after | Loaded file |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| Wages in coin | [Commute](pad/public-commute.png) | $4 | 1 Tonic | 73 → 79 | 50 → 46 | $57 | [Stayed closed](pad/public-commute-filed.png) |
| Wages in coin | [Uphold](pad/public-uphold.png) | $6 | 2 Glass | 73 → 69 | 50 → 56 | $55 | [Stayed closed](pad/public-uphold-filed.png) |
| Guarantee the baker | [Commute](pad/private-commute.png) | $6 | 1 Tonic | 63 → 69 | 50 → 46 | $57 | [Stayed closed](pad/private-commute-filed.png) |
| Guarantee the baker | [Uphold](pad/private-uphold.png) | $4 | 2 Glass | 63 → 59 | 50 → 56 | $59 | [Stayed closed](pad/private-uphold-filed.png) |

The [register](pad/gaol-register.png) and [ruling](pad/ruling.png) identify both cases. Each controller branch opened both quotes, visited the Codex from each, cancelled the first, then signed the other. The signature cost one quarter. All four journals survived a fresh emulator boot. Each closed file retained its order, claimant, standing and goods. No second signature was offered.

## Reproduce

[Journey source](../journeys/play.py) and [controller archive](../journeys/journals.zip) cover both original files, the trip to the ferry, four sentences and four subsequent cold boots. Run the following from the repository root with PyBoy and the Hours build.

```sh
python3 -B acceptance/undertaking-hours/journeys/play.py "$OUT" --rom mine/build/campaign-hours/undertaking.gbc
sh acceptance/undertaking-hours/appeals/model/check.sh
```

These readings come from cartridge `2aee0694`, with matching browser decisions in the [offline replay](../qualification/player/preview09.json). The seven other hearings were exercised with controlled model states. These checks do not establish physical cartridge behaviour.
