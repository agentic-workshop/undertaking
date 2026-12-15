# House of Hours layout measurements

Run from the repository root.

```sh
sh acceptance/undertaking-hours/flow/layout.sh
```

The host check compiles the Hours controller, page builders, packed Codex and the production LCD row compositor. It generates the proportional face, 24 case dockets and Codex banks in a temporary directory. It requires a C compiler and Node. An optional path to a C fixture reuses the same host sources and fresh assets.

## Verified result

| Check | Observed |
| --- | ---: |
| Cards measured across 97 page types | 26,142 |
| Populated rows measured and rendered | 253,726 |
| Layout failures | 0 |
| Ware pictograms omitted to fit | 0 |
| Illustrated Codex leaves rendered in both disclosure states | 323 |
| Contextual help visits that returned to the same selection | 9,036 |
| Review tickets opened and cancelled with the same selection restored | 3,001 |
| Horizontal tab moves checked | 16 |
| Vertical chunk moves checked | 147 |
| Exchange lot signatures | 1,386 |
| Exchange refusals that stayed modal through another A press | 49 |
| Actual last-bell signatures that retained a receipt | 2 |

The Exchange test signs quantities 1 through 99 in both directions for all seven goods. The receipt retains the quoted unit prices, quantity, value and purse even after the shelves reprice. Combining A with a direction leaves the review unsigned. Combining A and B cancels it. The final-tick fixtures sign four sacks of coal and a 99-Seal lot at quarter three, check the resulting receipts, and dismiss each to the ending.

The layout fixtures cover four deeds, all 221 atlas positions, 20 stations, 190 rail pairs, all city cells, all 48 candidate identities, 12 occupied officer seats, 24 patents, all 24 case files at each stage, both verdict branches, 24 relics, 24 drill and tower posts, four endings, and three Sleeper identities. Synthetic ledgers expose long names, maximum balances, calendar rollover, late crisis, arrears, loss of service, empty stocks, full shelves and unavailable staff.

## Widest recorded rows

The script prints the worst row for every measured page type. The extent includes the left inset for left-aligned copy, or measures the full run for centered copy. Positioned Codex captions end at the last caption's right edge. Rows below 5-, 10- and 14-row illustrations, selected tabs, footer controls, choice rows and both ends of the vertical scrollbar are checked against the production compositor. Text has an allowance of 159 pixels on ordinary rows and 151 on scrollbar rows.

| Area | Page and row | Text or position | Extent in pixels |
| --- | --- | --- | ---: |
| Exchange | GOOD 6 | Shift 65535 House $65535 T33 | 150 |
| Trade book | TENDERS 7, Next tab | Opens in 6 shifts At today's ask | 151 |
| Finance | FINANCE 17 | A Choose B Back Sel House | 135 |
| Decision and recovery | CONFIRM 4 | 'Their seats are dry,' says Corda. | 151 |
| Filed outcome | NEWS 6 | The third crew leaves. One porter | 151 |
| Mine works | WORKS 6 | Shift 65535 House $65535 T33 | 150 |
| Crew book | CREWS 17, Stations tab | L/R Tabs U/D Read A Pick B Back | 149 |
| Council | COUNCIL 14 | [i] Signing wakes the Sleeper | 136 |
| Offices | OFFICE 7 | Holding upgrades cost $1 less. | 136 |
| Regional atlas | WORLD 16 | Change 2 shifts $65535 T33 | 150 |
| Town map | TOWN 15 | Glass Rents halted Support 0 | 151 |
| Victory and defeat | END 11 | You take the promised throne. | 134 |
| Final ledger | SCORE 13 | Lord Provost of Saint Orra | 124 |
| Context help | MANUAL 4 | Recurring costs for keeping works | 155 |
| Illustrated Codex | CODEX 11, entry 40 | Four positioned field captions | 157 |

Measured on macOS 26.2 with Apple Clang 21.0.0 and Node 25.9.0. The host substitutes the display I/O and art uploads. Visual composition on the emulator and on the handheld is outside this measurement.
