# ONO-137 · Two ten-station branches

**Pass on R8** with PyBoy 2.9.0, using a new 51A7 deed and the first bank
note. Two runs produced byte-identical `stress.json` and 18 PNGs. The test
uses the campaign's public controls, including the opening repair. It reads
the screen, symbols and emulator registers for assertions. No save fixture,
state injection or emulator checkpoint is needed.

## Repeat

From the checkout root with the built `mine/build/campaign/undertaking.gbc`
and matching `.noi`, run the following. On the qualification host the
environment script supplies the interpreter. Other hosts can use their
campaign test interpreter with the same PyBoy version.

```sh
source /workspace/undertaking-tools/env.sh
"$REPLAY_PYTHON" -B acceptance/undertaking-survey/stress/petition.py /tmp/surveystress
sha256sum /tmp/surveystress/stress.json
```

| File | SHA-256 |
| --- | --- |
| undertaking.gbc | `ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68` |
| undertaking.noi | `da65523bcd73671ad5874bad55fba108fb59657d3074d273285a4c5dd3f03fbf` |
| stress.json | `74fe35e8020ec2472f2d699a5dbf0b94d28baa0f57bb602eef82dfe097e3e047` |

## What the player sees

1. Build two chains of nine lines each. From each of ten origins, open all
   three rate sheets. Read the ten disconnected destinations per origin.
   The 100 prices in `auction.prices` use the station IDs in `rows` and
   `columns` in travel order. The independent minimum over the displayed
   rates is Red Abbey to Dove Relay at $13. The next price is $16.
2. Open Lacuna to The Oratory ($73, 17 hexes) and press Right. The surveyor
   quotes the same $13 bridge and a $60 saving. Press A to trace 19 legs.
   Only leg 10 says “Proposed $13”. Use A+B twice at each stop, wrap in
   both directions and press B. Review the bridge, then decline it. Every
   byte of the 1,008-byte campaign record matches the original petition.
   During the trace only the map focus may differ.
3. Reopen the bridge and sign it. Exactly pair 7 changes. Shift 74 advances
   to 75, expenses rise $13 and receipts rise $7, leaving $162 of $168.
   The timetable now offers the three-shift sleeper. Reopen the original
   petition and press Right. All 19 legs are in service at both scales.
   Returning restores the signed record in full.

The run checks both station labels, origin, destination, leg number,
service and zoom on each leg. It compares the map pixels before, during
and after each zoom. Captures cover the decisions and both scales on legs
1, 10 and 19. The directory is a separate price source from the suggestion,
but both use the game's terrain pricing. A 100-pair choice set permits the
surveyor to skip unaffordable spans early.

## Controller and stack observations

Frames below start at the button press. `panel_at` is the first frame where
the petition summary (rows 3–12) or route caption (rows 14–16) matches
the settled pixels through the end of that action. `ready_at` is the first
ready frame after busy. The shared driver's three extra settling frames are
excluded. At roughly 59.73 Hz the longest observed panel wait is 0.99 s.

| Action | Panel frames | Ready frames |
| --- | ---: | ---: |
| Right to compare 100 choices | 46 | 51 |
| Open either trace | 57 | 56 |
| Advance a leg | 15–16 | 14–15 |
| A+B zoom, 76 presses | unchanged caption | 14–15 |
| B to unsigned comparison | 59 | 58 |
| Review bridge | 21 | 25 |
| Decline bridge | 46 | 51 |
| Sign bridge | 24 | 28 |
| Right to compare paid route | 21 | 25 |
| B to paid comparison | 32 | 31 |

Across 13,808 emulated frames and 785 button-down events the lowest
frame-sampled SP after startup was `$DEE9`, 617 bytes above `$DC80`.
The initial search had 622 bytes of sampled margin. Sampling can miss
shorter dips between frames. These timings describe one deed in PyBoy.
Physical Chromatic response and instruction-level stack depth remain
unmeasured.
