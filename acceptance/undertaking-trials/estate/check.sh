#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/../../.." && pwd)
scratch=$(mktemp -d "${TMPDIR:-/tmp}/ono-estate.XXXXXX")
trap 'rm -rf "$scratch"' EXIT

make -C "$root/mine" -f Makefile -f - campaign-estate-probe ESTATE_TMP="$scratch" <<'MAKE'
ESTATE_SOURCES := ../acceptance/undertaking-trials/estate/estate_test.c campaign/blocks.c campaign/approach.c $(C_HOST)
define estate_probe
	$(HOST_CC) $(C_TEST_FLAGS) -DMINE_TRIAL -fpack-struct=1 $(1) -I"$(ESTATE_TMP)" $(ESTATE_SOURCES) $(JOURNAL_LDFLAGS) -o "$(ESTATE_TMP)/estate-test" 2>"$(ESTATE_TMP)/build.log" || { cat "$(ESTATE_TMP)/build.log"; exit 1; }
	"$(ESTATE_TMP)/estate-test"
endef
.PHONY: campaign-estate-probe
campaign-estate-probe:
	$(NODE) house/art/export.mjs "$(ESTATE_TMP)"
	$(call estate_probe)
	$(call estate_probe,-DTRIAL_UPKEEP_CAP=1)
	$(call estate_probe,-DTRIAL_UPKEEP_CAP=3)
MAKE
