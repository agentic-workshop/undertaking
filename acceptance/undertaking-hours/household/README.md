# ONO-238 · From the first hire to the Council chamber

Inez Shaw joined for $8, took the first mine and got the Fuel brief. A promotion to Lieutenant, appointment as Master of Works and the Metallurgy patent brought the Foundry Article within reach. One person could not sign for two offices. The House retained Mlle. Voss, seated her as Keeper of the Purse and appointed Shaw as regent.

## Politics at the mine

The review named [both sponsors](sponsors.png), the patent, the fee and the effect on rival standing. The controller opened the patent and hazard entries, returned from each, and [cancelled the first quote](preview.png). Cash, time, the recorded terms and the accounts remained unchanged.

| Filed state at Nine Bells | Darkness in 64 | Politics in 64 | Pit Union | Bank |
| --- | ---: | ---: | ---: | ---: |
| [Before signature](projected.png) | 16 | 4 | 73 | 50 |
| [Both sponsors serving](ratified.png) | 9 | 7 | 78 | 46 |
| [The Purse is vacant](vacancy.png) | 16 | 4 | 78 | 46 |
| [Voss returns](sponsors-restored.png) | 9 | 7 | 78 | 46 |

The [first signature](first-ratification.png) cost $10 and one quarter at shift 20. Cash went from $60 to $50. The [vacancy](missing-sponsor.png) stayed on file after a cold load. Restoring Voss resumed both provisions. Repeal cost no money or time. The [second ratification](second-ratification.png) charged $10 again and closed a shift with a $4 bank payment. The original support could not be collected twice. Lifetime receipts of $277 less $241 of expenses left $36.

## What service taught her

Shaw’s [Work sheet](prior-work.png) showed 25 XP, level two, Practical and Civic service. Mentoring I earned two XP per regency shift. After twelve shifts she had 49 XP, level three and [Chamber hand](veteran.png). Mine authority fell from 9 to 8. Regency rose from 6 to 7. Rail and Ward stayed at 7 and 5. The [veteran entry](veteran-entry.png) returned to the [same row](veteran-return.png).

Promotion to Captain cost $16. The House moved Shaw back to Nine Bells and signed another journal at shift 37 and three quarters. After the next cold boot the [Captain’s sheet](cold-veteran.png) still showed Chamber hand and authority of 9, 8, 6 and 8. The [Foundry Article](cold-article.png) remained in force. The House retained $34 from $313 of receipts and $279 of expenses. No new signature was required.

A second branch from the same shift 16 journal spent the available $39 on [Shaw’s Lamp Round](../flow/research/README.md). Both branches start in the field book under **House → A House patent**. The **empty office** and **veteran** visits put you at the two later decisions.

## Reproduce

The [service script](service.py) extends the shared [unmodified cartridge controller](../journeys/play.py). In the [journey archive](../journeys/journals.zip) follow `public-office → articles → vacancy → restoration → chamber → veteran → veteran-check` or `public-office → lamplight → lamplight-check`. Each stage starts with the previous 8 KiB cartridge image. The script reads values and asserts results without setting game state.

```sh
python3 -B acceptance/undertaking-hours/journeys/play.py "$OUT" --rom mine/build/campaign-hours/undertaking.gbc
```

[Candidate 09 browser comparison](../qualification/player/preview09.json) covers these branches and all four regular endings on the same cartridge. Separate model fixtures cover [all six dispositions](../veterans/README.md) and [the four articles](../articles/README.md), including reported and unreported loss of a sponsor.

## Release replay

The [final cartridge and browser](../qualification/player/parity11.json) repeated the career, sponsorship, vacancy, Lamp Round and promotion routes on `86c5c497`. The released visits are **A House patent**, **The empty office** and **A veteran’s post**. Launch an independent session from [House](../release/START-HERE.html#visit-vacancy). The [Red Abbey watch](../journeys/protection/README.md) follows a second appointment from the quoted odds through expiry of both patrol checks.
