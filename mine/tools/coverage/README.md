# Native mine host coverage

Run from the project root with Python 3.9 or newer and matching Clang, `llvm-cov`, and `llvm-profdata` tools. The runner resolves the Apple command-line tools through `xcrun` on macOS. Elsewhere it uses the corresponding commands on `PATH`.

```sh
make -C mine test
make -C mine coverage
python3 mine/tools/coverage/run.py --self-test
python3 mine/tools/coverage/verify.py
```

`make coverage` requires at least 90% of executable lines and 90% of branch outcomes across the complete production inventory. It also requires every discovered test and inventoried scenario to pass. It returns a nonzero exit status when the inventory differs from the production tree, a runtime file lacks instrumented executable code, a profile is missing, LLVM's measured denominators differ from its empty-profile baseline, or one of the totals misses the threshold. LLVM measures true and false outcomes of each source-level decision, including the individual conditions in short-circuit expressions. The gate sums counts before dividing and uses the unrounded ratios. A module with no executable decisions reports a zero branch denominator. The whole runtime must contain instrumented branches.

The [inventory](inventory.json) lists the compiled first-party game sources and their headers. The runner instruments the same production objects for every test and merges the LLVM profiles into one aggregate report. It compiles the generated asset files with instrumentation and exempts them only while they contain const data and have no executable coverage map. It excludes test programs, GBDK doubles, build and authoring tools, and the external GBDK SDK from the denominator. Headers and macro definitions with instrumented code contribute to the totals. Declaration-only headers have no executable denominator.

The suite compiles real `game.c`, `main.c`, `hal.c`, and `render.c` against GBDK device doubles. It renames the cartridge entry symbol in the host build and selects the finite-loop predicate with `MINE_HOST`. The native HAL's unconditional loop sentinel comes from the target-only preprocessor path. Hardware timing, the GBDK library itself, and the target compiler's machine code require cartridge-level verification.

## Scripted scenarios

| Fixture | Inputs | Checked transitions and consequences |
| --- | --- | --- |
| `interruption_test.c` | Default seed, held Right at boot, pad menu navigation, 40 ticks without steam, seven ticks with steam and no freight, and resumed game frames | Right repeats through the real session loop. A locked upgrade, and refused drill and duplicate rail requests, preserve a loaded lift, accounts, machine count and site revision. Steam loss holds the lift while fuel and wages continue. Carrier loss holds freight with steam available. The same grade-one load passes through crane and truck and pays once. Pad orders cut a tunnel, install a lamp and charge once for the rail. The mine office pauses the clock, holds the viewport fixed, keeps the two-row HUD in place, shows zero supply in compact numerals, and returns to the surface. |
| `deep_exchange_test.c` | Seed 2, shallow sales, research and construction at depth 56, capped hostile waves, repairs and the arc upgrade | Heavy construction is locked before research and route placement. Shallow sales buy extraction. Threats damage and disable the grade-three drill with cargo in transit. Repair restores operation, and the recovered load sells at the grade-three price. Sales fund Gunnery and a two-cell arc placement. The arc clears threats, and the protected drill continues delivering. |
| `development_test.c` | Seed 3, the same pilot proceeds spent on two legal routes at depths 20 and 24, then a repeat of the western route and a seed 4 geology comparison | Each accepted order charges its quoted price once. Refused orders preserve geology, equipment and ledgers. Six ore from the western drill sell for $30 and six from the eastern drill sell for $48 after passing through cart, lift, crane and truck. The two routes choose different stations, and replaying the western inputs reproduces its state. |
| `drill_recovery_test.c` | Seed 2, steam and labour interruption, hostile attack, financed repairs, and exhausted ore | Combat disables an unpowered live drill. Paid repairs recover it into no-power, blocked, or running state according to services. A drill with no deposit returns to idle after labour is restored and again after repair. |
| `traffic_stress_test.c` | Seeds 0, 1, 2, 20903 and 65535, replayed twice for 1,800 ticks per seed with overlapping steam and road interruption schedules | The guaranteed starter and backup routes compete for service. Sales fund haulage and cart upgrades, and repeated hostile waves reach the entity cap. Repairs, deferred costs, cargo conservation and sale totals remain consistent under repeated faults. Ending balances, ore and wave results match on replay. |
| `zoom_flow_test.c` | The same pad orders in overview, detail and a shift that switches between them | A locked upgrade changes no accounts, ore, terrain, or equipment. Tunnel and lamp orders each debit their quoted price. All three routes reach the same simulation state, terrain, ore and building footprints at tick 80. |

The fixtures advance the real clock, placement, freight, power, combat, research and UI transition code as their inputs require. The test doubles supply pad input and VBlank, record tile and sprite writes, and inject service availability into the published simulation tick boundary. Fixtures verify displayed tiles and viewport registers where the effect concerns the screen. Unit tests run against the same runtime objects and add coverage of individual modules and edge cases.

## Evidence

The runner writes `mine/build/coverage/summary.txt` and `gate.json` with raw counts and the gate outcome. `inputs.json` records the exact inventory, SHA-256 hashes, compiler version and flags. `executables.json` lists each passing program and binary hash. `commands.log`, `versions.json`, `baseline.json`, `coverage.json`, `coverage.lcov`, `llvm-report.txt`, `llvm-lines.txt`, and the raw and merged LLVM profiles preserve the instrumented result. `test-output/` contains the seeded event and checkpoint traces. This LLVM data is the native report format for the instrumented host compiler.

`verify.py` builds temporary fixture programs and exercises the same public command. It confirms independent rejection for low line coverage, low branch coverage, a missing runtime file, and an extra runtime file. It stages the real mine with its steam interruption suppressed and checks that the loaded-lift assertion fails. Other runtime mutations omit the shaft extension debit, skip the panel's unfolding phase, allow cuts without rock above, shorten a projectile's flight, and bypass the title on cold boot. A zoom mutation removes cash whenever a scale switch succeeds; the zoom flow rejects the resulting difference between otherwise identical routes. Each fails its associated fixture. The outcomes and failing replay logs are saved in `mine/build/coverage-checks/`.

Run the gate and negative checks on stable inputs before archiving the result.

```sh
make -C mine coverage
python3 mine/tools/coverage/verify.py
python3 mine/tools/coverage/archive.py
```

The archive defaults to `acceptance/undertaking-zoom/coverage`. Use `--out` to select another new directory. The command requires a passing gate, complete negative checks, unchanged inputs, and a new archive directory. Its manifest hashes every archived evidence file.
