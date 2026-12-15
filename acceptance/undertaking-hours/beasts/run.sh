#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cc=${CC:-cc}
case $(uname -s) in
  Darwin) discard=-Wl,-dead_strip ;;
  *) discard=-Wl,--gc-sections ;;
esac

core="mine/src/fsm.c mine/src/world.c mine/src/world_ore.c mine/src/world_sites.c
mine/src/placement.c mine/src/sim.c mine/src/sim_freight.c mine/src/sim_combat.c mine/src/sim_research.c"

"$cc" -std=c99 -O1 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$discard" -fsanitize=address,undefined \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house \
    "$here/encounters.c" $core mine/campaign/vault.c mine/campaign/hours/beasts.c \
    mine/campaign/hours/geology.c -o "$work/encounters"
"$work/encounters"

"$cc" -std=c99 -O1 -Wall -Wextra -Werror -pedantic -Imine/src \
    mine/tests/combat_test.c $core -o "$work/control"
"$work/control"
