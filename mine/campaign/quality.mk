# Keep model, cartridge and offline-player qualifications on the same build.
CAMPAIGN_JOBS ?= 4
BROWSER_PYTHON ?= python3
C_TEST_FLAGS := -std=c99 -Wall -Wextra -Werror -pedantic -O2 -DMINE_HOUSE -DMINE_CAMPAIGN -Isrc -Ihouse -Icampaign
$(COUT)/balance: campaign/balance_test.c campaign/lending_test.inc campaign/opening_test.inc $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/balance_test.c $(C_HOST) -o "$@"

# The cartridge layout packs pointers in the host-only case tables.
# Apple ld cannot encode these unaligned pointers as chained fixups.
ifeq ($(shell uname -s),Darwin)
JOURNAL_LDFLAGS := -Wl,-no_fixup_chains
endif
$(COUT)/journal-test: campaign/journal_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h campaign/album.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) -fpack-struct=1 campaign/journal_test.c $(filter-out campaign/journal.c,$(C_HOST)) $(JOURNAL_LDFLAGS) -o "$@"

$(COUT)/settlement-test: campaign/settlement_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/country.h campaign/album.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/settlement_test.c $(C_HOST) -o "$@"

$(COUT)/streets-test: campaign/streets_test.c campaign/blocks.c $(C_HOST) $(C_HEADERS) $(COUT)/face.h $(C_TRACK) campaign/quality.mk campaign/type.h
	$(HOST_CC) $(C_TEST_FLAGS) -I$(COUT) campaign/streets_test.c campaign/blocks.c $(C_HOST) -o "$@"

$(COUT)/rail-test: campaign/rail_test.c campaign/lines.c $(C_HOST) $(C_HEADERS) $(COUT)/face.h $(C_TRACK) campaign/quality.mk campaign/type.h
	$(HOST_CC) $(C_TEST_FLAGS) -I$(COUT) campaign/rail_test.c campaign/lines.c $(C_HOST) -o "$@"

ATLAS_TEST := ../acceptance/undertaking-reach/atlas/atlas_test.c
$(COUT)/atlas-test: $(ATLAS_TEST) campaign/atlas.c campaign/atlas_plates.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk $(COUT)/atlas_ink.inc campaign/atlas.h campaign/cityscape.h
	$(HOST_CC) $(C_TEST_FLAGS) -I$(COUT) $(ATLAS_TEST) campaign/atlas.c campaign/atlas_plates.c $(C_HOST) -o "$@"

$(COUT)/rail-routes-test: campaign/rail_routes_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/rail_routes_test.c $(C_HOST) -o "$@"

$(COUT)/approach-test: campaign/approach_test.c campaign/approach.c campaign/blocks.c $(C_HOST) $(C_HEADERS) $(COUT)/face.h $(C_TRACK) campaign/quality.mk campaign/type.h
	$(HOST_CC) $(C_TEST_FLAGS) -I$(COUT) campaign/approach_test.c campaign/approach.c campaign/blocks.c $(C_HOST) -o "$@"

$(COUT)/tenders-test: campaign/tenders_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/socket.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/tenders_test.c $(C_HOST) -o "$@"

$(COUT)/lots-test: campaign/lots_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/socket.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/lots_test.c $(C_HOST) -o "$@"

$(COUT)/privileges-test: campaign/privileges_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK) campaign/quality.mk campaign/type.h campaign/socket.h
	@mkdir -p $(@D)
	$(HOST_CC) $(C_TEST_FLAGS) campaign/privileges_test.c $(C_HOST) -o "$@"

$(COUT)/reach-test: campaign/reach_test.c campaign/range.c $(C_HOST) $(C_HEADERS) $(COUT)/face.h $(C_TRACK) campaign/quality.mk campaign/type.h
	$(HOST_CC) $(C_TEST_FLAGS) -I$(COUT) campaign/reach_test.c campaign/range.c $(C_HOST) -o "$@"

campaign-host: $(COUT)/rail-routes-test $(COUT)/approach-test $(COUT)/tenders-test $(COUT)/lots-test $(COUT)/atlas-test $(COUT)/privileges-test $(COUT)/rail-test $(COUT)/reach-test $(COUT)/streets-test $(COUT)/test $(COUT)/layout $(COUT)/journal-test $(COUT)/balance $(COUT)/settlement-test
	$(COUT)/test
	$(COUT)/layout
	$(COUT)/journal-test
	$(COUT)/streets-test
	$(COUT)/privileges-test
	$(COUT)/lots-test
	$(COUT)/rail-routes-test
	$(COUT)/approach-test
	$(COUT)/tenders-test
	$(COUT)/atlas-test
	$(COUT)/rail-test --all
	$(COUT)/reach-test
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
	GBDK_HOME="$(GBDK_HOME)" "$(REPLAY_PYTHON)" -B ../acceptance/undertaking-codex/qualify.py \
	  --node "$(NODE)" --browser-python "$(BROWSER_PYTHON)" --jobs $(CAMPAIGN_JOBS)
