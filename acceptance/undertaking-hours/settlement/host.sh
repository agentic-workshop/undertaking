#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../mine"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
node house/art/export.mjs "$scratch" >/dev/null
node campaign/mine/export.mjs "$scratch" --hours >/dev/null
node campaign/hours/portraits.mjs "$scratch" >/dev/null

# Reuse the cartridge's model list. Only scratch output is generated.
if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1 \
    SETTLEMENT_TEST="$here/host.c" SETTLEMENT_OUT="$scratch" settlement-model >"$scratch/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
DISCARD_UNUSED := -Wl,-dead_strip
else
DISCARD_UNUSED := -Wl,--gc-sections
endif
.PHONY: settlement-model
settlement-model: $(addprefix $(SETTLEMENT_OUT)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(SETTLEMENT_OUT)" "$(SETTLEMENT_TEST)" $(C_HOST) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(DISCARD_UNUSED) -o "$(SETTLEMENT_OUT)/host"
$(SETTLEMENT_OUT)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* $@
MAKE
then
    tail -60 "$scratch/build.log" >&2
    exit 1
fi
"$scratch/host"
