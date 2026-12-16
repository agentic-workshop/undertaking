# Mine hand speech

The [line register](../../../../mine/campaign/menu/voices-lines.mjs) is shared by the event selector and the cartridge's speech atlas. Each group records the required live condition. A group contains four or more variants, and each of the seven intruders has its own group. Station and recent utterances vary the wording without changing simulation randomness.

Run the following from the project root to fit every line to the cartridge glyph advances and check representative selector transitions with a host compiler.

```sh
voice_check=$(mktemp -d)
node mine/campaign/menu/voices-index.mjs "$voice_check/voices_gen.h"
cc -std=c11 -Wall -Wextra -Werror -DMINE_HOURS \
  -Imine/src -Imine/campaign -Imine/campaign/menu -I"$voice_check" \
  acceptance/undertaking-navigation/voices/lines/selector-test.c \
  -o "$voice_check/selector-test"
"$voice_check/selector-test"
```

The cases cover posted drills and gun crews, alternating speakers and lines, observed sales, the pit expense line, wages, fuel, stalled haulage, damage, lighting, seven intruder contacts, a giant about to shove, a hand's attack, and relief after an intruder falls. A working hand keeps their turn beside a stopped post. The cases also check line expiry on movement out of view, reassignment, a changed pit or a simulation jump.

The [native replay record](calm-shift.json) identifies the reviewed ROM and the milestone saves used for the 1× and 3× captures. The Nine Bells hand changes the wording on successive work lines and reacts to a real ore sale. With both drills staffed, the two posts alternate. In each lens, going to the Desk and back preserves the field tick, the speaker and the LCD pixels inside the speech bubble. The replay uses controller input and reads the resulting state.

```sh
python3 acceptance/undertaking-navigation/voices/lines/natural.py \
  /path/to/undertaking.gbc /path/to/captures --scale 3 --pair
python3 acceptance/undertaking-navigation/voices/lines/natural.py \
  /path/to/undertaking.gbc /path/to/captures-return --scale 3 --round-trip
```
