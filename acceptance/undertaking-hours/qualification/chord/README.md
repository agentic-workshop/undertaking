# A+B and Mine Command

The ONO-205 controller and lens checks passed on Hours candidate 10 in PyBoy 2.9.0. The replay starts with an empty battery, plays deed `51A7` with bank note 2, and reaches the working home pit by pad input. It reads native LCD frames and cartridge state and retains the full pad timing in [`qualification.json`](qualification.json).

| Case | Observed result |
| --- | --- |
| Held Right entering and leaving Mine Command at 1× | One intended gallery step on entry. Select revealed the panel through phases 1–4. B dismissed it without a further step and restored all 288 underlying tile and attribute bytes. [Open](open-command-held-right.png) · [Closed](close-command-held-right.png) |
| A+B during the Command reveal and inside its Hours entries | A+B during reveal phase 2 completed the 3× switch and kept the menu on Mine Status. Rolled A+B at Patent Book preserved its focus without opening the book. Mine Readings kept its fuel page. The scrolled zoom entry changed to name the other lens. [Reveal](chord-during-command-reveal.png) · [Patent Book](patent-command.png) · [Fuel status](fuel-status.png) |
| A+B with live gallery movement | Twelve-frame Down and Up holds moved once each across 1×/3×. Forty-two-frame Right and Left holds continued to repeat at single-cell intervals. The second face button could be released and re-pressed while the first stayed down. Each chord changed scale once. [1× to 3×](gallery-overview-held-down.png) · [3× to 1×](gallery-detail-held-up.png) |
| Repair, tunnel and pause | The lens kept the active quote, focus and price. A separate A paid the $12 lift repair. The tunnel quote stayed unsigned after a pause, a lens switch and a resume. Seed and restart panels retained their draft and selection. [Repair](lift-repair.png) · [Tunnel](tunnel-quote.png) · [Paused](paused-tunnel-quote.png) |
| Reach Atlas and Saint Orra overlays | Rolling one face button toggled each map once and held its position, time, cash and mine view. Releasing both face buttons let the next chord restore the original overlay. [Atlas](atlas-overlay.png) · [Saint Orra](city-overlay.png) |

The replay recorded 18 mine switches, two held-direction Command transitions and four map toggles in 3,683 LCD frames. The 13 settled mine-panel cases took 14–25 frames from press to publication, with an 11–17 frame shutter and no uniform field frame or hidden HUD. The sampled stack low was `$DE9D`, 541 bytes above the configured floor, and the busiest sampled scanline contained six objects. Candidate 09 also passed this route. The sampled reticle movement, lens request, Command phase and shutter timings matched candidate 10. [Comparison record](comparison.json) · [Gallery direction regression](../pulse/directions.py)

This is a cold-boot native emulator result on one deed and the starter mine. The [pacing suite](../pacing/replay.py) covers dense and late scenes. Physical controls and LCD timing still require hardware observation.

## Reproduce

Run with PyBoy 2.9.0 and the ROM's matching `.noi` beside it. The checkout needs the usual `mine/build/campaign-hours` symbol table for the shared campaign harness. Pass either the preserved candidate or its byte-identical build output.

```sh
python -B acceptance/undertaking-hours/qualification/chord/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/ono-hours-chord
```

Candidate 10 SHA-256 values

```text
ROM  1ae0bf3dbeaec4002843e4179d8427dbf75aa72125532336432124e3b307905f
NOI  3f5efe16783f6008868e93f4a26b3a7260c7d195b2da73b28a8e45b297ad8a73
```

## Release replay

[Candidate 11](../final/chord.json) repeated all 3,683 LCD frames. The only differences between its report and candidate 10's are the ROM and symbol identities. All 29 capture digests, movement traces, timings and settled camera observations agree.
