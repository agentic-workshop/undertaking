# House office and Nine Bells stewardship

**Result.** The blind controller route completed. Elsa Brunn became Master of Works and steward of Nine Bells. The personnel sheet retained the office, linked to Nine Bells and showed authority at post 5. The Nine Bells mine sheet named Elsa as steward. A $12 patrol reduced Wilds and Crime from 3 in 64 each to 0 for two checks. The new forecast confirmed two patrols remaining and Quiet at 64 in 64.

This was a simulated newcomer session using the **A Spare Hand** Shift 2 checkpoint on the Build 001 title screen. The route used only the GBC controller and visible LCD. Guides outside the game and prior playtest records were outside the test. The game presented Quill's Notes when first opening the forecast, and the route also opened the Wilds definition linked by the forecast.

## What slowed the route

| Priority | What happened | Suggested change |
| --- | --- | --- |
| First | The hire receipt offered **Choose an appointment**, then listed only working posts. To appoint Elsa to an office, the route left the mine review via Select, opened Staff, and found **Works Vacant**. | Offer **Choose a working post** and **Choose a House office** on the hire receipt, using the same labels as Elsa's personnel record. |
| Second | On Elsa's portrait after appointment as Master of Works, the header read **Mine At liberty**. The full personnel sheet showed both **At liberty** and **Master of Works**. | Label working-post status and office status separately on the portrait and use the full name **Master of Works** in Staff if space permits. |
| Second | A on the highlighted **Enter** at the title had no visible effect. Start opened the resume screen. In the live mine, A opened the lift tile, B returned to the Nine Bells desk, and Select opened Core. The live view gave no button legend. | Show **START Enter** at the title. Give the live-view switch to the desk and Core a discoverable button hint. |
| Third | Selecting Nine Bells in Core's Holdings opened **Holding statement**. Selecting **Mine sheet** at the desk opened the four-tab **Mine lease** sheet. The holding statement reached risk through **Steward > Compare risks and cover**. | Offer the complete mine sheet from the Holdings row or add a clearly named link to it in the statement. |
| Third | The patrol review showed House $15 and warned that signing ended the shift. The receipt showed **House paid $12** and House $22. That screen did not itemize the other cash movement. | Show the resulting balance with the order cost and any shift settlement listed separately. |

The office review communicated the difference cleanly. It presented an authority bonus and stated that working posts stay in force. The steward review named the incumbent and incoming steward and showed the expected risk and repair authority before signing. The patrol review gave a duration, before-and-after numbers, and signing cost. B consistently restored the previous selection on the later sheet links, including the Nine Bells row in Elsa's sheet.

[Objective route log](route.md) · [Controller replay](replay.py) · [Native LCDs](screens/)

## Replay

Run with Python, PyBoy 2.9.0 and Pillow 13.0.0. Supply the ROM used for the round and an output directory. The script finds the workspace checkpoint by default and accepts `--workspace` if the test record is copied elsewhere. The ROM and checkpoint hashes are checked before play. The replay boots a temporary ROM/save pair and compares the RGB pixels of all 18 supplied LCD captures. Pass `--all` to capture every numbered step.

```sh
python3 -B replay.py --rom /path/to/undertaking.gbc --output /path/to/replay-output
```

Verified 18 native 160 × 144 LCDs across all 67 numbered steps with the reviewed ROM and original checkpoint.
