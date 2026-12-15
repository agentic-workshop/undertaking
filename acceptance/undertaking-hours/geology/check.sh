#!/bin/sh
set -eu
evidence=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$evidence/../../.."
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

set -- -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 -O2
case "$(uname -s)" in
    Darwin) discard=-Wl,-dead_strip ;;
    *) discard=-Wl,--gc-sections ;;
esac
mine_world='mine/src/world.c mine/src/world_sites.c mine/src/world_ore.c mine/src/placement.c'
flags='-DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN -Imine/src -Imine/campaign -Imine/house'

"${CC:-cc}" "$@" -ffunction-sections -fdata-sections "$discard" $flags \
    "$evidence/verify.c" mine/src/fsm.c mine/src/sim.c $mine_world \
    mine/campaign/hours/geology.c -o "$scratch/verify"
"$scratch/verify"

for test in world placement; do
    "${CC:-cc}" "$@" -Imine/src "mine/tests/${test}_test.c" $mine_world -o "$scratch/$test"
    "$scratch/$test"
done

[ "${HOURS_HOST_ONLY:-0}" != 1 ] || exit 0

lcc="${GBDK_HOME:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk}/bin/lcc"
set -- -DMINE_BANKED_ROM $flags
"$lcc" "$@" -c -o "$scratch/native.o" "$evidence/native.c"
"$lcc" "$@" -DGEOLOGY_DRAINAGE_BANK -Wf-bo71 -c -o "$scratch/drainage.o" "$evidence/native.c"
"$lcc" "$@" -Wf-bo70 -c -o "$scratch/geology.o" mine/campaign/hours/geology.c
for source in $mine_world; do
    unit=${source##*/}
    "$lcc" "$@" -c -o "$scratch/${unit%.c}.o" "$source"
done
"$lcc" -Wl-j -Wl-m -Wm-yC -Wm-ynGEOLOGYTEST -Wm-yt0x1B -Wm-yo128 -Wm-ya1 \
    -o "$scratch/probe.gbc" "$scratch"/*.o
"${PYTHON:-python3}" -B - "$scratch/probe.gbc" <<'PY'
import sys
from pathlib import Path
from pyboy import PyBoy

rom = Path(sys.argv[1])
address = next(
    int(parts[2], 16)
    for line in rom.with_suffix(".noi").read_text().splitlines()
    if len(parts := line.split()) == 3 and parts[1] == "_geology_test_result"
)
probe = PyBoy(str(rom), window="null", sound_emulated=False)
probe.set_emulation_speed(0)
try:
    for frames in range(1, 241):
        probe.tick(render=False, sound=False)
        result = probe.memory[address]
        if result:
            break
finally:
    probe.stop(save=False)
assert result == 0x7f, result
print(f"Native SM83 banked geology passed 3 deeds in {frames} frames (result {result:#04x}).")
PY
