# Coal drill installation and the road to town

This replay checks the six native LCDs used on pages 29–31 of *Your First Shift*. It starts from the deed `51A7` **A spare hand** journal. Its SHA-256 matches the journal earned by the opening route on the release cartridge.

| Check | Observed result |
| --- | --- |
| Fuel quote | Sink shaft costs $8. The six-job estimate is $31 with an $80 cap. The quote leaves $12 in the House and $28 in the pit as reserves. |
| Instruction filed | Signing uses one quarter. Shift 2 continues with $27 in the House and $0 spent on the order. |
| First paid job | The gang pays $6, the pit delivers $5, and the shaft order costs $8. Shift 3 shows $30 House cash and $8 spent on the order. |
| Work complete | Six jobs finish at Shift 8. The budget has paid $31. The bunker reached zero at Shift 7 and holds one sack at completion. Stations shows both the ore drill at 7,8 and the coal drill at 8,12 posted. |
| Hand-hewn coal | The order costs $0 and takes two quarters. It fills the bunker from one to five sacks and reduces the seam from 20 to 16. The receipt shows $58 in the House. |
| Coal face | At 3× the reticle rests on column 8, depth 12. INFO reports the drill staffed, 12/12 HP and 16 coal left. |

The alternate route signs directly from the hewing receipt. A cold resume restores Shift 8 +3/4, $58 House cash, $28 in the pit, five sacks, 16 coal in the seam, and both posted drills. An isolated copy goes straight to F7 Exchange at Shift 9 +3/4 with $58. Travel leaves the signed Shift 8 journal byte-identical.

Run from the repository root with PyBoy 2.9.0 and the matching linked `.noi` beside the `.gbc`. The script uses the same native driver as the [main campaign replay](../../first-shift/).

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/lessons/coal-install/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/coal-install-check
```

The verifier compares the linked build, starter and signed journal, each button schedule, and all six PNG hashes with [qualified.json](qualified.json). The output includes the signed Shift 8 journal, the full controller and readings report, and the six unmodified 160 × 144 images under `training/second/fuel/`.
