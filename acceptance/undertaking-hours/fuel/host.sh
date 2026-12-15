#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
(cd mine && node house/art/export.mjs "$out" >/dev/null)

if [ "$(uname -s)" = Darwin ]; then
    linker=-Wl,-dead_strip,-no_fixup_chains
else
    linker=-Wl,--gc-sections
fi

"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$linker" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"$out" \
    "$here/fuel_test.c" \
    mine/src/fsm.c mine/src/world.c mine/src/world_ore.c mine/src/world_sites.c \
    mine/src/placement.c mine/src/sim.c mine/src/sim_freight.c mine/house/story.c \
    mine/campaign/survey.c mine/campaign/shifts.c mine/campaign/reach.c \
    mine/campaign/hours/fuel.c mine/campaign/hours/crews.c \
    mine/campaign/hours/engineering.c mine/campaign/hours/geology.c \
    mine/campaign/hours/research.c mine/campaign/hours/market.c \
    mine/campaign/hours/hours.c mine/campaign/hours/appeals.c mine/campaign/hours/articles.c mine/campaign/hours/standing.c \
    mine/campaign/hours/regional.c mine/campaign/hours/gear.c \
    mine/campaign/hours/talents.c mine/campaign/hours/risk.c \
    mine/campaign/hours/security.c mine/campaign/hours/loyalty.c \
    mine/campaign/hours/leaders.c mine/campaign/hours/careers.c \
    -o "$out/fuel-test"
"$out/fuel-test"
