#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hours-veterans.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
(cd mine && node house/art/export.mjs "$scratch" >/dev/null)
model='vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders'
pages='navigation desk land borough finance conclusion directory primer blocks lines range tutorial tutor_pages exchange waybill itinerary approach'
field='fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research'
set -- acceptance/undertaking-hours/veterans/check.c mine/house/story.c
for file in $model $pages; do set -- "$@" "mine/campaign/$file.c"; done
for file in $field; do set -- "$@" "mine/src/$file.c"; done
for file in mine/campaign/hours/*.c; do
    case "${file##*/}" in
        giants.c|machinery.c|portraits*.c|stone.c|*_test.c) continue ;;
    esac
    set -- "$@" "$file"
done
for cycle in bell stag moth petitions; do
    node mine/campaign/hours/docket.mjs --story "$cycle" "$scratch/docket_$cycle.c"
    set -- "$@" "$scratch/docket_$cycle.c"
done
if [ "$(uname -s)" = Darwin ]; then set -- "$@" -Wl,-no_fixup_chains; fi
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -O1 -fpack-struct=1 \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$scratch" \
    "$@" -o "$scratch/check" 2>"$scratch/compiler.log"; then
    cat "$scratch/compiler.log" >&2
    exit 1
fi
"$scratch/check"
