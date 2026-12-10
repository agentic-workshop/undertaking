# Mine Works state-machine replay

Run `make -C mine model model-replay` from the project root to validate the complete transition table and replay traced production tests. Run `python3 mine/tools/model/replay.py --check` to verify this archive against the current model and sources. Set `MINE_HOST_CC` to select the host compiler, which defaults to `clang`.

`runtime.tsv.gz` contains events emitted by the production code during unit and scenario tests. Each row records the machine, prior state, event, result, and transition ID. A hyphen records an undefined pair that preserved its prior state. `table-fixture.tsv.gz` checks modeled transitions and undefined pairs systematically. `summary.json` records both results, per-test trace counts, any edges the production tests did not observe, and compiler and source identities.

`manifest.json` exposes the guards, outcomes and linked events to the browser preview and carries the SHA-256 of the production transition definition. The generated diagrams show the same rules. [State-machine reference](../../../references/mine-works-state-machine.md) · [Scripted mine snapshots](../model-snapshots/README.md)

Production tests matched 172,805 transition records with zero undefined events. They exercised 103 of 116 modeled edges. The exhaustive fixture exercised all 116, including the remaining office entry points and guard outcomes listed in the summary. [Replay summary](summary.json)
