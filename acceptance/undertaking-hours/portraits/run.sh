#!/bin/sh
# From the repository root. PYTHON must provide PyBoy and Pillow.
set -eu
output=${1:?Specify a scratch directory}
lcc=${LCC:-"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"}
python=${PYTHON:-python3}
path=acceptance/undertaking-hours/portraits
mkdir -p "$output"
node mine/campaign/hours/portraits.mjs "$output"
node "$path/source-check.mjs" "$output"

for bank in 70 71; do
    name=portraits
    if [ "$bank" = 71 ]; then name=portraits_reach; fi
    "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
        -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
        -Imine/src -Imine/campaign -Imine/house -I"$output" -fsyntax-only "mine/campaign/hours/$name.c"
    [ "${HOURS_HOST_ONLY:-0}" != 1 ] || continue
    "$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
        -Imine/src -Imine/campaign -Imine/house -I"$output" -Wf-bo"$bank" \
        -c -o "$output/$name.o" "mine/campaign/hours/$name.c"
done
[ "${HOURS_HOST_ONLY:-0}" != 1 ] || exit 0
"$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"$output" -c -o "$output/probe.o" "$path/probe.c"
"$lcc" -Wl-m -Wl-j -Wm-yC -Wm-ynHOURSPROBE -Wm-yt0x1B -Wm-yo128 \
    -o "$output/probe.gbc" "$output/probe.o" "$output/portraits.o" "$output/portraits_reach.o"
"$python" "$path/native-check.py" "$output"
