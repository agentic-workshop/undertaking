#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
(cd mine && node house/art/export.mjs "$work" >/dev/null)
case $(uname -s) in
    Darwin) strip=-Wl,-dead_strip ;;
    *) strip=-Wl,--gc-sections ;;
esac

"${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic \
    -ffunction-sections -fdata-sections \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -I"${FACE_DIR:-$work}" \
    "$here/host.c" mine/campaign/hours/cabinet.c mine/campaign/hours/scroll.c \
    mine/campaign/hours/leaders.c mine/campaign/hours/clock.c mine/campaign/survey.c mine/campaign/reach.c \
    mine/campaign/frontier.c "$strip" -o "$work/house"
"$work/house"
