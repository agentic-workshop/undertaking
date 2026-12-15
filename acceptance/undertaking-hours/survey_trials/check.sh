#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
model='vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders'
pages='navigation desk land borough finance conclusion directory primer blocks lines range tutorial tutor_pages exchange waybill itinerary approach'
field='fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research'
set -- "$here/trials.c" mine/house/story.c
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
(cd mine && node house/art/export.mjs "$scratch" > "$scratch/font.log")
if [ "$(uname -s)" = Darwin ]; then set -- "$@" -Wl,-no_fixup_chains; fi
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -O1 -fpack-struct=1 \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$scratch" \
    "$@" -o "$scratch/survey-trials" 2>"$scratch/build.log"; then
    cat "$scratch/build.log" >&2
    exit 1
fi
"$scratch/survey-trials"
