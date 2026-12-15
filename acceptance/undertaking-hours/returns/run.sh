#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
work=$(mktemp -d "${TMPDIR:-/tmp}/ono-returns.XXXXXX")
trap 'rm -rf "$work"' EXIT

case $(uname -s) in
    Darwin) strip_unused=-Wl,-dead_strip,-no_fixup_chains ;;
    *) strip_unused=-Wl,--gc-sections ;;
esac
(cd mine && node house/art/export.mjs "$work" >/dev/null)
for story in bell stag moth petitions; do
    (cd mine && node campaign/hours/docket.mjs --story "$story" "$work/docket_$story.c")
done

set --
for unit in fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research; do
    set -- "$@" "mine/src/$unit.c"
done
for unit in vault survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders finance; do
    set -- "$@" "mine/campaign/$unit.c"
done
for unit in appeals articles beasts careers cases clock crews engineering fuel geology gear hours hours_pages leaders loyalty market plans regional relics research risk roster science security standing talents watch; do
    set -- "$@" "mine/campaign/hours/$unit.c"
done
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$strip_unused" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$work" \
    acceptance/undertaking-hours/returns/check.c "$@" "$work"/docket_*.c \
    mine/house/story.c -o "$work/check" 2>"$work/build.log"
then
    cat "$work/build.log" >&2
    exit 1
fi
awk '
    /^ld: warning: (alignment \(1\) of atom|pointer not aligned)/ { packed++; next }
    { print }
    END { if (packed) print "Host linker reported " packed " alignments in packed cartridge tables." }
' "$work/build.log" >&2
"$work/check"

for edition in Classic Trial; do
    set --
    if [ "$edition" = Trial ]; then set -- -DMINE_TRIAL; fi
    "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
        -ffunction-sections -fdata-sections "$strip_unused" "$@" \
        -DMINE_HOUSE -DMINE_CAMPAIGN -Imine/src -Imine/campaign -Imine/house \
        acceptance/undertaking-hours/returns/legacy.c mine/campaign/trade.c -o "$work/legacy"
    "$work/legacy" "$edition"
done

[ "${HOURS_HOST_ONLY:-0}" != 1 ] || exit 0

lcc=${LCC:-"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"}
if [ -x "$lcc" ]; then
    for unit in finance trade hours/leaders hours/roster hours/science hours/glossary_studies; do
        "$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
            -Imine/src -Imine/campaign -Imine/house -I"$work" -Wf-bo70 \
            -c -o "$work/${unit##*/}.o" "mine/campaign/$unit.c"
        size=$(awk '/^A _CODE_70 / {print $4; found=1} END {exit !found}' "$work/${unit##*/}.o")
        test "$((0x$size))" -le 15500
        printf '%s.c bank bytes 0x%s\n' "$unit" "$size"
    done
fi
