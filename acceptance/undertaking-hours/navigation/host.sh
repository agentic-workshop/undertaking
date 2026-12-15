#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../mine"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
node house/art/export.mjs "$work" >/dev/null

if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    NAV_TEST="$here/navigation_test.c" NAV_WORK="$work" \
    hours-navigation-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
NAV_LDFLAGS := -Wl,-dead_strip $(JOURNAL_LDFLAGS)
else
NAV_LDFLAGS := -Wl,--gc-sections
endif
NAV_STORIES := $(addprefix $(NAV_WORK)/,$(notdir $(C_HOURS_GENERATED_SOURCES)))
# The fixture supplies page dispatch and LCD calls. Native renderers need ROM art.
NAV_OMIT := $(addprefix campaign/hours/,hours_pages.c signing.c giants.c machinery.c portraits.c portraits_reach.c stone.c)
$(NAV_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* "$@"

.PHONY: hours-navigation-host
hours-navigation-host: $(NAV_STORIES)
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(NAV_WORK)" \
	  "$(NAV_TEST)" $(C_HOST) $(C_PAGES) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES) $(NAV_OMIT),$(C_HOURS_SOURCES)) $(NAV_STORIES) \
	  $(NAV_LDFLAGS) -o "$(NAV_WORK)/host"
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi

"$work/host"
