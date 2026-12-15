# ONO-240 · Play from a recorded screen

[Open the playable journal](../../release/JOURNAL.html) · [Try a decision](../../release/JOURNAL.html#choice/0) · [Trace a patent](../../release/JOURNAL.html#feature/ONO-212)

The signed visits follow a single House through alternate histories. You can begin at a visit's starting shift, or take control exactly where a recorded image was made. Both use a private copy. The journal includes late hearings and endings.

## A different sale

In **Decisions**, open **Sell locally or book the Express?**. Under **Sell at the counter**, choose **Play at the decision**. Wait for the match, select **Take over**, then press Left once to reduce the lot to one pane. Press Z to sign. Close the receipt with X and press Enter in the House books. Choose **Save to cartridge**. Use the book icon to **Export visit .sav** before closing.

| Recorded local lot | One pane instead | Reopened in PyBoy |
| --- | --- | --- |
| ![Two panes take the purse to $60](../qa/evidence/two-panes.png) | ![One pane takes the purse to $46](../qa/evidence/one-pane.png) | ![Two Glass remain in the warehouse](../qa/evidence/reopened.png) |

On deed 51A7 the purse begins at $32. The altered order paid $14. The [new save](../qa/evidence/changed.sav) reopened in PyBoy at shift 20 and one quarter with $46, two panes and an unspent family seal. Reopening the journal gave the original two-pane offer again. A single touch on A reproduced the $28 sale. The skyline moves during the receipt. The real-time test waits for the recorded phase before comparing the whole image. [Result](../qa/evidence/takeover.json) · [Test](../qa/check_takeover.py)

## What the journal replays

* **Journeys** gives 100 controller histories and 1,017 screens. Left and Right browse the recorded images. Up and Down change entry. The keyboard list shows the order of presses since the previous screen. Repeated taps are grouped for reading. The player retains the measured timing of every input.
* **Decisions** compares 11 pairs sharing the exact same starting save. Each side has a route to the actual quote, ruling or trial before the recorded response. Some offers require travelling or arranging staff first. The screenshots can show what happened after accepting. [All 22 starting decisions](../qa/evidence/decisions.json) were tested with touch.
* **Features** connects the 69 campaign packets to moments in play, 333 dependencies within that build and the original evidence. The source reader contains the packet and primary record for each feature plus the commissioning index. Its [139 documents](../qa/evidence/sources.json) were checked at four widths. Read a linked source, use Source back, then close with B, X or Escape to return to the same place.

## Where the player takes control

The [assembler](../edition.py) verifies the [journey archive](../../journeys/journals.zip) and the [browser comparison](../../qualification/player/parity11.json). It passes an 8 KiB copy to the embedded cartridge player. The first deed begins with no save when seeking its earliest screens. Choosing its ordinary visit instead starts after the repair. All [66 starting saves](../qa/evidence/parents.json) passed resume, display and export checks.

The [player](chronicle-handover.js) advances in 70,224-clock intervals. It applies each press for four frames and stops before any input scheduled at the chosen screen. The five measured one-frame LCD differences use their own phase offsets. Even for a later display latch, the next decision is withheld. The ROM, live display and pad routines are shared with ordinary play. The script compares every pixel of the live 160 × 144 display with the native capture at five bits per channel. The game stays still with a neutral pad until the owner chooses **Take over**.

All 1,017 points were replayed independently in Chromium, requiring 3,792,361 LCD intervals. The [comparison log](../qa/evidence/screens.json.gz) ties each result to its original image, the executable check, the HTML and the cartridge comparison. The test also substituted the wrong reference image in an isolated page. The player refused the handover. Closing during a long replay and reopening restored normal play. [Reproduction](../README.md#repeat-the-browser-checks)
