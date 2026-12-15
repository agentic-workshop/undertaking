# House of Hours host qualification

Run from the repository root.

```sh
sh acceptance/undertaking-hours/qualification/host/run.sh
```

The runner needs Bash, GNU Make, Node, a C99 compiler with AddressSanitizer and UndefinedBehaviorSanitizer, and Python 3.10 or later with Pillow 10.1 or later for the strata atlas. Set `CC` and `PYTHON` to choose the compiler and Python interpreter.

Each suite compiles and generates its own temporary assets. The runner builds from the current Hours source without `mine/build/`. The journal suite imports the historical save fixtures tracked in this repository. The suite runs serially, prints a result for each check, and exits nonzero if any check fails.

List suites with `--list`. Pass one or more names for a focused run. Set `HOURS_HOST_VERBOSE=1` to show the fixture output even when a suite passes.

```sh
HOURS_HOST_VERBOSE=1 sh acceptance/undertaking-hours/qualification/host/run.sh clock journal statements
```

The checks exercise the model, journal, artwork exporters, row compositor and host fixtures for controller input. The balance and profession suites use one calibration and one held-out deed per chart plus the named deeds. For the larger cohorts, use the commands in the [balance study](../../balance/README.md) and the [profession study](../../campaigns/README.md). The cartridge, emulator, browser and hardware procedures have their own evidence records.

The launcher names 51 suites. `patents` runs the standalone purchase, migration and page fixture; `wet` and `research` run their focused page fixtures through the shared layout harness. `cases` validates the complete docket and generates all four story cycles, including Bell and Moth. `leaders` also compiles and calls the career fixture. All 51 passed against the release source. [Full sweep](../final/host.txt)
