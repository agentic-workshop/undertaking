# First shift controller playtest

UNDERTAKING Build 001, deed `51A7`, cold-start Game Boy Color ROM in PyBoy 2.9.0. Role was a 15-year-old who plays management sims and is new to UNDERTAKING. The first main run kept the default Tutorial Off. A separate Tutorial On run checked Quill's opening. I used the cartridge's own help after trying the controls. All progress came from joypad input. I did not load a save, alter memory, or use an external guide.

The first drum was replaced and fitted, Core and Journal opened, and Nine Bells could be entered and left. Four noncommitted review paths were checked. Rail, fitting and a cash transfer returned to their selected rows without changing the displayed cash. The coal order was blocked at review and cancelled without changing the displayed reserve. No progression blocker was observed on this route.

## Chain of play

| Screen and goal | Expected and pressed | Actual result and friction | Evidence |
| --- | --- | --- | --- |
| Title and deed. Start my own mine. | A on Enter. Select for `51A7`, A to sign, Down and A to stay. | The deed disclosed seed controls and Tutorial Off. Staying opens the live pit with a tiny reticle over the lift, an icon-only HUD and no controls legend. Tutorial On gave a useful four-down, three-left route to the drill. Its first Down moved the highlighted inline link while the page marker remained 1/2. | [First reticle](01-first-reticle.png) |
| Live pit and first drum burst. Find out what broke and fix it. | Wait until the interruption, then choose Inspect the lift with Down and A. A to inspect. | Inez explained Pell's injury and the $64 split. Inspect returned to the bare reticle. A opened the lift pane. Repair displayed $64 and “Arrange a drum in the House.” A stayed on that pane, and Info separately confirmed 0/20 HP. B eventually exposed a House Ledger with bank directions. | [Drum burst](02-drum-burst.png), replay `inspect` |
| Credit trip and lift fitting. Spend only the quoted amount. | A on Ride for credit. Up from Pit Station, A to enter Exchange Bank, A to choose broken lift, A to sign. A to return. | Bank quoted $64 advance, $76 total due and one-quarter of sales. The result reported $52 paid and $54 in the till. “A to fix lift” encoded three presses from the reticle. A opens Lift, A previews $12, and a third A confirms. At review, B returned to Repair at $54. Confirming in a separate run restored operation with $42. | [Fitting review](03-fitting-review.png), replays `repair` and `repair-cancel` |
| Repaired reticle and Core. Find the global controls. | Select expected the command pane seen before the repair. Then Start to try pausing. | Select now opens full-screen Core, and Start there opens Journal. B returns to Core. Core's footer omits Start. On the bare reticle or in the framed Lift pane, Start instead opens Shift Paused. Down, A reaches House Journal from Pause. B returns through Pause to the original Lift pane. | [Core](04-core.png), [Journal](05-journal.png), [Tile pause](06-tile-pause.png) |
| Core Go and Nine Bells. Open my active mine and return. | Five Down, A on Nine Bells, two Down, A on Take command. B to return. | Both closed-padlock-looking icons lead to active actions. Take command opened the live reticle. B opened Inez's portrait House when the Core session originated at the reticle, or returned to Nine Bells when Core originated at portrait House. Going through Holdings, then Steward and Visit in person, also opened the Nine Bells page. B from that page dropped to the live reticle. Core's separate Mine commands route opened a framed pane whose B also skipped Core and went to live play. | [Take command](07-take-command.png), [Portrait House](08-return-to-house.png), replays `mine-from-house`, `holding` and `commands` |
| Reticle and Core. Read details and cancel an order. | A on Lift Info. On the drill tile choose Rail and press A, then B. In Core Work choose Coal orders, then Buy coal x4, and press A, then B. | Tile Info is a compact readout that returns to the selected row. The Rail review showed $4 and cash $42 → $38. The Coal review showed $8 but blocked the order at House $0 while the mine still held $42. Both B routes restored selection. Core's Mine works showed the two balances together and a $32 transfer review also cancelled cleanly. | [Rail review](09-rail-review.png), [Coal review](10-coal-review.png), replays `rail`, `coal` and `transfer` |

## Findings in priority order

| Severity | Observed behavior | Suggested change |
| --- | --- | --- |
| High | A player who learns **Select → Mine Command** before the fitting must discover **Select → Core** afterwards. The first repaired reticle exposes no prompt for the new hub. | Add “Select Core” to the first repaired reticle or to an immediate repair-success cue. |
| High | **B Back** from Core destinations can skip Core. **B** after entering the live mine can go to the portrait House or Nine Bells depending on the earlier entry route. | Restore the actual source pane and picked row, or label the destination at the transition if departure is intentional. |
| Medium | Core, framed tile menus and bare reticle treat **Start** differently. Core omits Start from its footer, and the reticle route inserts Shift Paused. | Put “Start Journal” on the full-screen menu path and label the reticle path “Start Pause.” |
| Medium | Inspect the lift returns to the unlabelled reticle. After the loan pays the supplier, “A to fix lift” conceals the open, review and confirm sequence. | Land on the repair row after inspection or the bank return. Keep the fitting review and give it an explicit confirmation label. |
| Medium | A closed-padlock-looking glyph before Nine Bells and Take command reads as unavailable, although both entries open. Holdings, Mine commands and Mine works also sound like routes to the same place. | Reserve the closed-lock glyph for unavailable actions and give the live mine an explicit Enter mine action. |
| Medium | The reticle has no control hint for A+B zoom. The pre-repair Zoom row helps, but is replaced by Core after the fitting. **Left/Right** changes tabs in Core while **Up/Down** chooses rows or follows links. | Put the zoom chord near the reticle and keep direction hints in the matching screen's footer. |
| Low | The active site has $42 while the Core header shows House $0. The blocked Buy coal review explains which account pays. The likely first read is that the player lost their starting funds. | Show both balances on the first mine-facing Core sight line and mark coal as a House expense on its order row. |

Seven issues were recorded, with two high, four medium and one low. The high issues were recoverable. The ten retained frames are 3× nearest-neighbor captures of the LCD. A clean replay of all 14 routes reproduced all ten retained images byte for byte.

## Replay

Run with PyBoy 2.9.0 and pass the baseline ROM and an output directory. Use `--route` to repeat an individual route and `--all-frames` to include intermediate checkpoints. The default writes the ten numbered evidence images. Scenarios open clean boots with the same selectable seed and print emulator frame counts.

```sh
python3 -B replay.py \
  /path/to/review/undertaking.gbc \
  /path/to/replay
```

ROM SHA-256 `6e8035b7847d1474acf489efd667ae7ebaa4ac840e2c9641a0a58f0804c0e1f6`.
