#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../../.."
output=$(mktemp -d "${TMPDIR:-/tmp}/hours-leaders.XXXXXXXX")
trap 'rm -rf "$output"' EXIT
case $(uname -s) in
  Darwin) discard=-Wl,-no_fixup_chains,-dead_strip ;;
  *) discard=-Wl,--gc-sections ;;
esac
(cd mine && node house/art/export.mjs "$output" >/dev/null)
for story in bell stag moth petitions; do
  (cd mine && node campaign/hours/docket.mjs --story "$story" "$output/docket_$story.c") >/dev/null
done
if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -ffunction-sections -fdata-sections "$discard" \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$output" \
  -o "$output/check" \
  acceptance/undertaking-hours/{leaders,careers}/check.c \
  mine/campaign/{vault,journal,survey,letters,shifts,estates,trade,council,sleeper,country,socket,reach,frontier,streets,rail,tenders,directory}.c \
  mine/campaign/hours/{hours,hours_pages,appeals,articles,leaders,roster,careers,loyalty,plans,orders,crews,fuel,market,regional,research,science,engineering,geology,relics,cases,risk,watch,gear,security,standing,talents,clock}.c \
  "$output"/docket_*.c \
  mine/house/story.c mine/src/{fsm,world,world_ore,world_sites,placement,sim,sim_freight,sim_combat,sim_research}.c \
  2>"$output/build.log"; then
    cat "$output/build.log" >&2
    exit 1
fi
# Packed legacy text tables produce expected warnings under Apple ld.
awk '!/pointer not aligned in/' "$output/build.log" >&2
"$output/check"
