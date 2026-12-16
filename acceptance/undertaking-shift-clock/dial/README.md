# The shift dial

Read the number under the dial for the current shift. Gold shows how many quarters have passed. The fourth quarter closes the shift. The number increases and the dial clears. An order can use several quarters. A two-quarter order at 3/4 leaves the next shift at 1/4.

![Shift 1 at the start and after the draw, hire, posting and new hand](sequence/earned-4x.png)

The dial appears after choosing a deed. The title, deed selector and return ticket have no active House. In a book, the dial sits at the upper right. On a map it can move left to keep a destination visible. In the mine it moves down when the pointer approaches. The eight gauges stay in place in both lenses. A short bell signals a change of shift. An order that advances several shifts gets one strike.

The dial reads the same shift and quarter as the campaign. The fill measures time spent on orders. The pit's live tick counter advances independently. A live bell adds a shift and retains any paid quarters. Reading a page, cancelling a quote or seeing a refusal takes no quarter. Dated receipts, predicted costs and the final countdown keep their own numbers.

## What the checks cover

| Check | Observed result |
| --- | --- |
| [Controller sequence](sequence/README.md) | The four first orders, a refusal, a live tick, waiting, travel, save and restore, and a two-quarter workshop job. The 48 numerical fixtures reach 65,535. |
| [Linked drum](drum/README.md) | Every byte of the 400 short-count and quarter faces matched both the full renderer and an independent reference. Another 32 cases cover larger numbers. |
| [Layout](layout/README.md) | 98 page classes, 26,558 cards and 339,320 rows. Zero layout violations. The regional pointer moved the dial left. |
| [Pit and sky](pit/README.md) | Both lenses, both dial positions, command panel, all eight gauges, a live bell and four district skies. The instrument uses no object slots. |
| [Closing bell](../controls/sound/README.md) | The sound respects the score, signatures, multi-shift orders and mute. Loading a House plays no extra strike. |
| [Campaign archive](archive.json) | All 916 active screens in 100 histories matched all 576 dial pixels each. The other 101 screens preceded play. |

The [archive check](archive.py) verifies the original PNG hashes. For screens without a ledger entry it replays the recorded controller inputs, verifies the entire LCD and reads the shift and quarter directly from memory. It compares an independent drawing at the recorded time. The 527,616 pixels cover shifts 0 through 150, including 210 empty, 280 quarter, 201 half and 225 three-quarter faces. The alternate map and pit positions have their own controller replays.

```sh
python3 -B acceptance/undertaking-shift-clock/dial/archive.py
```
