#!/bin/sh
# Replay all one hundred campaign stages on the linked Clock Edition.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
hours="$here/../../../undertaking-hours"
: "${PYTHON:=python3}"
if [ "$#" -ne 2 ]; then
    echo "usage: $0 NEW_DIRECTORY LINKED_UNDERTAKING.gbc" >&2
    exit 2
fi
out=$1
rom=$2
if [ -e "$out" ] || [ -L "$out" ] || [ -e "$out.zip" ] || [ -L "$out.zip" ]; then
    echo "Choose a fresh output directory and archive name." >&2
    exit 2
fi
if [ ! -f "$rom" ] || [ ! -f "${rom%.*}.noi" ]; then
    echo "Supply the linked cartridge and its adjacent .noi file." >&2
    exit 2
fi
mkdir "$out"
unset PYTHONOPTIMIZE UNDERTAKING_TRIAL
export UNDERTAKING_HOURS=1
"$PYTHON" -B "$hours/journeys/play.py" "$out" --rom "$rom"
"$PYTHON" -B "$hours/journeys/gallery/play_gallery.py" "$out" --rom "$rom"
"$PYTHON" -B "$here/clock_routes.py" protection "$out" --rom "$rom"
"$PYTHON" -B "$here/clock_routes.py" market "$out" --rom "$rom"
"$PYTHON" -B "$here/clock_routes.py" depths "$out" --rom "$rom"
for chapter in inquest stag moth civic court; do
    "$PYTHON" -B "$hours/testimony/$chapter/play_$chapter.py" "$out" --rom "$rom"
done
"$PYTHON" -B "$hours/journeys/visits.py" "$out"
"$PYTHON" -B "$hours/journeys/archive.py" pack "$out" "$out.zip"
"$PYTHON" -B "$here/compare.py" "$out.zip" > "$out/comparison.json"
