#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
operation_tmp=$(mktemp -d "${TMPDIR:-/tmp}/ono-operation.XXXXXX")
trap 'rm -r "$operation_tmp"' EXIT

if [ "$(uname -s)" = Darwin ]; then
    linker=-Wl,-dead_strip,-no_fixup_chains
else
    linker=-Wl,--gc-sections
fi

set --
for unit in fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research; do
    set -- "$@" "mine/src/$unit.c"
done
for unit in vault survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders; do
    set -- "$@" "mine/campaign/$unit.c"
done
for unit in appeals articles beasts careers cases clock crews engineering fuel geology gear hours leaders loyalty market plans regional relics research risk security standing talents; do
    set -- "$@" "mine/campaign/hours/$unit.c"
done
for dossier in bell stag moth petitions; do
    (cd mine && node campaign/hours/docket.mjs --story "$dossier" "$operation_tmp/docket_$dossier.c")
    set -- "$@" "$operation_tmp/docket_$dossier.c"
done
set -- "$@" mine/house/story.c

"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$linker" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house \
    acceptance/undertaking-hours/operation/test.c "$@" \
    -o "$operation_tmp/test"
"$operation_tmp/test"
