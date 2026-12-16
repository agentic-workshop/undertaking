# Scene menu emulator comparison

Run with Python, PyBoy, Pillow and Node. Supply the linked Hours ROM with its adjacent `.noi` file and the matching offline player.

```sh
python3 -B acceptance/undertaking-edition/audit/cross-core/replay.py \
  --rom path/to/undertaking.gbc --player path/to/Undertaking.html \
  --out /tmp/undertaking-edition-menu-parity
```

Use a new output directory. The replay loads the tracked House Patent journal in memory and applies the same frame-stamped pad inputs in PyBoy and in the offline player's embedded Binjgb core. It verifies the player's embedded ROM. Omit `--player` to use the repository's development copy of Binjgb.

The route opens Journal, all five Core tabs, the Company roster, an officer record, the hiring lists, a candidate interview, both tabs of an unsigned hiring quote and two portrait folios. It checks the linked definition and restores the same word and quote selection when returning. The Hiring Hall's same-height turns and both directions of the height-changing Ward and Portraits turn have timing samples.

The report compares every pixel of each settled 160 × 144 image at cartridge RGB555 precision. It records differences during animated turns separately and checks that both engines export the original journal bytes. It also records readiness and settling times for the gallery's lower menu rows and the full LCD, where the first original portrait can animate independently. The output includes native frames from both engines and `report.json`.
