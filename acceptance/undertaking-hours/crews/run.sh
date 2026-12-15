#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
crew_tmp=$(mktemp -d "${TMPDIR:-/tmp}/ono-crew-fixture.XXXXXX")
trap 'rm -r "$crew_tmp"' EXIT

(cd mine && node house/art/export.mjs "$crew_tmp")
"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"$crew_tmp" \
    acceptance/undertaking-hours/crews/test.c \
    mine/src/fsm.c mine/src/world.c mine/src/world_ore.c mine/src/world_sites.c \
    mine/src/placement.c mine/src/sim.c mine/src/sim_freight.c mine/src/sim_combat.c \
    mine/campaign/hours/crews.c mine/campaign/hours/roster_pit.c \
    mine/campaign/hours/engineering.c mine/campaign/hours/fuel.c \
    mine/campaign/hours/geology.c mine/campaign/hours/beasts.c \
    -o "$crew_tmp/fixture"
"$crew_tmp/fixture"
