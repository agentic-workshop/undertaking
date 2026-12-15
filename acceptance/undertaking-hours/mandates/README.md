# Living mine plans

House of Hours v7, ONO-184. The fixture also exercises the production model cases in ONO-223. The four policies read the same mined stock, packed excavation, lighting, rails, machinery, workers and fuel as the field. Each shift can approve one native construction or repair per signed plan, then the next survey checks the live ground again.

## Production model

Run from the repository root.

```sh
sh acceptance/undertaking-hours/mandates/check.sh
```

[Host fixture](host.c) and [recorded output](host.txt). The test compiles the actual campaign and mine model with a packed host layout. It substitutes display I/O only. It stages some conditions directly, including exhausted seams, an unreported loss, a full machine register and a broken lift.

| Scenario | Observed result |
| --- | --- |
| Initial thrift, deed `51A7` | The owner paid $2 for one valid cut. The full route quote was $23. The pit's till and lifetime spending meter stayed fixed. The former warrant returned closed. |
| Disturbed thrift, deed `51A7` | A depleted face changed the plan from column 12 to 13. Once the founding drill's haulage cleared, the newly connected rig inherited the one retained hand and restarted the dry claim. |
| Existing excavation | A real neighboring gallery broke the required rock partition on the preferred path. The survey stopped before any debit or installation. |
| Aquifer and hard rock | Drainage I opened a path to a stocked aquifer seam. Hard rock remained closed at Drainage V. |
| Authority and fault | Revocation, reassignment and an unseen death stopped work. The loss appeared on delivery. A paid lift repair restored service and high risk sent Protection to a staffed $16 watch tower. |
| Costs and capacity | The House floor, pit reserve, mandate cap, arrears, absent worker, cold bunker, full machine register and empty stock each returned the corresponding refusal. |
| Research and equipped skill | Second Survey reduced the same prospective fuel shaft from $6 to $4 with Survey II already in place. |
| Two distant claims | Red Pit earned a staffed coal drill at (8, 12) in six shifts for $27. Deep Pit earned a staffed heavy drill at (14, 24) in nine shifts for $61. Both extracted in the live campaign shift loop. The isolated planner pass compared the returned Home Pit's actual simulation and terrain byte for byte. The clocked pass also checked that the Home Pit continued consuming its own seam. |
| Seed variation | All 256 initial orders across 64 deeds had legal first actions. Yield and Thrift differed on 52 deeds. Fuel selected actual coal on every deed. |
| Native text metrics | Both book cards and every review mode fit the cartridge's actual typographic widths. |

The changed sources passed the strict host syntax check. Estates also compiled without the Hours flag in both legacy configurations. Standalone GBDK compilation placed the final planning model in 6,570 bytes in its assigned bank.

## Native LCD replay

The [replay source](replay.py) and [recorded controller run](lcd/results.json) target the House of Hours ROM with SHA-256 `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`. In 1,641 emulated LCD frames the run completed the opening loan and repair, earned cash, hired a worker, opened the mine plans, backed out of the quote with no charge, then signed the same order. Its charged cash and recorded expense agreed exactly.

```sh
python3 acceptance/undertaking-hours/mandates/replay.py /tmp/hours-mandate-replay
```

[Plans page](lcd/plans.png) · [Quote](lcd/direct-survey.png) · [Receipt](lcd/paid-instruction.png) · [Work order](lcd/work-orders.png)

That cartridge predates the final forecast correction for neighboring cavern cells and the check of actual boiler heat. The recorded production model covers the revised source. The remote scenarios use the host model. Physical handheld and browser play were outside this evidence run.
