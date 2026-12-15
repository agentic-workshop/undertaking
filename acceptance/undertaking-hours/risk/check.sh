#!/bin/sh
set -eu

cd "$(dirname "$0")/../../.."
scratch=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-risk.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT HUP INT TERM

case $(uname -s) in
    Darwin) gc=-Wl,-dead_strip ;;
    *) gc=-Wl,--gc-sections ;;
esac

(cd mine && node house/art/export.mjs "$scratch")

"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -pedantic \
    -ffunction-sections -fdata-sections "$gc" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"$scratch" \
    acceptance/undertaking-hours/risk/check.c \
    mine/campaign/hours/risk.c mine/campaign/hours/watch.c \
    mine/campaign/hours/security.c mine/campaign/hours/gear.c \
    mine/campaign/shifts.c mine/campaign/letters.c \
    -o "$scratch/check"
"$scratch/check"

if [ "$#" -gt 0 ]; then
    lcc=$1
    shift
    for module in risk watch; do
        "$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
            -Imine/src -Imine/campaign -Imine/house -I"$scratch" -Wf-bo70 \
            -c -o "$scratch/$module.o" "mine/campaign/hours/$module.c"
        printf '%s ' "$module"
        awk '/^A _CODE_70 / {print "bank code size 0x" $4; found=1} END {exit !found}' "$scratch/$module.o"
    done
fi
