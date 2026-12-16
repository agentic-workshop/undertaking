# Core controller acceptance

Run against an Undertaking Hours ROM and its matching adjacent `.noi` file with PyBoy installed.

```sh
python -B acceptance/undertaking-edition/context/core/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/core-evidence
```

The replay starts from three existing battery journals and a fresh deed. It reads linked state and command operands to check the controller's actual destination and uses native Game Boy inputs for every route.

- The five Core tabs retain the same 36 row positions, labels and commands across the working field, mine books, both map lenses and their action sheets, terms, Definitions, holding statements, Security and the opening story.
- Every Core row opens from both an owned mine and Saint Orra. The Core and Exchange map Market forecast links open the same goods forecast. The remote pit pickers distinguish previewing a journey from opening a remotely usable book, target both owned pits, and show when an order requires an in-person visit.
- The arrival guide describes the opening city route. The original ledger and permitted reference material open before lift repair, and the other work and travel rows open lessons.
- Nine Bells' Dated statement opens at Accounts. Tap Back restores the selected Forecast row and then the selected Steward row.
- Selected rows restore after visiting Core and its destinations. Holding Back from inside an unsigned quote's nested Definition restores the most recent live map and leaves the quote unsigned.
- The Works office opens its own appointment picker and hiring hall link. Reviewing Ansel Beck's retainer and backing out leaves the vacancy open. Signing Inez Shaw's appointment fills the Works office while retaining her working post at Nine Bells. A signed retainer offers working post and House office appointments. Closing either unsigned appointment restores the same retainer.

The report records the ROM, symbols and journal hashes, per-context rows, controller inputs and capture hashes. Each route writes original 160 × 144 LCD captures alongside `report.json`. Browsing checks preserve balances, location, timers and tutorial flags, with the expected one-time Keeping order lesson and the explicitly signed shift, departure and appointment recorded with their routes.
