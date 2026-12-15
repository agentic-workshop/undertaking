# ONO-204 · One House, a hundred journeys

[Play a saved visit](../release/START-HERE.html) · [Download the sixteen visits and cartridge](../release/Undertaking-Hours-86c5c497.zip) · [Controller records](journals.zip) · [Browser comparisons](../qualification/player/parity11.json)

Everything here descends from a single deed, `51A7`. Each branch starts with a cold boot of the same 2 MiB cartridge. The root signs a new House. Each child loads its parent's 8 KiB journal and compares the state before spending anything. Sibling branches offer the same decision under the same terms. The scripts move through the game with controller inputs. They read the emulated machine for observations and make no state edits.

| Playable moment | What to change | What happened on the recorded run |
| --- | --- | --- |
| [Below the lift](gallery/README.md) | Change Shaw's instructions or relieve the hand on a drill. | A survey found a western coal face. The owner worked the eastern ore gallery and posted four hands. The two working levels shared the same shaft. |
| [The cavern watch](depths/README.md) | Follow the copper drill into wave four or tunnel through water. | A naturally arriving giant fungus left the staffed sentry at 5 of 14 HP. The lift kept its health. Drainage I let the owner buy the western cut for $4. |
| [Two quiet watches](protection/README.md) | Compare a steward, a patrol and a permanent improvement. | Cato changed all four odds. Two quiet checks used the patrol. The shaft lamp rail kept 16 Darkness guard after a restart. |
| [A House patent](../flow/research/README.md) | Choose Lamp Round, then follow the study links. | Drainage I and Ventilation I used the entire $39. The other path kept money for the vote. |
| [The empty office](../household/README.md) | Remove one sponsor, then put her back. | Darkness moved from 9 to 16 in 64 and Politics from 7 to 4. Both moved back when Voss took the Purse again. |
| [Glass for White Stair](market/README.md) | Compare a two-pane sale and an Express booking. | The Exchange paid $28 in one quarter. Eberl paid $38 less a $3 fee for one shift. Freight raised local demand for two shifts. |
| [Bread on the Tally](../testimony/README.md) | Settle the same wages in coin or support the baker. | The witness changed her account at the gaol. The choice changed the fee for a later order. |
| [Three votes](../flow/council/README.md) | Stand, attend to two pits or let time pass. | The House had $120. The $36 bond left $84. The rite and a deliberate delay share the resulting ballot record. |

## What the records contain

`journals.zip` has one folder per stage. Its `index.json` relates each folder to its parent, ROM and symbol files. Every `trace.json` gives the button and frame, LCD capture hashes, state readings and ending if applicable. Each `book.sav` holds the two cartridge slots, including the latest committed one. A branch can change the world without saving. The preserved journal in those branches remains the starting book.

Two separate runs produced the same archive SHA-256, `fda65760459c7f3450cca040876f7542ba2bea434a43ed19a8ca10909f17e031`. PyBoy 2.9.0 ran 402,061 LCD frames with 25,536 recorded presses and 1,017 screen captures. Of the 100 boots, 14 end on final ledgers and 33 leave the parent journal byte-identical. The archive covers all 24 principal case files and all eight appeals in three venues across alternate branches. It does not require a single owner to pursue every file.

The [packed player](../qualification/player/README.md) independently replayed the full set. All 199 valid slot records matched. The whole battery matched on 99 boots. Only the fresh deed differed in unused space before either emulator had loaded a prior save. Every LCD matched in RGB555, including five one-frame offsets. The [archive checker](archive.py) verifies the journal checksums, capture hashes, lineage and both linked identities before restoring anything.

<details>
<summary>The election and five closing ledgers</summary>

From `deed → commission → leases → petition`, take either verdict into credit, office, production, Council and the election. The public branch also visits the Upper Survey House as Lord Provost. It can inspect the docket and the ascent without beginning a rite. The [three longer investigations](../testimony/README.md) account for nine further closing ledgers.

| Controller stage | Ending | Shift and quarter | Cash | Clock left |
| --- | --- | ---: | ---: | ---: |
| [warden](warden.png) | Warden | 53 + ¼ | $93 | 25 |
| [empty-chair](empty-chair.png) | Empty Chair through lost resolve | 52 + ¼ | $93 | 26 |
| [out-of-time](out-of-time.png) | Empty Chair through delay | 78 + ¼ | $153 | 0 |
| [usurper](usurper.png) | Usurper | 55 + ½ | $107 | 23 |
| [ascendant](ascendant.png) | Ascendant | 53 + ¼ | $98 | 25 |

</details>

## Reproduce

The first two commands below need only Python. Replay requires PyBoy 2.9, NumPy, Pillow and the generated Hours headers and symbol table. Use a new directory for each run. Keep the linked `.noi` beside the ROM. Full browser replay uses the local Chromium binary with Playwright.

```sh
a=acceptance/undertaking-hours
work=$(mktemp -d)
python3 -B "$a/journeys/archive.py" verify "$a/journeys/journals.zip"
python3 -B "$a/journeys/archive.py" restore "$a/journeys/journals.zip" "$work/recorded"
sh "$a/journeys/run.sh" "$work/replay" "$a/release/undertaking.gbc"
cmp "$work/replay.zip" "$a/journeys/journals.zip"
python3 -B "$a/qualification/player/parity.py" --rom "$a/release/undertaking.gbc" \
  --chromium "$CHROMIUM" --journeys "$work/replay" --out "$work/browser" --all-endings
```

The [field book selector](visits.py) binds a preview to its own stage or an immediate child that loaded those exact journal bytes. The comparison routes are emulator runs on the [released playtest image](../release/SHA256SUMS). The crowd and pressure fixtures in [qualification](../qualification/README.md) are separate from the played journals.
