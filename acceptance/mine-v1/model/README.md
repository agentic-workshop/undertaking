# Mine state-machine replay

Run `python3 mine/tools/model/replay.py --check` from the project root to rebuild
the instrumented production sources, run the host suites, validate their traces
and compare the resulting files with this archive. Omit `--check` to regenerate
the archive. Set `MINE_HOST_CC` to select the host C compiler, which defaults to
`clang`.

`runtime.tsv.gz` contains events emitted by the production FSM during the host
unit and scenario tests. The test order and row counts are recorded in
`summary.json`. Each row contains machine, prior state, event, resulting state
and transition ID. A hyphen identifies an undefined pair that leaves the prior
state unchanged. Some tests exercise runtime code without emitting an FSM event.

`table-fixture.tsv.gz` contains systematic transition-table queries and is kept
separate from runtime observations. `manifest.json` identifies the shared model
and its guards, outcomes, linked events and simulation stage order. The summary
reports edge coverage for both traces, names unobserved runtime edges and records
the compiler and replay input hashes.
