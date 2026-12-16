# Power Menu emulator comparison

The replay checks 57 full Game Boy Color LCD frames in PyBoy and the Binjgb WebAssembly engine used by the offline player. It covers all five Core tabs, the Quarter, Half and Full layouts, the roster and hiring hall, officer and candidate screens, both tabs of an unsigned hiring quote and two leaves of the portrait gallery. The quote route opens the linked XP definition, returns to the same selected word, returns to the unsigned review and cancels back to the selected hiring order.

Run from Project Ono Sendai with Python, PyBoy, Pillow and Node installed. Use the ROM's adjacent linked symbols and the matching standalone player.

```sh
python acceptance/undertaking-navigation/audit/cross-core/replay.py \
  --rom path/to/undertaking.gbc \
  --player path/to/Undertaking.html \
  --out /tmp/undertaking-menu-parity
```

Choose a fresh output directory. The script verifies the embedded cartridge bytes and runs the player's own embedded loader and WASM in Node. For development, omit `--player` to use the repository's Binjgb runtime directly. The report records the ROM, symbols, loader, WASM and input journal SHA-256 values. It also records the HTML SHA-256 when supplied.

Each route begins with the same tracked `a-house-patent.sav` journal in memory. PyBoy selects the layout and follows the menus with five-frame pad taps. Binjgb replays the same frame-stamped inputs. The test compares page and selection state, layout, illustration and document state, cash, shift, quarter and location at each capture. It also checks that both battery exports equal the original 8 KiB journal byte for byte.

The output includes native PNGs from both engines and `report.json`. Each comparison uses all 160 × 144 pixels, with each RGB channel reduced to the cartridge's five-bit precision. The settled images compare at the same recorded frame with zero masked pixels. For selected tab changes the report also records when the final full LCD frame became stable and counts transient differences. The adjacent-frame diagnostic measures timing during the transition and the settled-frame requirement remains an exact comparison.

The PyBoy gallery diagnostic samples every LCD interval from the Right press. It records the first interval with the Portraits tab selected, the menu ready flag set, and the page rebuild complete. It also records the first eight consecutive intervals matching the final image and when the match persists through the end of the sample. Both measurements cover the full LCD and the bottom eight tile rows, from y=80 through y=143. The bounding box identifies any pixels that still differed after those bottom rows had settled.

## Interim result

The cards1 ROM (`cd40e36d`) and its packed offline player (`227486d0`) passed all 57 settled LCD comparisons across 19 screens per layout. All 27 captured state fields agreed on every screen. Both engines left the journal byte-identical in all three routes.

Of the 18 timed tab changes, 16 reached their final LCD image on the same frame. Core Staff in Half and Full settled after 24 frames in PyBoy and 23 in Binjgb. Thirteen transitions showed differences during the redraw or tab pulse, with one to five differing frames per transition. The Terms transitions and the Quarter and Half portrait gallery transitions matched on every sampled frame.

Portrait gallery timings in LCD intervals after pressing Right

| Layout | Menu ready | Bottom rows match through capture | First eight full matching frames begin | Full LCD matches through capture |
| --- | ---: | ---: | ---: | ---: |
| Quarter | 17 | 18 | 25 | 25 |
| Half | 15 | 23 | 48 | 85 |
| Full | 14 | 14 | 23 | 23 |

In Half, all changes after interval 23 stayed within the portrait area at x=10–128, y=56–70. The larger Inez portrait uses the animated rider artwork. The bottom rows held the same pixels through interval 100.
