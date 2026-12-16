#!/bin/sh
set -eu

if [ "$#" -ne 6 ]; then
    printf '%s\n' "Usage: $0 MODEL_TSV NATIVE_DIR EXTENDED_DIR BASELINE_DIR SUMMARY_JSON INDEX_JSON" >&2
    exit 2
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "${PYTHON:-python3}" -B "$here/metrics.py" "$5" \
    --model "$1" --native "$2" --long "$3" --baseline-native "$4" --manifest "$6"
