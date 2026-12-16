# Shift clock sequence

Clock Edition `546c5bca` passed this native CGB LCD replay in PyBoy 2.9.0. The [report](report.json) records the full ROM and symbol hashes, screenshot frames, dial pixel hashes, and bell onsets. The [cold-boot pad trace](earned-lcd/pad.json) reproduces the recorded full 160×144 screens without a journal. The [Glassworks pad trace](workshop-lcd/pad.json) replays against the game's existing signed [Glass for White Stair journal](../../../undertaking-first-shift/lessons/checkpoints/glass-for-white-stair.sav).

## Play-earned dial

![Opening shift clock sequence at four times native resolution](earned-4x.png)

From left to right, the player opened the pit books at **1 and 0/4**, drew the surplus at **1 and 1/4**, hired Inez Shaw at **1 and 2/4**, posted her to Nine Bells at **1 and 3/4**, and hired a hand to start **2 and 0/4**. The hiring signature sounded one six-frame bell. The field timer read 43 at all five captures.

[Native 1× strip](earned-1x.png)

| Player action | Verified clock and bell behavior |
| --- | --- |
| Quote and cancel the surplus draw | The dial stayed at 1 and 0/4. The House purse stayed the same. |
| Attempt a second draw after taking the surplus | The reserve blocked the draw. The clock stayed at 1 and 1/4. |
| Read the field payroll and open the hiring quote | The clock stayed at 1 and 3/4 through inspection and quote. |
| Buy coal and work in the live pit | The coal order took the clock to 2 and 1/4. The dial matched at field ticks 44 and 63. Tick 64 reset the field timer to zero, advanced the dial to 3 and 1/4, and sounded one bell. |
| Wait three shifts away from the pit | The clock reached 6 and 1/4. The field timer stayed at 1. The batch sounded one bell. |
| Save, wait another shift, then load | The clock returned from 7 and 1/4 to 6 and 1/4 with no new bell on load. |
| Travel to Saint Orra | The clock advanced to 7 and retained 1/4. |
| Sign a two-quarter Glassworks batch | Three signed one-unit transactions took the signed journal from 20 and 0/4 to 20 and 3/4. The quote held 20 and 3/4. Making one Glass took the clock to 21 and 1/4 and sounded one bell. |

Every captioned face in the opening strip is a 24×24 crop of its preserved [full screen](earned-lcd/). The 4× image uses nearest-neighbour enlargement. The four manual steps use the last four crops, beginning with the signed surplus draw and ending with the empty dial for shift 2.

## Isolated display fixture

The fixture opens a fresh emulator from the same ROM and sets only the two volatile clock fields between acquisitions. The guide redraws the linked art and the linked decimal renderer into the hardware window. The test measures native LCD output and discards the emulation state after the run. The test writes no journal.

The grid rows show **0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 23478 and 65535**. The columns show **0/4, 1/4, 2/4 and 3/4**. The decimal landmarks exercise every digit and every change in width from one through five digits. The oracle covers all 576 pixels per face against a separate casing, four reflected quadrant masks, ten 3×5 glyph masks, and reference RGB values for the House and pit. Ink spans 3, 7, 11, 15 or 19 pixels, with a dark column between digits. The two margins differ by one pixel because the numeral width is odd and the dial is 24 pixels wide.

[Native 1× grid](isolated-numerals-1x.png) · [4× grid](isolated-numerals-4x.png)

Run from the repository root with the test Python environment and an Hours ROM with its adjacent `.noi` symbol file.

```sh
"$PYTHON" -B acceptance/undertaking-shift-clock/dial/sequence/verify.py \
  --rom "$HOURS_ROM" --out "$LCD_OUT"
```
