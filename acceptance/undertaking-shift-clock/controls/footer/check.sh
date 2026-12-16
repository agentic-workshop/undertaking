#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mine=$(CDPATH= cd -- "$here/../../../../mine" && pwd)
font="$mine/build/campaign-hours"
if [ "$#" -gt 0 ]; then font=$1; fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
case $(uname -s) in
    Darwin) discard=-Wl,-dead_strip ;;
    *) discard=-Wl,--gc-sections ;;
esac
cc -std=c99 -Wall -Wextra -Werror -pedantic -DMINE_HOUSE -DMINE_CAMPAIGN -DMINE_TRIAL -DMINE_HOURS \
    -I"$mine/src" -I"$mine/house" -I"$mine/campaign" -I"$font" \
    "$here/check.c" "$mine/campaign/hours/scroll.c" "$mine/campaign/hours/clock.c" \
    -ffunction-sections "$discard" -o "$work/check"
"$work/check"
