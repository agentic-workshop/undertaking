# Scene menu pictures

Run with Python, PyBoy and Pillow. Supply the linked Hours ROM with its adjacent `.noi` file.

```sh
python3 -B acceptance/undertaking-edition/audit/pictures/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/undertaking-edition-pictures
```

The pad replay uses the tracked House Patent journal. It checks Full Core, Journal, Company roster and hiring lists, the Quarter officer record and its full-height reader, and Half interviews and Portraits. It traverses the officer's orders in both directions and checks focus, label bounds, button glyphs and scrollbar pixels. The seven gallery interviews return to their original folios. Each folio uses its original artwork and has distinct portrait pixels.

The replay records two intermediate heights of the raised brass tab for Mine to Rail, Ward to Portraits and Portraits to Ward. It checks the settled outlines, point position, strip movement on height changes and queued directional input during animation.

The separate controlled replay points the volatile album at each of the 48 interviews and the fixture's officer. It checks portrait IDs, native sizes, distinct portrait pixels, the clock and both Inez renderings. It verifies that the interview actions fit. The pad route establishes how the player reaches these screens. Use `--pad-only` to skip the controlled replay.

The output contains `report.json`, native LCD PNGs and contact sheets. The script checks that the ROM, link symbols and source journal keep their original hashes.
