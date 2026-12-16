# Offline player and save checks

The [kit readme](../../release/kit/README.md) describes the entry page, its downloads and the four HTML players. Run from an extracted folder with local assets. The campaign keeps a separate browser storage key for its ROM. Use **Export .sav** before replacing a campaign save. A practice lesson, a visit and a journal takeover each run on their own copy.

| Test | Recorded behaviour |
| --- | --- |
| [Campaign](campaign.json) | Import a known battery, follow controller input, save and export the expected 8 KiB. Reopen the player. Existing House of Hours storage stays unchanged. |
| [Visit book](visits.json) | All 16 visits open. The copy exported without changing campaign storage. The browser reported no page errors or external requests. |
| [Decisions](decision-check.json) | All 22 branches opened with the correct picture. A mismatched target was refused. Closing early and reopening worked. |
| [Takeovers](handovers.jsonl) | Six live stops include the first natural wave, Cato's interview, a local offer and the second trial on the Empty Chair route. Each matched its RGB555 reference. |
| [Practice](../lessons-offline/browser.json) | Ten lesson starters. Keyboard, touch and simulated standard gamepad checks. |
| [Extracted ZIP](../../release/kit-qa.json) | Four screen widths, all six front-page destinations, the two PDF downloads and all 36 save files. Each save resumed on the matching native screen. Each export matched its input. The campaign copy stayed intact. |

The [binding check](../binding/README.md) compares every recorded screen and every signed journal before packaging. The checks here exercise the browser controls on the actual HTML files. [Screen capture helper](illustrate.py)
