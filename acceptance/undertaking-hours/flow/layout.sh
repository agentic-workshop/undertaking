#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixture=${1:-"$here/layout.c"}
case "$fixture" in
    /*) ;;
    *) fixture=$PWD/$fixture ;;
esac
cd "$here/../../../mine"
work=$(mktemp -d "${TMPDIR:-/tmp}/ono-flow-layout.XXXXXX")
trap 'rm -rf "$work"' EXIT

case $(uname -s) in
    Darwin) strip_unused=-Wl,-dead_strip,-no_fixup_chains ;;
    *) strip_unused=-Wl,--gc-sections ;;
esac

# The display's GBDK include declares no symbols used by the row renderer.
mkdir "$work/gb"
: >"$work/gb/gb.h"
"${NODE:-node}" house/art/export.mjs "$work" >/dev/null
# Keep the numeric diagnostics readable as the production page enum grows.
awk '
    BEGIN { print "static const char *const page_names[PG_TOTAL]={" }
    /^enum Page \{/ { pages=1; next }
    pages && /^};/ { exit }
    pages {
        while (match($0,/PG_[A-Z_]+/)) {
            page=substr($0,RSTART,RLENGTH)
            if (page!="PG_TOTAL") printf "    [%s]=%c%s%c,\n",page,34,substr(page,4),34
            $0=substr($0,RSTART+RLENGTH)
        }
    }
    END { print "};" }
' campaign/album.h >"$work/flow_page_names.h"

# Pack both disclosures of each illustrated Codex leaf for the same compositor.
"${NODE:-node}" campaign/codex/compiler/pack.mjs "$work" --hours
set -- "$fixture" house/story.c "$work/codex_pages.c" "$work"/codex_bank*.c
for unit in fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research; do
    set -- "$@" "src/$unit.c"
done
for unit in vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders navigation desk land borough finance conclusion directory primer blocks lines range tutorial tutor_pages exchange waybill itinerary approach; do
    set -- "$@" "campaign/$unit.c"
done
for source in campaign/hours/*.c; do
    case ${source##*/} in
        giants.c|machinery.c|portraits*.c|stone.c|*_test.c) continue ;;
    esac
    set -- "$@" "$source"
done
for cycle in bell stag moth petitions; do
    "${NODE:-node}" campaign/hours/docket.mjs --story "$cycle" "$work/docket_$cycle.c"
    set -- "$@" "$work/docket_$cycle.c"
done

if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-unused-function -pedantic -O2 \
    -fpack-struct=1 -ffunction-sections -fdata-sections "$strip_unused" \
    '-D__at(x)=' -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Isrc -Icampaign -Icampaign/hours -Ihouse -I"$work" \
    "$@" -o "$work/layout" 2>"$work/compiler.log"; then
    cat "$work/compiler.log" >&2
    exit 1
fi
"$work/layout"
