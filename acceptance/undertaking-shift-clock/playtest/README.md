# Playing and verifying the Clock Edition

Start in [the local kit](../release/README.md). The [Guide route](first-shift/README.md) follows one player from an empty cartridge to the Warden. The [100 recorded journeys](journeys/README.md) take different branches. Each child journey starts with a copy of its parent's save. This lets you replay a decision without repeating the entire campaign.

| What to check | Evidence |
| --- | --- |
| Can a new player finish? | [Deed 51A7](first-shift/qualified.json) reached the Warden on Shift 35 at 3/4 with $138, five resolve and 25 shifts left. Six stages, 1,609 presses and 323 screens. The summit save reopened at Shift 33. |
| Can you change your mind? | [Save before the hire](first-shift/skip-hand/README.md), [detours](first-shift/detours/README.md), [27 lessons](lessons/README.md) and [putting in the coal rig](lessons/coal-install/README.md). |
| Do the campaign branches work? | [All endings](journeys/README.md) across 14 final ledgers. 25,543 inputs, 407,035 LCD frames, 1,017 native captures and 199 valid save slots. [Controller archive](journeys/clock-recordings.zip) |
| Did the browser show the same screen? | [Cross-emulator results](binding/cross-core.json) match all 1,017 pictures at native colour depth. 1,016 matched at the recorded frame. The second Empty Chair trial matched one frame earlier. [Browser checks](offline/README.md) |
| Can a signed save move between editions? | [Interchange](journals/README.md) exercised both directions, cold boot, a damaged newer slot, cancellation and the no-battery variant. The [deed comparison](binding/deed/README.md) explains why only 99 of 100 raw 8 KiB images matched across emulators. All signed records matched in memory and at export. |
| Do menus, input and time still work? | [28 native suites](native/summary.json), [control checks](../controls/README.md), [timing](timing/README.md), [campaign clock comparison](../dial/archive.json) and [book links](../books/README.md). |

The [signed House of Hours comparison](journeys/README.md) is a different test. It compares two versions of the game. The 100 economic action sequences matched. In long live-pit sections a different number of simulation ticks can elapse between presses. The tests record four different full batteries and three different final readings against that older version.

Run the [release checks](../REPRODUCE.md) before using a new cartridge. Emulator results cannot tell us how colours appear on a physical display or whether the connected cartridge retained an earlier save.
