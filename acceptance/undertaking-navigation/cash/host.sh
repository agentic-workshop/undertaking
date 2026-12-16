#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../mine"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/ono-cash.XXXXXX")
trap 'rm -rf "$scratch"' EXIT

case "$(uname -s)" in
    Darwin) linker=-Wl,-dead_strip,-no_fixup_chains ;;
    *) linker=-Wl,--gc-sections ;;
esac

set --
for unit in fsm world world_ore world_sites placement sim sim_freight sim_combat sim_research; do
    set -- "$@" "src/$unit.c"
done
for unit in vault survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders; do
    set -- "$@" "campaign/$unit.c"
done
for unit in appeals articles beasts careers cases clock crews engineering fuel geology gear hours leaders loyalty market plans regional relics research risk security standing talents; do
    set -- "$@" "campaign/hours/$unit.c"
done
for dossier in bell stag moth petitions; do
    node campaign/hours/docket.mjs --story "$dossier" "$scratch/docket_$dossier.c"
    set -- "$@" "$scratch/docket_$dossier.c"
done

if ! "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -pedantic -O2 -fpack-struct=1 \
    -ffunction-sections -fdata-sections "$linker" \
    -DMINE_HOST -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Isrc -Icampaign -Icampaign/hours -Ihouse \
    "$here/host.c" "$@" house/story.c -o "$scratch/test" >"$scratch/build.log" 2>&1; then
    tail -60 "$scratch/build.log" >&2
    exit 1
fi
"$scratch/test"
