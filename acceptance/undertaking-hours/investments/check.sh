#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-fittings.XXXXXXXX")
trap 'rm -rf "$work"' EXIT HUP INT TERM
cd "$here/../../../mine"
node house/art/export.mjs "$work"
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null
for docket in bell moth petitions stag; do
    node campaign/hours/docket.mjs --story "$docket" "$work/docket_$docket.c"
done

if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    FIT_TEST="$here/check.c" FIT_WORK="$work" hours-fittings-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
DISCARD_UNUSED := -Wl,-dead_strip
else
DISCARD_UNUSED := -Wl,--gc-sections
endif
.PHONY: hours-fittings-host
hours-fittings-host:
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -I"$(FIT_WORK)" -Icampaign/hours "$(FIT_TEST)" $(C_HOST) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $(FIT_WORK)/docket_*.c \
	  $(JOURNAL_LDFLAGS) $(DISCARD_UNUSED) -o "$(FIT_WORK)/host"
MAKE
then
    tail -80 "$work/build.log" >&2
    exit 1
fi
"$work/host"

if [ "$#" -gt 0 ]; then
    for module in security gear; do
        "$1" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
            -Isrc -Icampaign -Ihouse -I"$work" -Wf-bo70 \
            -c -o "$work/$module.o" "campaign/hours/$module.c"
        printf '%s ' "$module"
        awk '/^A _CODE_70 / {print "bank bytes 0x" $4; found=1} END {exit !found}' "$work/$module.o"
    done
fi
