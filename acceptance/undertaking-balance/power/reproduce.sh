#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
suite=acceptance/undertaking-balance/power
work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-power.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
make -C mine -f Makefile -f "../$suite/Makefile" power_work="$work" \
    campaign-balance-power campaign-balance-power-native
"$work/power" 1024 > "$work/replays.csv"
"$work/power-native" 1024 > "$work/native.csv"
"$work/power" --gates > "$work/gates.csv"
"$work/power-native" --gates > "$work/native-gates.csv"
python3 -B "$suite/summarize.py" "$work" "$@"
