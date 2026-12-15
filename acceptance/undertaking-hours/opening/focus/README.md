# ONO-228 · Direct command at the rig

Candidate 07 passed all three shortcuts on a native 160 × 144 emulator LCD. The unseeded route exercised a wrecked rig at 3×. A separate cut-rail fixture extended coverage to a drill below the opening viewport at both scales. [Exact pad journal and observations](candidate07/focus.json)

| Case | Reticle before → after | Presented camera before → after | Result |
| --- | --- | --- | --- |
| Mine Sheet, 3× | `13,10` → `7,8` | `240,184` → `96,136` | A on **Take command to repair** opened the field on the wrecked drill. Another A opened its orders. Review showed **Repair $8**. B cancelled the quote and a second B closed the panel at the same rig. [Sheet](candidate07/native-mine-sheet.png) · [Direct command](candidate07/native-3x-shortcut.png) · [Quote](candidate07/native-3x-repair-quote.png) · [After cancellation](candidate07/native-3x-after-cancel.png) |
| Ordinary entry, 3× | `13,10` → `10,4` | `240,184` → `168,0` | **Take command** from the Mine book still returned to the lift. B from the field Crew Register independently returned to the prior dispatch panel and preserved its focus. [B return after dismissing dispatch](candidate07/native-3x-b-return.png) · [Ordinary entry](candidate07/native-3x-normal-entry.png) |
| Service & patrols, 1× | `13,0` → `7,20` | `0,0` → `0,40` | **Reconnect the rig** scrolled down five rows and opened on the cut drill. A opened orders for `X 7 DEPTH 20`. [Book](candidate07/deep-1x-book.png) · [Field](candidate07/deep-1x-shortcut.png) |
| Mine Sheet, 3× | `13,0` → `7,20` | `240,0` → `96,424` | **Restore the route** brought the cut drill into view at 3×. The hardware vertical scroll wrapped to `168`. A opened the same live machine orders. [Sheet](candidate07/deep-3x-book.png) · [Field](candidate07/deep-3x-shortcut.png) |

Before each shortcut, the field Crew Register and House desk route preserved the old reticle and camera while the books were open. The direct command took one A from the selected row. The replay verified the settled camera, LCD scroll registers, fixed HUD line and actual reticle ink at the destination. All 112 pixels across the four 3× corner stamps and all 24 pixels of the 1× reticle matched the cartridge's object pattern and palette.

The wrecked rig held 29 ore and stayed at 0/12 condition. The House held $0 and the pit held $156 through the command, quote and cancellation. For depth coverage, eleven paid pad orders sank the shaft to row 24 and built a lit, connected drill at `7,20`. The harness then cleared the track bits in the rail at `8,20` and set the installed drill's cached connectivity to zero. Those two WRAM bytes were the only fixture writes. The deep rig held 53 ore and stayed at 12/12 condition. Both deep handoffs left the connection cut, the House at $0 and the pit at $81. Each shortcut preserved the field tick and accounts through the first settled field frame on this cartridge. [Player-built drill](candidate07/deep-built-by-pad.png)

Run with PyBoy 2.9.0 and the linked ROM's matching `.noi` beside it. The first part replays the guided cold opening from [the original pad schedule](../pad.json). The journal records 285 button presses, including simultaneous A+B presses as pairs at the same frame, and identifies where the fixture starts. The cartridge was executed in PyBoy without loading a save or editing ROM tables. A second run reproduced the journal and all 14 LCD captures byte for byte.

```sh
python3 -B acceptance/undertaking-hours/opening/focus/replay_focus.py /private/tmp/hours-focus \
  --rom mine/build/campaign-hours/undertaking.gbc
```

Cartridge SHA-256 is `15f343adc9c857f0c685180ce7fcbce2c0d37ca01faac51a63a85a020e6c7e8e`.
