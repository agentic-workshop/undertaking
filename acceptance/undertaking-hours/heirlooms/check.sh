#!/bin/sh
set -eu

cd "$(dirname "$0")/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hours-heirlooms.XXXXXX")
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
case $(uname -s) in
    Darwin) discard=-Wl,-dead_strip,-no_fixup_chains ;;
    *) discard=-Wl,--gc-sections ;;
esac

(cd mine && node house/art/export.mjs "$scratch")
node mine/campaign/hours/docket.mjs --check
for cycle in bell stag moth petitions; do
    node mine/campaign/hours/docket.mjs --story "$cycle" "$scratch/docket_$cycle.c"
done

set -- -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house "-I$scratch"

# The signed fixture supplies rail_count() for dossiers that need a route.
# The new itinerary also needs the production trip calculator. Keep the
# former local to the fixture and link the latter without a symbol clash.
"${CC:-cc}" "$@" -std=c99 -g -Wall -Wextra -Werror -pedantic \
    -ffunction-sections -fdata-sections -fsanitize=address,undefined \
    -Drail_count=map_rail_count -c mine/campaign/rail.c -o "$scratch/rail.o"

"${CC:-cc}" "$@" -std=c99 -g -Wall -Wextra -Werror -pedantic \
    -ffunction-sections -fdata-sections -fsanitize=address,undefined "$discard" \
    acceptance/undertaking-hours/heirlooms/heirloom_test.c \
    mine/campaign/conclusion.c mine/campaign/survey.c mine/campaign/sleeper.c \
    mine/campaign/hours/ascent.c mine/campaign/hours/clock.c \
    mine/campaign/reach.c "$scratch/rail.o" \
    mine/campaign/hours/cases.c mine/campaign/hours/standing.c mine/campaign/hours/regional.c \
    mine/campaign/hours/relics.c mine/campaign/hours/treasury.c "$scratch"/docket_*.c \
    -o "$scratch/heirloom_test"
"$scratch/heirloom_test"

if [ "${HOURS_HOST_ONLY:-0}" != 1 ] && [ -n "${LCC:-}" ]; then
    "$LCC" "$@" -DMINE_BANKED_ROM -Wf-bo70 -c -o "$scratch/relics.o" mine/campaign/hours/relics.c
    "$LCC" "$@" -DMINE_BANKED_ROM -Wf-bo71 -c -o "$scratch/treasury.o" mine/campaign/hours/treasury.c
    "$LCC" "$@" -DMINE_BANKED_ROM -Wf-bo26 -c -o "$scratch/conclusion.o" mine/campaign/conclusion.c
    awk '/^A _CODE_[0-9]+ / { print FILENAME, $2, "0x" $4 }
         /^A _(DATA|INITIALIZED) / && $4 != "0" { exit 1 }' "$scratch"/*.o
fi
