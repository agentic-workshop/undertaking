#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/../../.." && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-balance.XXXXXXXX")
trap 'rm -rf "$work"' EXIT

cd "$root/mine"
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null
if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    BALANCE_HERE="$here" BALANCE_WORK="$work" balance-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
BALANCE_DISCARD := -Wl,-dead_strip
else
BALANCE_DISCARD := -Wl,--gc-sections
endif
BALANCE_FLAGS := $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections -Icampaign/hours -I"$(BALANCE_WORK)"
.PHONY: balance-host
balance-host: $(BALANCE_WORK)/shifts.o $(addprefix $(BALANCE_WORK)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(BALANCE_FLAGS) "$(BALANCE_HERE)/model.c" $(filter-out campaign/shifts.c,$(C_HOST)) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(BALANCE_DISCARD) -o "$(BALANCE_WORK)/model"
$(BALANCE_WORK)/shifts.o: campaign/shifts.c
	$(HOST_CC) $(BALANCE_FLAGS) -Dcampaign_next=observed_campaign_next -c $< -o $@
$(BALANCE_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* "$@"
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi
cd "$root"
"${PYTHON:-python3}" -B "$here/run.py" "$work/model" "$@"
