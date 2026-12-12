# Keep model, cartridge and offline-player qualifications on the same build.
CAMPAIGN_JOBS ?= 4
BROWSER_PYTHON ?= python3
C_TEST_FLAGS := -std=c99 -Wall -Wextra -Werror -pedantic -O2 -DMINE_HOUSE -DMINE_CAMPAIGN -Isrc -Ihouse -Icampaign
$(COUT)/balance: campaign/balance_test.c campaign/lending_test.inc campaign/opening_test.inc $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/balance_test.c $(C_HOST) -o "$@"

$(COUT)/journal-test: campaign/journal_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h campaign/album.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) -fpack-struct=1 campaign/journal_test.c $(filter-out campaign/journal.c,$(C_HOST)) -o "$@"

$(COUT)/settlement-test: campaign/settlement_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h campaign/album.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/settlement_test.c $(C_HOST) -o "$@"

campaign-host: $(COUT)/test $(COUT)/layout $(COUT)/journal-test $(COUT)/balance $(COUT)/settlement-test
	$(COUT)/test
	$(COUT)/layout
	$(COUT)/journal-test
	$(COUT)/settlement-test
	$(COUT)/balance > $(COUT)/balance.json
	$(COUT)/balance --opening > $(COUT)/opening.json
	$(COUT)/balance --lending > $(COUT)/lending.json

campaign-qualify: campaign-host campaign-player
	"$(REPLAY_PYTHON)" -B campaign/qualify.py --jobs $(CAMPAIGN_JOBS)
	"$(BROWSER_PYTHON)" -B campaign/player_test.py --all-endings
	$(NODE) campaign/player/album.mjs
	"$(BROWSER_PYTHON)" -B campaign/player/album_test.py

$(COUT)/trail-test: $(CB)/navigation/trail.c $(CB)/navigation/trail_test.c $(CB_HEADERS) $(COUT)/codex_audit.h campaign/quality.mk
	$(HOST_CC) $(C_TEST_FLAGS) -DCODEX_AUDIT -I$(COUT) $(filter %.c,$^) -o "$@"

.PHONY: codex-host
codex-host: $(COUT)/trail-test $(CB_GENERATED)
	$(COUT)/trail-test > $(COUT)/trail.json
	$(NODE) $(CB)/compiler/verify.mjs $(COUT) > $(COUT)/compiler.json
campaign-host: codex-host

.PHONY: codex-qualify
codex-qualify: campaign-qualify
	"$(REPLAY_PYTHON)" -B ../acceptance/undertaking-codex/qualify.py \
	  --node "$(NODE)" --browser-python "$(BROWSER_PYTHON)" --jobs $(CAMPAIGN_JOBS)
