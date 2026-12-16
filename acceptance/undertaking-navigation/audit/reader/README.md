# Native reader audit

The probe checks the linked Hours ROM against the generated reader, Codex and font data from the same build. Run from the repository root with Python, PyBoy and Pillow installed.

```sh
python3 -B acceptance/undertaking-navigation/audit/reader/replay.py \
  --build mine/build/campaign-hours
```

`--static-only` checks the generated data without opening the ROM. Use `--suite` to rerun one named probe and `--out` to set its evidence directory.

- `nested_buttons` uses the pad from Journal through Mine Works and the Boiler specimen, then follows Coal bunker and House cash. It locates those links in the generated folios and checks the selected LCD rows after B. When the Coal bunker folio has adjacent links on the same row, it also checks that Down moves the focus between them.
- `index_buttons` traverses the four Definitions tabs and checks every public entry in the generated index. It exercises the final row of every tab, checks focus and scroll after B, and opens a single-folio definition that has no choices.
- `scan_catalogue` checks all public definition and article panels. It compares body rows and link coordinates with the cartridge's Album, verifies visible LCD ink in each nonempty body row and checks each panel's art or plate. It also checks combat captions for all seven creature portraits.
- `codex_directory` checks every directory panel and verifies that all 141 Codex records can be reached from Contents through the recorded links.
- `relics` opens the sealed heirloom from The Six Coats. On builds with `Read the case`, it opens the reading and checks that B restores the selected heirloom link and its LCD row, then returns to the case card. It also opens and backs out of the next case folio, restores the original Casebook row, and checks all 24 heirlooms before discovery, while the verdict is due and after they are earned, plus all four Treasury tabs.
- `disclosure` opens Resolve from the Codex's mountain section with the pad before and after the crisis fixture. It checks all five crisis article alternatives.
- `lesson_buttons` enters all seven chapters through Journal and Tutorials and opens all 40 lessons with the pad. It checks the scene, heading, body and link coordinates for every folio. It follows a definition link from a later folio and checks that B restores the folio, focus and selected LCD row before returning to the chosen lesson, chapter and Journal rows. The default run includes this probe when the build manifest contains linked lessons.
- `title_buttons` opens Read Codex in a separate emulator with no battery save. It follows Mine Works from Contents and checks B back to Contents, B back to the title selection, and Start back to the title selection from the nested entry.

The in-campaign pad probes start from the saved deed and exercise the ordinary input loop. The exhaustive catalogue and directory probes select pages in volatile memory at an idle cartridge checkpoint and let the native page builder and renderer redraw. The heirloom and crisis probes set those gate fields in the same volatile checkpoint. The replay compares battery RAM with its checkpoint and hashes the input save and ROM sidecars before and after. The emulator opens both cartridge and battery data in memory and exits with disk saving disabled.

## RC1 result

All six probes passed on ROM `90a67c82f7ca3036e65a929cbe592f698a5a922cb06cd6458244d4bb2d512128` with PyBoy 2.9.0. The public and earned definitions accounted for 284 panels, the illustrated catalogue 249, and the five crisis alternatives nine. All 542 panels and 1,737 inline links matched the linked data, with 28 linkless panels and a maximum body width of 146 pixels. The test also checked 83 Codex directory panels and 20 index panels across four tabs. Battery RAM and the input save remained byte-identical. [Full RC1 report](rc1/report.json)

```sh
W=/private/tmp/undertaking-menus.a7oYvv7Vw
"$W/venv/bin/python3" -B acceptance/undertaking-navigation/audit/reader/replay.py \
  --build "$W/rc1" --suite nested_buttons --suite index_buttons --suite scan_catalogue \
  --suite codex_directory --suite relics --suite disclosure --out "$W/reader-rc1"
```

| LCD evidence | Restored or disclosed state |
| --- | --- |
| [Boiler before](rc1/nested-article-before.png) · [Boiler restored](rc1/nested-article-restored.png) | Folio 2, Coal bunker selected, scrollbar 96–136 |
| [Coal bunker before](rc1/nested-term-before.png) · [Coal bunker restored](rc1/nested-term-restored.png) | Folio 2, House cash selected, scrollbar 84–136 |
| [Boiler specimen](rc1/codex-boiler-plate.png) · [Giant ooze](rc1/creature-7.png) | Native specimen engraving and a creature's combat captions |
| [Sealed](rc1/heirloom-sealed.png) · [Verdict due](rc1/heirloom-verdict-due.png) · [Earned](rc1/heirloom-earned.png) | Heirloom dossier and glossary disclosure |
| [Resolve sealed](rc1/codex-crisis-sealed.png) · [Resolve revealed](rc1/codex-crisis-revealed.png) | Crisis-dependent Codex prose |
