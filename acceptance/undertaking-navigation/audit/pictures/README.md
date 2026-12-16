# Native LCD controls, layouts and portraits

Run the replay with Python, PyBoy and Pillow. Use the linked Hours ROM and its adjacent `.noi` file.

```sh
python3 -B acceptance/undertaking-navigation/audit/pictures/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/undertaking-pictures
```

- **Pad replay** resumes the House Patent journal and selects each profile via Journal → Menu layout. It moves on the town map, opens the Company roster, traverses Inez Shaw’s six officer orders in both directions and opens her full-width Skills and experience reader. It compares route identities and command order across all three profiles, checks the focus, button glyphs, label bounds and LCD scrollbar pixels at the top, middle and bottom, and follows each of the seven founder interviews from Portraits and back to the same folio.
- **Pad animation** records the Hiring Hall’s settled Mine strip, the Rail tab at both intermediate heights and the settled Rail strip. It checks its rounded corners and plum neighbours, the moving brass point, and pixel changes confined to the active tab during the rise. It sends Left and Down during successive live animations and checks the destination and cursor. Cash, shift, quarter, clock, location and inventory remain equal across navigation.
- **Controlled render matrix** writes page, reference and layout into volatile WRAM, then waits for the native renderer. It compares all 48 distinct Candidate portraits and Inez’s Officer record. Each Half bust at `[48,112) × [0,80)` exactly matches the nearest-neighbour 2× Quarter crop at `[64,96) × [0,40)`. The `24 × 24` clock rectangle matches in every layout, and Full allocates zero rows to artwork. This matrix covers record rendering. The pad replay establishes the routes.

All checks passed on Hours ROM `cd40e36d90aad0e58f15144b19a6deac49bce15c3ca1811a0af40759f03e8cb4` with PyBoy 2.9.0. In the officer list, Quarter displayed five controls, Half two and Full all six. Quarter and Half scrollbar thumbs moved to the bottom at the last command. The two-pixel tab witness was captured 11 to 17 emulator frames after the input, depending on the layout. Both follow-up inputs were sent with the animation counter at 5. The test left the ROM, link symbols and source journal byte-identical.

The output directory contains `report.json`, the original 160 × 144 PNGs, and layout, tab and founder contacts. The controlled run adds representative whole Candidate screens in `candidates-contact.png` and all 48 pairs of crops in `all-candidate-busts.png`. Use `--pad-only` for the route and animation witnesses.
