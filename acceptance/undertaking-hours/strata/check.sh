#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."

scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
target="$scratch/campaign-hours"
out="${1:-$PWD/acceptance/undertaking-hours/strata}"

(cd mine && node campaign/mine/export.mjs "$target" --hours)
flags=(-std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1
       -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN
       -Imine/src -Imine/campaign -Imine/house "-I$target")
fixture=acceptance/undertaking-hours/strata
"${CC:-cc}" "${flags[@]}" "$fixture/host.c" mine/campaign/hours/{stone,geology}.c \
    mine/src/{world,world_ore,world_sites,placement}.c -o "$scratch/stone"
"$scratch/stone"

"${CC:-cc}" "${flags[@]}" -Wno-missing-field-initializers "$fixture/detail.c" \
    mine/src/{zoom_render,zoom_projection,zoom_objects}.c \
    "$target"/obj/{art_assets,elevation,zoom_assets,zoom_patterns_a,zoom_patterns_b,zoom_patterns_c}.c \
    -o "$scratch/detail"
"$scratch/detail" "$scratch/idle.ppm" "$scratch/pulse.ppm"

"${STRATA_PYTHON:-python3}" "$fixture/atlas.py" "$target" "$out" \
    --detail-frames "$scratch/idle.ppm" "$scratch/pulse.ppm"
