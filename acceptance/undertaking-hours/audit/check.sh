#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-audit.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT HUP INT TERM

case $(uname -s) in
    Darwin) discard=-Wl,-dead_strip,-no_fixup_chains ;;
    *) discard=-Wl,--gc-sections ;;
esac

(cd mine && node house/art/export.mjs "$scratch" > /dev/null)
set -- acceptance/undertaking-hours/audit/check.c mine/house/story.c
for file in vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders navigation desk land borough finance conclusion directory primer blocks lines range tutorial tutor_pages exchange waybill itinerary approach; do
    set -- "$@" "mine/campaign/$file.c"
done
for file in fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research; do
    set -- "$@" "mine/src/$file.c"
done
for file in mine/campaign/hours/*.c; do
    case "${file##*/}" in
        giants.c|machinery.c|portraits*.c|stone.c) continue ;;
    esac
    set -- "$@" "$file"
done
for cycle in bell stag moth petitions; do
    node mine/campaign/hours/docket.mjs --story "$cycle" "$scratch/docket_$cycle.c"
    set -- "$@" "$scratch/docket_$cycle.c"
done
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -pedantic -O1 \
    -fpack-struct=1 -ffunction-sections -fdata-sections "$discard" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -I mine/src -I mine/campaign -I mine/campaign/hours -I mine/house -I "$scratch" \
    "$@" -o "$scratch/check" 2>"$scratch/compiler.log"; then
    cat "$scratch/compiler.log" >&2
    exit 1
fi
"$scratch/check"
