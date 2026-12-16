#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../../mine"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null

if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    DECISION_TEST="$here/${1:-check.c}" DECISION_WORK="$work" decisions-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
DISCARD_UNUSED := -Wl,-dead_strip
else
DISCARD_UNUSED := -Wl,--gc-sections
endif
.PHONY: decisions-host
decisions-host: $(addprefix $(DECISION_WORK)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(DECISION_WORK)" "$(DECISION_TEST)" $(C_HOST) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(DISCARD_UNUSED) -o "$(DECISION_WORK)/host"
$(DECISION_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* $@
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi
"$work/host"
