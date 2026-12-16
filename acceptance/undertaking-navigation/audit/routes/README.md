# ONO-271 menu route audit

The RC1 evidence covers the integrated Hours ROM with SHA-256 `90a67c82f7ca3036e65a929cbe592f698a5a922cb06cd6458244d4bb2d512128`. The [LCD contact sheet](rc1/contact.png) shows the defects on native 160×144 output enlarged 2×. The [capture ledger](rc1/witnesses.json) records the linked symbols, journal turns, commands, renderer state and Album text.

| Finding | Native reproduction | Evidence |
| --- | --- | --- |
| Freight offer guidance is truncated in all three layouts | Resume public-council at Shift 50. Select → Trade → Freight tenders → Next → Read details. | Album row 7 hits its capacity and sets `U.invalid=8`. The LCD puts `as` on a line by itself in `At today's as`. `waybill.c` combines the offer clock with the price assumption on one row. [Reading](rc1/tenders-next-reading-quarter.png) |
| Empty Heirloom treasury hides its route to the Casebook and its tabs | Resume the Shift 4 journal. Select → House → Accounts → Heirloom treasury. Press Right to change from Bell to Stag. | `menu/orders.c` suppresses the Casebook button. On an empty tab the resulting automatic reading shows the current season in its body. Only the direction input reveals the other seasons. [Bell](rc1/treasury-first.png) · [Stag](rc1/treasury-second.png) |
| Full layout drops overwide subtitles | Resume the Shift 20 vacancy journal for Paths and the Marquis. For Paths, Select → House → Campaign objective → The three paths, then Down to the third Warden chunk. For the Marquis, Select → Trade → Letters of credit → The Marquis. For Pit Union, resume the Shift 14 petition journal and use Select → House → Politics → Reputation and patrons → Institutions → Pit Union. | The first prose line is used as the subtitle and exceeds the full-screen subtitle width. The affected text is `Each leverage spares one harm.`, `My grandfather built this town.`, and `Their support protects all wards.` respectively. Each sets `U.invalid=2`. [Paths](rc1/paths-warden-three.png) · [Marquis](rc1/finance-marquis.png) · [Pit Union](rc1/faction-pit-union.png) |
| Tutorial option looks like the adjacent sound toggle | Resume at Shift 4. Start → Options → Tutorial On. | A opens Quill's Tutorial. Its `Pause tips` command performs the toggle. [Options](rc1/tutorial-options.png) · [Tutorial](rc1/tutorial-hub.png) |
| Menu Layout omits the save instruction | Resume at Shift 4. Start → Menu layout. | The page builder supplies `Save your game to keep the layout on this cartridge.` The settings renderer displays the subtitle and buttons and drops those body rows. [Layout](rc1/menu-layout.png) |

## Coverage

The bounded native queues finished with 1,773 observed states across 77 named pages and 5,656 transitions. The 367 transitions to review cards and 16 Exchange quantity quote transitions produced no observed quote-identity, mutation or cancellation-focus failure. The [coverage summary](rc1/coverage.json) records page membership, individual journal hashes, stack observations and defect counts.

The [scripted routes](rc1/scripted-contact.png) open the save receipt, city block and approach, and chapel oath. A saved campaign at Mount Orra on Shift 33 reaches all three Warden rounds, the conclusion and the final ledger through the pad. Those routes produced no invalid render flags. All changes occurred in isolated emulator memory.

RC1 Core also missed some brief direction presses during the tab repaint. From the same Staff transition, a second Right press lasting five emulated frames failed at six of 25 offsets. The test reached Work at all 25 offsets with eight- and twelve-frame presses. The [capture ledger](rc1/witnesses.json) includes the exact wave phase and result at each offset. This measures emulator input timing.

## Replay

Run from the repository root with PyBoy and Pillow installed. Keep the candidate `.noi` next to the `.gbc`. The drivers write their evidence to the specified output directory. Each run loads its original journal from the repository and keeps the cartridge RAM in memory. The sweeps use the Journal Options control to turn automatic tips off when enabled and record those setup inputs. Candidates with linked Quill tips also run a separate Research witness with tips enabled, including a visit to a linked definition and exact return through B.

```sh
python3 acceptance/undertaking-navigation/audit/routes/witness.py \
  --rom /path/to/undertaking.gbc --output /tmp/undertaking-menu-witnesses \
  --scripted --tab-timing

python3 acceptance/undertaking-navigation/audit/routes/sweep.py \
  --rom /path/to/undertaking.gbc --output /tmp/undertaking-menu-sweep \
  --checkpoint civic --profile half --limit 1200

python3 acceptance/undertaking-navigation/audit/routes/layout_probe.py \
  --rom /path/to/undertaking.gbc --output /tmp/undertaking-menu-probe \
  --checkpoint court --profile full
```

The sweep traverses selectable commands, vertical continuation chunks, tabs, and the first reachable map selection. It waits for repaint and animation between presses and uses in-memory emulator snapshots to revisit a branch. The legacy RC1 tutorial popup uses Start to resume with tips off. Linked Quill tips on newer candidates use B to return. It verifies displayed focus, selectable labels, the renderer's invalid flag, quote identity, and exact cancellation focus. It opens unsigned review cards and Exchange quantity quotes. The report records faults and captures even when an audit run completes normally. On builds that expose `_menu_document`, every discovered unsigned review runs the form, terms, linked definition and cancellation checks before the graph samples contextual variants. The same replay checks Journey and the Petition, Routes and Costs tabs.

The separate layout probe assigns page, reference, tab and chunk directly in the Album. It rendered 855 cases over 89 entry IDs using the growth, public-council and petition journals. Direct entry exercises a page builder under an existing campaign. It supplies no evidence that the player can get to that page through the pad.

The bounded sweep samples four contextual variants per page, tab, chunk and mode. It excludes linked Definitions, the Codex and tutorial popups from its graph. Some records depend on ownership, the correct place, an earned privilege, a signed order, travel, a crisis or campaign conclusion. Their direct rendering fixtures do not establish that the gameplay prerequisite can be met. The scripted witness covers the Warden ending. Other endings and conditional progression have dedicated campaign journeys. In RC1, `CALL` and `HOURS_REVIEW` are reserved entry IDs. Candidates with linked Quill tips reuse `HOURS_REVIEW` for those lessons. `TERMS` is the Hours Menu Layout entry and `CLAUSE` supplies the remote city overview. The reused `HOURS_RECEIPT` ID is the field creature route covered by the field audit.
