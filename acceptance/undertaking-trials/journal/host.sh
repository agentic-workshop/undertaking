#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixtures=${1:-}
if [ -n "$fixtures" ]; then
    fixtures=$(CDPATH= cd -- "$fixtures" && pwd)
fi
cd "$here/../../../mine"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

make -s -f Makefile -f campaign/campaign.mk -f - COUT="$work" TRIAL_JOURNAL_TEST="$here/host.c" \
    FIXTURES="${fixtures:-$work}" trial-journal-check <<'MAKE'
.PHONY: trial-journal-check
trial-journal-check: $(COUT)/journal-test
	$(HOST_CC) $(C_TEST_FLAGS) -fpack-struct=1 -DMINE_TRIAL "$(TRIAL_JOURNAL_TEST)" $(filter-out campaign/journal.c,$(C_HOST)) $(JOURNAL_LDFLAGS) -o $(COUT)/trial
	$(HOST_CC) $(C_TEST_FLAGS) -fpack-struct=1 "$(TRIAL_JOURNAL_TEST)" $(filter-out campaign/journal.c,$(C_HOST)) $(JOURNAL_LDFLAGS) -o $(COUT)/classic
	$(COUT)/trial "$(FIXTURES)/trial-pair.sav" "$(FIXTURES)/three-pit.sav" "$(FIXTURES)/checkpoint.bin"
	$(COUT)/classic "$(FIXTURES)/trial-pair.sav"
	$(COUT)/journal-test
MAKE
