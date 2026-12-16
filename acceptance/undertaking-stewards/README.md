# Undertaking Build 002

**Release** · `07faf1b9` · `undertaking-002@r4` · ONO-317 to ONO-333

[Download the play kit](release/Undertaking-Build-002-07faf1b9.zip?raw=1) · [Try the offline player](release/Undertaking.html?raw=1) · [Controller & Field Guide](release/Undertaking-Build-002.pdf) · [Game Boy Color ROM](release/undertaking.gbc?raw=1)

## Start with a player goal

Open [Player Journeys](release/Player-Journeys.html) and choose **Open blind playtest**. The [observer sheet](journeys/PLAYTEST.md) lists the same cases. Each one gives the player an objective and the starting position. The route stays hidden until the player asks for it. The field guide explains the controls. The book shows exactly what the tested inputs did and what changed in the game.

Export your own House before importing a practice save. Importing restarts the player. Saving during practice can overwrite the stored House. Use **Guide & journal** in `Undertaking.html` to export and import `.sav` files.

| Try this | What to look for |
| --- | --- |
| [Fund a patrol](release/Player-Journeys.html#playtest/fund-patrol-after-vault) | At Nine Bells, build a pay chest vault and hire a patrol. Can you keep the next payroll covered? |
| [Renew a patrol](release/Player-Journeys.html#playtest/red-abbey-patrol-lifetime) and [Resolve a payroll strike](release/Player-Journeys.html#playtest/red-abbey-payroll-strike) | Start from the same Red Abbey journal. A paid crew uses the second check on schedule. A strike stops the countdown. |
| [A steward at work](release/Player-Journeys.html#playtest/steward-builds-while-away) | Can Cato put a connected drill in Red Abbey while you work at Nine Bells? Return after saving and powering off. |
| [First income](release/Player-Journeys.html#playtest/nine-bells-first-income) | From a new deed, follow three $30 sales. Check wages, the bank’s share and the mine till before and after payoff. |
| [Lend to Eberl](release/Player-Journeys.html#playtest/lend-to-eberl-and-collect) | Read the $37 repayment and $11 profit beside the $80 change in House cash. |
| [Replace a loan](release/Player-Journeys.html#playtest/replace-city-loan) | Recover from a refused second loan. Check that declining a settlement leaves the debt alone and that the next signature pays it once. |

## Patrols and permanent works

At the mine, open **Service & patrols** and press **Right** for **Protection**. Choose **Hire patrol $12** or **Permanent works and gear**. You can also hire directly from the risk forecast. You can reach the forecast from **Holdings → the mine → Steward**. If you are away, visit the mine to buy cover. A patrol covers two risk checks there. Quiet checks use cover. A stopped mine keeps its remaining check until work resumes.

**Permanent works and gear** offers a choice within each pair. The $18 pay chest vault reduces Crime. The $16 Wage court reduces Politics. Build either one and the other becomes unavailable at that holding for the rest of the game. You can make a different choice at another mine. The [paired work checks](navigation/patrol/) test both options for each of the six pairs.

## Steward work

Choose **Core → Work → Plans and budget**. **Safer mining** favours shallower routes with good light. Read the job before signing. Your steward can choose a gallery when it is safe to dig. A one-project order ends after the planned work. A standing order can survey again, extend the mine or repair damage until the total authorisation runs out. The steward needs a post at that mine, a funded House and a spare hand for new machinery. Staff and fuel bids remain separate decisions. You can stop an order and keep the finished equipment.

The original cartridge already performed real construction under a single project. In [the new trials](trials/NATIVE-RESULTS.md), Standing Yield sold 160 new ore in 60 shifts at Nine Bells. With the same $4 coal bid a single Yield project sold 122, and the mine with no order sold 55. This result depends on the mine, crew, funds and fuel. The [baseline](baseline/), [boundary checks](planner/), [instructions](instruction/) and [model runs](trials/MODEL-RESULTS.md) show where orders fail or stop.

## Review the navigation

[Menu atlas](release/Menu-Atlas.html) · [Design review](navigation/) · [Playtest notes](playtests/) · [Test scripts](journeys/) · [Qualification](qualification/)

The map is a labelled transition system. A state includes the current screen, subject and position plus the remembered caller when available. Each edge represents a controller input. In **Compare**, look at **Risk and upkeep** on Build 001 and Build 002. In **Coverage**, select the Red Abbey patrol goal and choose **In map** beside any recorded move. The [model specification](navigation/model/) explains the checks and limitations.

## Reproduce the checks

The [developer test ZIP](release/Undertaking-Build-002-07faf1b9-developer-tests.zip?raw=1) contains the scripts, linked game and required test fixtures. Extract it and use a Python environment with PyBoy and Pillow. In `Undertaking-Developer-Tests` run this command with a new output directory.

```sh
python3 -B run.py --out results
```

Add `--browser` for the offline player and the book. This needs Node.js, Python Playwright and its Chromium browser. The observed versions were Python 3.13, PyBoy 2.9.0, Pillow 13.0.0, Playwright 1.66.0 and Chromium 151.0.7922.34. See the [developer instructions](release/portable/README.md) to select a particular objective.

For a **source checkout**, set `GBDK_HOME` to the installed GBDK directory. Use GNU Make, Node.js and the same Python environment. The full suite also uses a C compiler, FFmpeg and the browser dependencies. Run from the checkout root.

```sh
make -C mine HOURS=1 campaign-hours-check
tests=acceptance/undertaking-stewards
quick=$(mktemp -d)
python3 -B "$tests/verify.py" --flows --browser --out "$quick"
```

This runs eleven related suites and writes `flow-proof/Player-Journeys.html`. Run the remaining qualification and the comparison on a fresh directory. The signed Build 001 model is in the [checks archive](release/Undertaking-Build-002-07faf1b9-checks.zip?raw=1).

```sh
out=$(mktemp -d)
unzip -p "$tests/release/Undertaking-Build-002-07faf1b9-checks.zip" Checks/proof/signed.json > "$out/signed.json"
python3 -B "$tests/verify.py" --out "$out" --jobs 3
python3 -B "$tests/verify.py" prove --out "$out" --signed "$out/signed.json"
python3 -B "$tests/verify.py" review --out "$out"
```

The full run adds six menu sweeps, comparison to the signed evidence, native replays of the projected order cycles, and the offline atlas. A shorter run leaves unsampled pages and controls visible as warnings. Check the [scope and results](qualification/README.md) before drawing conclusions from a missing route.
