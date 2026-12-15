#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/../../../.." && pwd)
cd "$root"
work=$(mktemp -d "${TMPDIR:-/tmp}/ono-appeals.XXXXXX")
trap 'rm -rf "$work"' EXIT HUP INT TERM

(cd mine && "${NODE:-node}" house/art/export.mjs "$work" >/dev/null)
for cycle in bell stag moth petitions; do
    "${NODE:-node}" mine/campaign/hours/docket.mjs --story "$cycle" "$work/docket_$cycle.c"
done

case $(uname -s) in
    Darwin) strip_unused=-Wl,-dead_strip,-no_fixup_chains ;;
    *) strip_unused=-Wl,--gc-sections ;;
esac
set -- -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house "-I$work"

"${CC:-cc}" "$@" -std=c99 -Wall -Wextra -Werror -pedantic \
    -ffunction-sections -fdata-sections -fsanitize=address,undefined "$strip_unused" \
    acceptance/undertaking-hours/appeals/model/check.c \
    mine/campaign/survey.c \
    mine/campaign/hours/appeals.c mine/campaign/hours/cases.c mine/campaign/hours/standing.c \
    mine/campaign/hours/relics.c mine/campaign/hours/clock.c "$work"/docket_*.c \
    -o "$work/check"
"$work/check"

if [ -n "${LCC:-}" ]; then
    "$LCC" "$@" -DMINE_BANKED_ROM -Wf-bo70 -c -o "$work/appeals.o" mine/campaign/hours/appeals.c
    awk '/^A _CODE_70 / { print "Appeals bank 0x" $4 " bytes"; seen=1 }
         /^A _(DATA|INITIALIZED) / && $4 != "0" { ram=1 }
         END { if (!seen || ram) exit 1 }' "$work/appeals.o"
    code=$(awk '/^A _CODE_70 / { print $4 }' "$work/appeals.o")
    test "$((0x$code))" -le 15500
fi
