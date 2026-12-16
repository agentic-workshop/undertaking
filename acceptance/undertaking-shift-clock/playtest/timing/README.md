# Controls and timing on 546c5bca

Tested the linked CGB cartridge in PyBoy 2.9.0 and the portable Binjgb player. The measures below use LCD frames. They describe these runs and their specific input tapes.

| Input or scene | Result |
| --- | --- |
| [Original gallery presses](gallery-pulse.json) | Four-frame presses with either one or four released frames, at 38 offsets. Both players passed all 152 candidate trials. At one released frame the historical comparison passed 16 in Binjgb and 26 in PyBoy out of 38 each. |
| [Busy yard](dense.json) | 24 machines and three enemies. Both gaps passed at all 24 offsets. |
| [Turn or change direction](directions.json) | Four D-pad combinations each passed all 38 offsets. These include a second direction during a hold and a fresh press with the other direction held. |
| [Continuous Down](hold.json) and [38 start times](holds.json) | With a 74-frame hold and a separate last tap, both players moved through each row from depth 4 to 15. All 76 sequences finished at 15. The first response took one to three frames. The first repeat followed the first move by 15 to 17 frames. |
| [A+B](chord.json) | Both mine lenses, the command panel, mixed inputs and the map passed. |
| [Strict pacing](pacing.json) | 35 measured cases and five setup records. 7,183 measured LCD frames. The longest interval between measured simulation ticks was 24 frames. The busiest frame used 33 objects. No scanline exceeded ten. No timing or display exceptions. |
| [Sky and clock](../../dial/pit/sky.json) | The four districts passed the comparison with the earlier portrait ROM. The tests account for the new instrument's footprint. |

The input change is confined to the running 1× overview in the Hours build. After the usual 14-poll hold, subsequent repeats alternate six and five foreground polls. A fresh press still acts immediately. At 3× and in menus the repeat interval stays at five polls. The phase uses a bit of the existing timer. Equal moves can land on different LCD frames in the two emulators.

## Reproduce from the project root

The [historic controls](../../../undertaking-hours/qualification/controls/README.md) supply the original comparison ROM and journal. Keep the matching `.noi` and compiler listing after linking.

```sh
set -e
py=${PYTHON:-python3}
hours=acceptance/undertaking-hours
q="$hours/qualification"
proof=acceptance/undertaking-shift-clock
build=mine/build/campaign-hours
rom="$build/undertaking.gbc"
work=$(mktemp -d)
"$py" -B "$q/controls/baselines.py" extract "$work/controls"
"$py" -B "$hours/journeys/archive.py" restore "$hours/journeys/journals.zip" "$work/routes"
base="$work/controls/candidate09/undertaking.gbc"
trace="$q/pulse/original-gallery.json"
book="$work/routes/commission/book.sav"
runtime=SignalLostResearchStation/build/web/js
"$py" -B "$q/pacing/replay.py" --rom "$rom" --out "$work/pacing" --strict
"$py" -B "$q/chord/replay.py" --rom "$rom" --out "$work/chord"
"$py" -B "$q/pulse/dense.py" --baseline "$base" --rom "$rom" --mine mine --phases 24 --out "$work/dense.json"
"$py" -B "$q/pulse/check.py" --baseline "$base" --rom "$rom" --trace "$trace" --book "$book" --runtime "$runtime" --phases 38 --output "$work/pulse.json"
"$py" -B "$q/pulse/hold.py" --baseline "$base" --rom "$rom" --trace "$trace" --book "$book" --runtime "$runtime" --out "$work/hold.json"
"$py" -B "$proof/playtest/timing/holds.py" --rom "$rom" --book "$book" --out "$work/holds.json"
"$py" -B "$q/pulse/directions.py" --rom "$rom" --trace "$trace" --book "$book" --listing "$build/obj/hal.lst" --out "$work/directions.json"
```
