# Native quote detours

Run from the repository root with PyBoy and Pillow installed. Keep the matching `.noi` beside the Hours ROM.

```sh
python3 -B acceptance/undertaking-navigation/audit/detours/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /tmp/undertaking-detours
```

The replay resumes Nine Bells at Shift 2 from the tracked `a-spare-hand.sav`. It runs two routes in Quarter, Half and Full. Pass `--view quarter` to run a single layout.

- **Read-only detour.** From the Terms tab of the $28 Send all to House quote, Select opens Core. Work → Mine works → Details → Mine till visits the same subject as the suspended quote. Short B presses restore the linked word, the scroll offset and the exact Terms screen. A second detour uses A+B while returning to the selected signature. A held B from the definition returns to the last live Region map, preserving its moved reticle and alternate lens.
- **State-changing detour.** Enter Core with Send all to House selected and sign Run one shift through Work. The mine till changes from $28 to $14. B returns to the selected Mine works order row. Holding A through a fresh quote opens the current $14 review with Cancel transfer selected. Hold B with the signature selected to dismiss it.

The report records frame-stamped inputs, linked cartridge hashes, settled native LCD PNGs and observed campaign, save and simulation calls. The test compares campaign bytes around dismissal and exports battery RAM to check it against the original journal. Both routes use controller input throughout.

ROM `1fca7821e969c5f9d4de832834dadcc113fedc2969c37417bfe6ff2e07922c64` passed all six routes with 60 captures and six byte-identical battery exports. On all six routes, held B dispatched the exit once at frame 30. The earlier cards1 ROM failed the Quarter return check when Core opened Mine works and discarded the quote.
