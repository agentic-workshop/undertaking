#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/../../.." && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-professions.XXXXXXXX")
trap 'rm -rf "$work"' EXIT

cd "$root/mine"
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null
if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    PROFESSION_HERE="$here" PROFESSION_WORK="$work" profession-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
PROFESSION_DISCARD := -Wl,-dead_strip
else
PROFESSION_DISCARD := -Wl,--gc-sections
endif
PROFESSION_FLAGS := $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections -Icampaign/hours -I"$(PROFESSION_WORK)"
.PHONY: profession-host
profession-host: $(PROFESSION_WORK)/shifts.o $(addprefix $(PROFESSION_WORK)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(PROFESSION_FLAGS) "$(PROFESSION_HERE)/model.c" $(filter-out campaign/shifts.c,$(C_HOST)) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(PROFESSION_DISCARD) -o "$(PROFESSION_WORK)/model"
$(PROFESSION_WORK)/shifts.o: campaign/shifts.c
	$(HOST_CC) $(PROFESSION_FLAGS) -Dcampaign_next=observed_campaign_next -c $< -o $@
$(PROFESSION_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* "$@"
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi
cd "$root"
"${PYTHON:-python3}" -B "$here/run.py" "$work/model" "$@"
