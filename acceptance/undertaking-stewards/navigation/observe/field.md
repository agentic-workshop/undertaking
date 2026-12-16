# Build 002 field controller witness

`field.py --rom <linked ROM> --output <directory>` runs the A Spare Hand journal at Nine Bells with PyBoy. It records each native button press and its settled endpoints in `report.json`, with ROM, symbol and journal hashes. Named LCD captures sit next to the report. Pass that report to `navigation/model/check.py build` with the other reports for the same ROM.

| Site | Observed route |
| --- | --- |
| Lift, (10, 4) | Start opens Journal. B returns to the same live reticle and lens. |
| Staffed drill, (7, 8) | Inspect Cutting opens the drill panel. A opens its `[i] Crews` link to Staffed machine. B restores the inspection pixels, then the focused Inspect Cutting row, then the original reticle and lens. |
| Surface, (12, 4) | Build opens its palette. Start opens Journal, whose Back restores the focused turret row. A reviews the $16 order. B cancels to the same palette pixels, then restores the Build row and the original reticle and lens. The quote and its cancellation preserve the mine till, clock and works. |

The model uses `FIELD_INFO` for the inspection and `FIELD_BUILD` for both construction views. The report carries each view's native interaction code, viewport origin and focus. The construction palette and unsigned quote have distinct interaction codes.

`FIELD_PAUSE` remains a generic field FSM state. In Hours, `ui_input()` handles Start before the generic `active_input()` pause branch. For an eligible working mine, `hours_field_open(FIELD_GUIDE)` succeeds and dispatches to `PG_GUIDE`. The guard checks the field and working condition, campaign readiness, absence of an ending, and ownership of the current active pit. The two successful native Start probes witness this branch. The generic pause still exists when Hours interception does not handle the input. This report covers the live mine route. [Field input](../../../../mine/src/ui.c), [Hours field dispatch](../../../../mine/campaign/hours/field.c), [Mode declarations](../../../../mine/src/fsm.def).
