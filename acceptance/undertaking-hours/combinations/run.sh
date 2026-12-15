#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
work=$(mktemp -d "${TMPDIR:-/tmp}/ono-combinations.XXXXXX")
trap 'rm -rf "$work"' EXIT

case $(uname -s) in
    Darwin) strip_unused=-Wl,-dead_strip,-no_fixup_chains ;;
    *) strip_unused=-Wl,--gc-sections ;;
esac

for story in bell stag moth petitions; do
    (cd mine && node campaign/hours/docket.mjs --story "$story" "$work/docket_$story.c")
done
(cd mine && node house/art/export.mjs "$work" >/dev/null)

build() {
    if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
        -ffunction-sections -fdata-sections "$strip_unused" \
        -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
        -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$work" "$@" 2>"$work/build.log"
    then
        cat "$work/build.log" >&2
        return 1
    fi
    awk '
        /^ld: warning: (alignment \(1\) of atom|pointer not aligned)/ { packed++; next }
        { print }
        END { if (packed) print "Host linker reported " packed " alignments in packed cartridge tables." }
    ' "$work/build.log" >&2
}

build -o "$work/patents" acceptance/undertaking-hours/patents/patent_test.c \
    mine/campaign/hours/research.c mine/campaign/hours/science.c \
    mine/campaign/hours/engineering.c mine/src/sim_research.c
"$work/patents"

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
build -o "$work/combinations" acceptance/undertaking-hours/combinations/check.c \
    "$@" "$work"/docket_*.c mine/house/story.c
"$work/combinations"
sh acceptance/undertaking-hours/engineering/run.sh
