#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../mine"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null

# Read the same source and flag lists as the cartridge. This target builds
# only one host binary and its generated assets in scratch.
if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    CLOCK_TEST="$here/host.c" CLOCK_WORK="$work" hours-clock-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
DISCARD_UNUSED := -Wl,-dead_strip
else
DISCARD_UNUSED := -Wl,--gc-sections
endif
.PHONY: hours-clock-host
hours-clock-host: $(addprefix $(CLOCK_WORK)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(CLOCK_WORK)" "$(CLOCK_TEST)" $(C_HOST) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(DISCARD_UNUSED) -o "$(CLOCK_WORK)/host"
$(CLOCK_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* $@
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi
"$work/host"
