#!/bin/sh
set -eu

cd "$(dirname "$0")/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-cases.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
hours=mine/campaign/hours
fixture=acceptance/undertaking-hours/cases/contract.c
node "$hours/docket.mjs" --check
for cycle in bell stag moth petitions; do
    node "$hours/docket.mjs" --story "$cycle" "$scratch/docket_$cycle.c"
done
(cd mine && node house/art/export.mjs "$scratch" >/dev/null)

case "$(uname)" in
    Darwin) gc=-Wl,-dead_strip ;;
    *) gc=-Wl,--gc-sections ;;
esac
"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic \
    -ffunction-sections -fdata-sections "$gc" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -I"$hours" -Imine/house -I"$scratch" \
    "$fixture" "$hours/cases.c" "$hours/casebook.c" "$hours/appeals.c" "$hours/relics.c" \
    "$hours/standing.c" "$hours/research.c" "$hours/science.c" mine/campaign/rail.c \
    mine/campaign/survey.c "$scratch"/docket_*.c -o "$scratch/check"
"$scratch/check"

if [ "$#" -eq 1 ] && [ "$1" = "--native" ]; then
    lcc=${LCC:-"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"}
    bank=70
    for src in "$hours/casebook.c" "$hours/cases.c" "$scratch"/docket_*.c; do
        obj="$scratch/$(basename "$src" .c).o"
        "$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
            -Imine/src -Imine/campaign -I"$hours" -Imine/house -I"$scratch" \
            -Wf-bo"$bank" -c -o "$obj" "$src"
        size=$(awk -v bank="_CODE_$bank" '$1=="A" && $2==bank {print $4}' "$obj")
        test -n "$size"
        test "$((0x$size))" -le 15500
        printf 'Native %s: %d bytes\n' "$(basename "$src")" "$((0x$size))"
        bank=$((bank+1))
    done
fi
