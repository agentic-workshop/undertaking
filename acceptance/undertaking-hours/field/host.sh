#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

if [ "$(uname -s)" = Darwin ]; then
    discard=-Wl,-dead_strip
else
    discard=-Wl,--gc-sections
fi

${CC:-cc} -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 -ffunction-sections -fdata-sections \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN -Imine/src -Imine/campaign -Imine/house \
    "$here/host.c" mine/src/ui.c mine/src/fsm.c mine/src/world.c mine/src/world_ore.c \
    mine/src/world_sites.c mine/src/placement.c mine/src/sim.c mine/src/sim_freight.c \
    mine/src/sim_combat.c mine/src/sim_research.c mine/src/zoom_controls.c \
    mine/campaign/hours/field.c mine/campaign/hours/geology.c mine/campaign/hours/engineering.c \
    mine/campaign/hours/crews.c mine/campaign/hours/fuel.c mine/campaign/hours/beasts.c \
    "$discard" -o "$work/host"
"$work/host"
