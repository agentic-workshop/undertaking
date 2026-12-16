# Native menu responsiveness

The ONO-271 replay exercises Core tabs, focus and list scrolling, the Shift tabs and both Back gestures, city movement and opening a lot, and Definitions links and continued reading. It also checks a fresh signature and cartridge save against early button presses. All routes start from the existing Spare Hand checkpoint and use ordinary cartridge buttons. The replay turns off guided lessons through Journal Options so that first visits reach the page under test. Saves made in the replay stay in the emulator.

Run the replay with Python, PyBoy 2.9.0 and Pillow. Supply a native Hours ROM and place its matching linker symbols next to it.

```sh
python3 acceptance/undertaking-navigation/audit/responsiveness/replay.py \
  path/to/undertaking.gbc --out /tmp/undertaking-response.json
```

Add `--offsets 2 4 8 12 18 20 24 28 36 40 46 48 60` for a short comparison or `--offsets $(seq 2 80)` for an every-frame sweep. Repeat `--case` to restrict the run to particular routes. Use `--layout half` or `--layout full` to make the same checkpoint select that layout through Journal. Add `--require-pass` to fail the replay for missed navigation inputs, early action commits, or failed late controls. The JSON records the ROM, symbols and checkpoint hashes, each controller route, its LCD crop, emulator frames and expected destinations.

Each test starts the first press on the next emulated frame. A follow-up offset of 8 means the second contact starts after eight frames have elapsed from the first press. The default pulses last 1 or 4 frames, about 17 or 67 ms, and the long B press lasts 35 frames, about 586 ms. Each offset is a separate trial restored from the same pre-input state.

The primary measurement tracks the first page or focus change, the first recorded `U.ready` frame after dispatch, and the first LCD frame whose crop matches at least 90% of the pixels that differ between the starting and final views. It also retains exact LCD crop matches, curtain frames and symbol hooks. For follow-up presses, it records the scheduled offset, dispatch frame, and resulting game state. The action safety checks record commits caused by presses that started before the LCD crop first showed the complete destination. A fresh late A confirms the action is available.

## RC1 observations

ROM `90a67c82f7ca3036e65a929cbe592f698a5a922cb06cd6458244d4bb2d512128`. Values are frames from the first press. The input column refers to a second one-frame press. Measured with PyBoy on the Quarter layout, with Core using its fixed full-screen layout.

| Gesture | First visible change | LCD reaches 90% | `U.ready` | Accepted follow-up |
| --- | ---: | ---: | ---: | --- |
| Core Go → Staff | 9 | 38 | 39 | First Right at +39. More Right taps disappear through +55. |
| Core focus Down | 4 | 9 | 10 | Down from +10. A from +9. |
| Core Staff scrolls one item past the window | 4 | 28 | 29 | Down from +30. |
| Shift Orders → Reports | 8 | 28 | 29 | First Right at +29. Later one-frame misses at +57 and +73. |
| City pan East | 6 | 6 | 11 | First Right at +11, with misses at +12, +28, +44, +60 and +76. |
| Open a city lot | 22 | 23 | 22 | First B at +22, with later intermittent misses. |
| Scroll the Definitions index | 4 | 16 | 19 | Down from +19. |
| Open Accounting from Definitions | 25 | 26 | 25 | Down or B from +24. |
| Turn to the next Armour leaf | 8 | 17 | 18 | Up from +17. |

A 35-frame B press beginning at any tested offset from +2 to +23 in the Shift tab redraw returns one level to Core. Starts at +24 through +29 reach the live mine, yet starts at +30, +31 and +39 still return one level on this witness. Holding Down for 58 frames moves Core focus at +1, +25, +39 and +53. The comparable Definition index moves at +1, +26, +41 and +57.

Core's first full redraw spends about 30 frames between entering the 18 row painters and starting their tile uploads. The row upload tails and the surrounding work bring that period to about 36 frames. Each tab-strip row spends about 3 frames in software before its tile upload. The two later tab animation steps interrupt input polling for another 7 to 8 frames each. Shift spends about 21 frames in its 13 row painters. City pan reaches the measured visual target before the input loop resumes. Periodic city motion also leaves isolated gaps in polling once the screen reports ready.

Layout changes the work needed for a repaint. On the tested Shift transition, Half reached 90% at +19 and reported ready at +20. Full reached 90% at +28 and reported ready at +32. On a Definitions index movement that shifts the visible list, Half reached 90% at +9 and reported ready at +11. Full reached 90% at +26 and reported ready at +28.

## Input-capture candidate observations

ROM `77d4e28aabad8ba7a9cf39ec448b20ea170a9999789811e8fe5b42cf5c73c796`. The sampled follow-up offset set was +2, +4, +8, +12, +20, +28, +36, +40, +46, +48, +60 and +90.

The input ring accepts the earliest tested Core Right, dispatches that second action at +41, and leaves the original visual latency around 38 frames. It also delivers Core focus and scrolling inputs, Shift tabs, both Back gestures, city pan and Definitions probes at every sampled offset. City A after a pan still disappears at +2, +4 and +8 for both pulse widths.

Two early-action probes exposed release blockers in this candidate. A one-frame A at +18 after opening the Shift quote signs the order at +20 and advances the shift. The curtain remains present through +18, and the quote first matches its complete LCD crop at +20. Starting Journal and pressing A+Right at +2 saves the cartridge at +33. A by itself at the same offset leaves Journal open. The combined press bypasses the candidate's exact A-only freshness check.

Given the measured cost, reducing redundant row composition and the two decorative tab-strip repaints will improve the time to visible response. Retaining ordered input transitions across paint prevents ordinary navigation taps from being lost. A captured A that would sign or save needs a visibility boundary tied to the target page and focus. That boundary needs to cover presses that include A alongside a direction.

## Input capture with faster painting

ROM `895aa42497dc7b739582a3df85ab56655e817e0f820fcc62da5c1a6efe3c7851`. All 15 navigation routes accept their sampled short or long follow-up buttons at every reported offset. Core Go → Staff reaches 90% of the changed LCD pixels at +13 and reports ready at +15. Within-list focus reaches 90% at +4, Core window scrolling at +8, Shift tab switching at +11 and Definitions index scrolling at +5. City movement and full illustrated reading transitions have similar timing to RC1.

Four rapid Rights dispatch at +1, +16, +32 and +47 and reach Core's Guide tab. A five-input burst mixing directions and tab changes dispatches all five events and ends with the second Work choice selected. The first input-capture candidate dispatches four events in the same burst and leaves the first Work choice selected.

All 15 settled LCD crops match RC1 byte for byte across Quarter, Half and Full after aligning the animated banner phase. The Half Shift crop initially differed by three banner pixels at x145–151, y59–62.

In the every-frame action sweep from +2 to +42, A+Right never commits the Journal save. Regular A is rejected throughout the curtain and before the first visible display change. Two plain-A offsets start while the new screen is still being scanned and dispatch on the first complete frame. A starting at +19 signs the Shift quote on the +20 complete frame. A starting at +15 saves from Journal on the +16 complete frame. The fresh A controls after each transition still work.

## Panels1 candidate

ROM `5cd0c4e95e987c90e42442ae97c5f86fff2e3e72ec73de2a23ee93b12ccf2d50`. All 20 replay cases pass in Quarter, Half and Full. Each layout has 468 sampled follow-up trials. The preparation locates Armour by its native option reference and advances to the last link on its first leaf. The return test checks that the cursor goes back to that same link.

The action checks sweep every frame from +2 through +42 in all three layouts at both pulse widths. The Shift quote first matches its complete LCD crop at +20 in Quarter and Half, and at +19 in Full. Journal first matches at +16 in all three. No A or A+Right that started before the complete crop commits its action. A fresh late press signs the shift and saves the cartridge in their respective controls.

Rapid Down then A opens the three-shift quote and leaves the turn unchanged at 2. B returns to the three-shift choice without advancing the turn. Both paths pass every tested offset in the dense Quarter sweep.
