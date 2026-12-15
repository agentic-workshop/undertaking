#!/bin/sh
# Start once and follow every branch through fresh emulator boots.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${PYTHON:=python3}"
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "usage: $0 NEW_DIRECTORY [undertaking.gbc]" >&2
    exit 2
fi
out=$1
rom=${2:-"$here/../../../mine/build/campaign-hours/undertaking.gbc"}
if [ -e "$out" ] || [ -L "$out" ]; then
    echo "Use a fresh output directory to keep partial runs separate." >&2
    exit 2
fi
mkdir -p "$out"
unset PYTHONOPTIMIZE UNDERTAKING_TRIAL
export UNDERTAKING_HOURS=1
for script in "$here/play.py" "$here/gallery/play_gallery.py" \
    "$here/protection/play_protection.py" "$here/market/play_market.py" \
    "$here/depths/play_depths.py" \
    "$here/../testimony/inquest/play_inquest.py" "$here/../testimony/stag/play_stag.py" \
    "$here/../testimony/moth/play_moth.py" \
    "$here/../testimony/civic/play_civic.py" \
    "$here/../testimony/court/play_court.py"; do
    "$PYTHON" -B "$script" "$out" --rom "$rom"
done
"$PYTHON" -B "$here/visits.py" "$out"
"$PYTHON" -B "$here/archive.py" pack "$out" "$out.zip"
"$PYTHON" -B "$here/archive.py" verify "$out.zip"
