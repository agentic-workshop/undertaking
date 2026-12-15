#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixtures=
if [ "$#" -gt 0 ]; then
    fixtures=$(CDPATH= cd -- "$1" && pwd)
fi
cd "$here/../../../mine"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null

if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    JOURNAL_TEST="$here/host.c" JOURNAL_WORK="$work" \
    hours-journal-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
DISCARD_UNUSED := -Wl,-dead_strip
else
DISCARD_UNUSED := -Wl,--gc-sections
endif
JOURNAL_STORIES := $(addprefix $(JOURNAL_WORK)/,$(notdir $(C_HOURS_GENERATED_SOURCES)))
$(JOURNAL_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* "$@"

.PHONY: hours-journal-host
hours-journal-host: $(JOURNAL_STORIES)
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(or $(JOURNAL_BUILD_DIR),$(JOURNAL_WORK))" -I"$(JOURNAL_WORK)" \
	  "$(JOURNAL_TEST)" $(filter-out campaign/journal.c,$(C_HOST)) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $(JOURNAL_STORIES) \
	  $(JOURNAL_LDFLAGS) $(DISCARD_UNUSED) -o "$(JOURNAL_WORK)/host"
MAKE
then
    tail -80 "$work/build.log" >&2
    exit 1
fi

if [ -n "$fixtures" ]; then
    "$work/host" "$fixtures"
else
    "$work/host"
fi
