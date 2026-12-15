#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."
region_tmp=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-region.XXXXXXXX")
trap 'rm -rf "$region_tmp"' EXIT

host_cc=${CC:-cc}
case $(uname -s) in
    Darwin) strip=(-Wl,-dead_strip); packed=(-fpack-struct=1 -Wl,-no_fixup_chains) ;;
    *) strip=(-Wl,--gc-sections); packed=(-fpack-struct=1) ;;
esac

(
    cd mine
    node house/art/export.mjs "$region_tmp" > "$region_tmp/font.log"
)
flags=(-std=c99 -Wall -Wextra -Werror -pedantic -Imine/src -Imine/campaign -Imine/house)
"$host_cc" "${flags[@]}" -ffunction-sections -fdata-sections "${strip[@]}" \
    -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN -I"$region_tmp" \
    acceptance/undertaking-hours/region/regional_test.c \
    mine/campaign/{survey,rail,reach,frontier,streets,tenders,trade,socket}.c \
    mine/campaign/hours/{regional,standing,gear,talents,careers,leaders,research,market,clock,hours,appeals,articles,crews,fuel,engineering}.c \
    -o "$region_tmp/regional-test"
"$region_tmp/regional-test"

for edition in v5 v6; do
    legacy=(-DMINE_HOUSE)
    if [[ $edition == v6 ]]; then legacy+=(-DMINE_TRIAL "${packed[@]}"); fi
    if ! "$host_cc" "${flags[@]}" -O2 -DMINE_CAMPAIGN "${legacy[@]}" \
        mine/campaign/tenders_test.c \
        mine/campaign/{vault,journal,survey,letters,shifts,estates,trade,council,sleeper,country,socket,reach,frontier,streets,rail,tenders}.c \
        mine/house/story.c mine/src/{fsm,world,world_ore,world_sites,placement,sim,sim_freight,sim_combat,sim_research}.c \
        -o "$region_tmp/tenders-$edition" 2> "$region_tmp/legacy-link.log"; then
        cat "$region_tmp/legacy-link.log" >&2
        exit 1
    fi
    printf 'Sixth Bell regression, %s\n' "$edition"
    "$region_tmp/tenders-$edition"
done
