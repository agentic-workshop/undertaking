#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/steward-model.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
export TMPDIR="$scratch"
model='vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders'
field='fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research'
mode=${1:-candidate}
fixture=$here/model.c
case "$mode" in
    baseline|candidate) ;;
    fixture)
        case "${2:-}" in
            /*.c) fixture=$2 ;;
            *) printf '%s\n' 'Pass an absolute C fixture path.' >&2; exit 2 ;;
        esac ;;
    *) printf '%s\n' 'Use baseline, candidate or fixture.' >&2; exit 2 ;;
esac
set -- "$fixture" mine/house/story.c
for file in $model; do set -- "$@" "mine/campaign/$file.c"; done
for file in $field; do set -- "$@" "mine/src/$file.c"; done
for file in mine/campaign/hours/*.c; do
    case "${file##*/}" in
        giants.c|glossary*.c|machinery.c|portraits*.c|stone.c|*_test.c) continue ;;
    esac
    set -- "$@" "$file"
done
for cycle in bell stag moth petitions; do
    node mine/campaign/hours/docket.mjs --story "$cycle" "$scratch/docket_$cycle.c"
    set -- "$@" "$scratch/docket_$cycle.c"
done
(cd mine && node house/art/export.mjs "$scratch" > "$scratch/font.log")
if [ "$(uname -s)" = Darwin ]; then set -- "$@" -Wl,-dead_strip,-no_fixup_chains; else set -- "$@" -Wl,--gc-sections; fi
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -O1 -fpack-struct=1 \
    -ffunction-sections -fdata-sections -DMINE_HOST -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$scratch" \
    "$@" -o "$scratch/model" 2>"$scratch/build.log"; then
    cat "$scratch/build.log" >&2
    exit 1
fi
if [ "$mode" = baseline ]; then
    "$scratch/model" baseline
else
    "$scratch/model"
fi
