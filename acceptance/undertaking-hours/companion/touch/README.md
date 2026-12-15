# ONO-239 · Touch in an embedded visit

[Open the corrected book](../../release/PLAY.html) · [Touch observations](../qa/evidence/touch.json) · [Sixteen guided saves](../qa/evidence/visits.json)

An owner trying to export a visit on a touch screen could lose the changes on closing it. In the first field book, Chromium delivered touch events to the book icon. The subsequent mouse event could miss the icon. On the 320 × 568 journal test the pointer reached the takeover button at a local height of 333 pixels. The following click landed 143 pixels higher, the height of the surrounding title bar.

[The correction](controls.js) recognises one tap on its original button. It suppresses the duplicate mouse event. Another contact, a cancelled gesture or a move of more than 12 CSS pixels cancels the tap. The eight pad controls retain their independent pointer handlers, so two fingers can press A and B together.

## Observation

[The comparison](check.py) opened The cavern watch in temporary browser profiles using Chromium 151.0.7922.34. It used touch in a desktop context, a mobile context and a mobile context with normal browser process separation. Each ran at 320 × 568, 390 × 844, 844 × 390 and 1280 × 830. In this run, the first book opened its journal by tap in **0 of 12** configurations. The corrected page did so in **12 of 12**. This measures the tested browser and frame arrangement. It does not establish a failure on every phone.

* Each corrected visit opened the journal, downloaded a matching 8 KiB save, closed the book, changed scale twice, paused and resumed, then enabled and disabled sound. Each tap produced one intended action.
* All three contexts passed a separate two-finger A+B check. A cancelled contact and either sort of additional contact left the toolbar unchanged. Keyboard, mouse and the starting storage records survived.
* The field book test opened each of the 16 visits, sampled 49 screens and exported a new save at Nine Bells. The report agrees with the original [visit results](../../fieldbook/visits.json) on every field except the identity of the new guide. The [alternate sale](../journal/README.md) checks an edited order carried into another emulator.

The new guide and interactive journal share the same touch routine. The [original guide](../../release/START-HERE.html) remains the comparison build. The full campaign and the cartridge bytes are unchanged.

See the [replay instructions](../README.md#repeat-the-browser-checks) to regenerate the control traces. No physical touch device or handheld was used for these checks.
