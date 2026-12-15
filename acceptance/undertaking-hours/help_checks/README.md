# ONO-219 | Contextual help and Back

House of Hours candidate `187d1f27` passed 3,807 contextual help opens and exact returns on the CGB emulator. The signed journey and seeded extrema exercised 1,478 sections with 15,288 pad presses. No help visit changed campaign or simulation bytes. The save routine was never called and the 8 KiB cartridge SRAM image remained zero.

| Replay | Sections | Help returns | Pad presses |
| --- | ---: | ---: | ---: |
| [Signed deed](live.json.gz) | 42 | 238 | 1,034 |
| [Vacancies and low values](low.json.gz) | 633 | 1,291 | 5,344 |
| [Full estate and high values](high.json.gz) | 803 | 2,278 | 8,910 |

ROM SHA-256 `187d1f27d3e969b6afba408494f3d19f46f73347c74b49ab2e47aa4f8c1ed2af`

Symbol SHA-256 `5a1884eaaa8f071912537be58850046d3b623181f3be4d958bd5a40119edfce3`

Run with Python 3.13 and PyBoy 2.9. Use the House of Hours battery cartridge and its matching `undertaking.noi`.

```sh
rom=mine/build/campaign-hours/undertaking.gbc
for profile in live low high; do
  python3 -B acceptance/undertaking-hours/help_checks/replay.py \
    "${TMPDIR:-/tmp}/hours-help/$profile" --rom "$rom" --profile "$profile" --strict-topics
done
sh acceptance/undertaking-hours/sheets/check.sh
python3 -B acceptance/undertaking-hours/glossary/check.py
```

`live` signs a fresh deed and uses pad inputs throughout. It reads the entire Codex index, leases a ward, recruits and posts Inez Shaw, then follows the sheet trail from proprietor through ward and workshop to officer. It reverses the trail with B.

`low` and `high` seed the campaign and entry bookmark before each applicable test. The cartridge processes all subsequent Down, Right, A and B input. The sweeps cover the 30 sheet references, onsite and remote readings, and supporting books. Fixtures include vacant and deceased officers, zero and capped totals, damaged holdings with and without protection, gains and losses, all patents at ranks 0 and V, both tactical-kit tabs, sealed and resolved cases, and all four ending states. The low fixture also buys a patent, equips a skill, sets a coal bid and withdraws it. It reads help on each receipt.

Each link must render its `[i]` symbol at the option's native pixel coordinates. A opens the matching article. B must restore the exact page, reference, tab, leaf, cursor, scrollbar, earlier bookmarks, text and menu pixels. The packed campaign and simulation bytes must match at entry, article and return. A hook counts calls to the cartridge save routine. The whole SRAM image must remain zero when the run finishes.

The compressed results contain the pad inputs, each opened topic and source position, article text, state-specific sections visited, semantic findings, and cartridge and symbol hashes. Native 160 × 144 PyBoy captures show [the quarter article](quarter-article.png), [its focused return](quarter-return.png), and [the rank-zero](haulage-zero.png) and [rank-V](haulage-max.png) patent articles. Pixel placement was assessed in emulator output.

The host sheet fixture reported 175 chunks, 563 information returns and 149 px maximum ink. The host glossary fixture checked the 155-entry index, all 144 patent/rank combinations and 72 heirloom views across sealed, due and awarded states. Maximum glossary ink was 150 px.
