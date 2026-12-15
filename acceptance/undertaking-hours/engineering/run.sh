#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
engineering_tmp=$(mktemp -d "${TMPDIR:-/tmp}/ono-engineering.XXXXXX")
trap 'rm -r "$engineering_tmp"' EXIT

case $(uname) in
    Darwin) strip_unused=-Wl,-dead_strip ;;
    *) strip_unused=-Wl,--gc-sections ;;
esac
(cd mine && node house/art/export.mjs "$engineering_tmp")
"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$strip_unused" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"$engineering_tmp" \
    acceptance/undertaking-hours/engineering/engine_test.c \
    mine/src/fsm.c mine/src/world.c mine/src/world_ore.c mine/src/world_sites.c \
    mine/src/placement.c mine/src/sim.c mine/src/sim_combat.c mine/src/sim_freight.c \
    mine/src/sim_research.c mine/campaign/hours/engineering.c mine/campaign/hours/beasts.c \
    mine/campaign/hours/geology.c mine/campaign/hours/research.c mine/campaign/hours/crews.c \
    mine/campaign/hours/fuel.c mine/house/story.c -o "$engineering_tmp/engine-test"
"$engineering_tmp/engine-test"
