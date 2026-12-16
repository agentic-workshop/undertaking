# Before the Fungus

[Open the practice journal](before-the-fungus.sav) at Nine Bells, Shift 5, deed 51A7. The starter drill has 12 HP and one paid hand. The first fungus is due within seconds of entering the mine.

1. In the offline player, open **Guide & journal**, then choose **Import .sav** and **Open copy & restart**. At the title, press A and choose **Resume the House**.
2. At Nine Bells, choose **Take command**. From the lift, press Left three times and Down four times to highlight the drill at X 7, D 8.
3. For a closer view, press **A and B together**. On a keyboard, press **Z and X together**. Leave the field open and watch the gallery to the right of the drill.
4. The fungus enters within about eight seconds after you reach the drill. Look for the warning, the hand's strikes, and the drill starting again. Allow about 30 seconds for the whole encounter.
5. After the hand returns, press A at the drill and choose **INFO**. It should show **HP 4/12**, **STAFFED**, and **CUTTING**. Reopen the original practice journal to repeat the encounter.

| The hand strikes at 3× | The drill is cutting again |
| --- | --- |
| ![The drill hand rises to strike the fungus in the gallery](3x/hand-strikes.png) | ![The drill's INFO panel shows 4 of 12 HP and the status CUTTING](3x/drill-info.png) |

The journal is a signed v7 save from a fresh game. The replay took the opening note, repaired the lift, ran the starter drill to tick 419, and chose **Save to cartridge**. It restored that same journal in fresh emulators at 1× and 3×. The fungus arrived at tick 450, fell to the hand's sixth strike at tick 519, and the drill resumed cutting at tick 522. Fresh ore followed at tick 534.

## Reproduce

Use Python with PyBoy and Pillow. Provide the linked *House of Hours* ROM with its matching `.noi` file beside it.

```sh
python3 -B acceptance/undertaking-navigation/response/practice/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /path/to/practice-results
```

[report.json](report.json) records the ROM and journal hashes, the two controller traces, the LCD captures and the encounter readings. The replay uses controller inputs and reads game state for verification.
