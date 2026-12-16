# MBC5 campaign. Each edition keeps its link, objects and generated data together.
NODE ?= node
CART_BANKS := 64
CART_TITLE := UNDERTAKING
ifeq ($(HOURS),1)
ifeq ($(TRIAL),1)
$(error Select HOURS=1 or TRIAL=1)
endif
COUT := build/campaign-hours
ifneq ($(abspath $(COUT)),$(abspath build/campaign-hours))
$(error HOURS=1 uses build/campaign-hours to keep the editions separate)
endif
override COUT := build/campaign-hours
ifneq ($(filter campaign-host campaign-qualify codex-host codex-qualify,$(MAKECMDGOALS)),)
$(error Run campaign-hours-check for the Hours cartridge)
endif
CART_BANKS := 128
CART_TITLE := UNDERTAKINGHRS
C_TRIAL_FLAGS := -DMINE_TRIAL -DMINE_HOURS
C_CODEX_FLAGS := --hours
C_PLAYER_FLAGS := --hours --input $(COUT)/undertaking.gbc --output $(COUT)/Undertaking.html
else
ifeq ($(abspath $(COUT)),$(abspath build/campaign-hours))
$(error Set HOURS=1 to build the Hours cartridge)
endif
ifeq ($(TRIAL),1)
COUT := build/campaign-trial
ifneq ($(abspath $(COUT)),$(abspath build/campaign-trial))
$(error TRIAL=1 uses build/campaign-trial to keep the normal cartridge and its objects separate)
endif
ifneq ($(filter campaign-host campaign-qualify codex-host codex-qualify,$(MAKECMDGOALS)),)
$(error These checks use v5 fixtures. Run campaign-trial-check for the v6 cartridge)
endif
C_TRIAL_FLAGS := -DMINE_TRIAL
C_CODEX_FLAGS := --trial
C_PLAYER_FLAGS := --trial --input $(COUT)/undertaking.gbc --output $(COUT)/Undertaking.html
else
COUT := build/campaign
ifeq ($(abspath $(COUT)),$(abspath build/campaign-trial))
$(error Set TRIAL=1 to build the trial cartridge)
endif
endif
endif
CROM := $(COUT)/undertaking.gbc
CART_LINK_FLAGS := -Wl-m -Wl-j -Wm-yC -Wm-yn$(CART_TITLE) -Wm-yt0x1B -Wm-yo$(CART_BANKS) -Wm-ya1
CFLAGS_GAME := -DMINE_BANKED_ROM -DMINE_HOUSE -DMINE_CAMPAIGN -Isrc -Ihouse -Icampaign -I$(COUT)
C_CORE := $(addprefix src/,fsm.c world.c world_ore.c world_sites.c placement.c sim.c sim_freight.c sim_combat.c sim_research.c)
C_MODEL := vault journal survey letters shifts estates trade council sleeper country socket reach frontier streets rail tenders
C_FOLIOS := illustrations folio8 folio9 folio10 folio11 folio12 folio13 folio14 folio15 folio16 folio17
C_BOOK_BANKS := 5 9 12 13 14 17
ifeq ($(HOURS),1)
C_BOOK_BANKS += 124
endif
C_BOOK := reader trail codex_pages specimens engraving $(addprefix codex_bank,$(C_BOOK_BANKS))
C_REACH_PAGES := blocks lines range tutorial tutor_pages exchange waybill itinerary approach
C_APP := $(C_REACH_PAGES) atlas atlas_plates cityscape cityplates $(C_BOOK) $(C_MODEL) cover score actors transfer display navigation desk land borough finance conclusion directory primer works
C_FIRST := orra foundry rider master veil director broker
C_HEADERS := $(HEADERS) house/house.h house/letterpress.h campaign/campaign.h campaign/reach.h campaign/streets.h campaign/rail.h campaign/tenders.h campaign/tutorial.h campaign/album.h
ifneq ($(filter 1,$(TRIAL) $(HOURS)),)
CFLAGS_GAME += $(C_TRIAL_FLAGS)
C_HEADERS += campaign/trial.h
$(COUT)/trade.o: campaign/trial/market.inc
$(COUT)/vault.o: campaign/trial/seams.inc
$(COUT)/estates.o: campaign/trial/steward.inc
$(COUT)/journal.o: campaign/trial/journal.inc
$(COUT)/desk.o: campaign/trial/terms.inc
endif
C_BASE := $(patsubst build/obj/%,$(COUT)/obj/%,$(OBJECTS))
C_OBJECTS := $(filter-out $(COUT)/obj/title.o $(COUT)/obj/title_art.o $(COUT)/obj/book.o,$(C_BASE)) $(COUT)/obj/elevation.o $(COUT)/obj/weather.o $(addprefix $(COUT)/,$(addsuffix .o,story screen $(C_FIRST) $(C_APP) $(C_FOLIOS)))
C_TRACK := Makefile campaign/campaign.mk

.PHONY: campaign campaign-host campaign-qualify campaign-player campaign-trial campaign-trial-check
campaign-trial:
	$(MAKE) TRIAL=1 campaign-player

campaign-trial-check: campaign-trial
	$(MAKE) TRIAL=1 build/campaign-trial/layout
	build/campaign-trial/layout
	$(NODE) campaign/codex/compiler/verify.mjs build/campaign-trial build/campaign-trial/undertaking.gbc --trial > build/campaign-trial/compiler.json
	UNDERTAKING_TRIAL=1 "$(REPLAY_PYTHON)" -B campaign/qualify.py --jobs $(CAMPAIGN_JOBS) \
		campaign chord sprites camera weather industrial portraits score \
		deep passages tutorial mishap opening playback
	UNDERTAKING_TRIAL=1 "$(REPLAY_PYTHON)" -B campaign/sprite_test.py build/campaign-trial/control-sprites --rules 0

campaign: model-check $(CROM) $(COUT)/undertaking-volatile.gbc

$(COUT)/undertaking-volatile.gbc: $(CROM) campaign/cartridge.mjs
	$(NODE) campaign/cartridge.mjs $< $@ $(C_HOURS_CART_FLAGS)

$(foreach n,1 2 3 4 5 6 7,$(eval $(patsubst build/obj/%,$(COUT)/obj/%,$(BANK$(n)_OBJECTS)): BANK_FLAGS := -Wf-bo$(n)))

C_PIT := art_assets settlement_art zoom_patterns_a zoom_patterns_b zoom_patterns_c zoom_assets elevation weather
C_INK := $(addprefix $(COUT)/obj/,$(addsuffix .c,$(C_PIT)))
ifneq ($(words $(wildcard $(C_INK) $(COUT)/actors.h)),$(words $(C_INK) $(COUT)/actors.h))
.PHONY: $(COUT)/pit.stamp
endif
$(COUT)/pit.stamp: $(wildcard campaign/mine/*.mjs campaign/mine/*.inc) $(wildcard src/zoom_patterns_*.c) src/zoom_assets.c src/art_assets.c src/settlement_art.c src/zoom_assets.h
	$(NODE) campaign/mine/export.mjs $(COUT)
	@touch $@
$(COUT)/actors.o: $(COUT)/actors.h
$(COUT)/transfer.o: campaign/crossing.inc campaign/spindle.inc
$(COUT)/transfer.o $(COUT)/navigation.o $(COUT)/display.o $(COUT)/layout $(COUT)/obj/hal.o: campaign/transfer.h
$(COUT)/screen.o $(COUT)/obj/game.o $(COUT)/obj/ui.o $(COUT)/obj/zoom_controls.o: campaign/controls.h
$(C_INK) $(COUT)/actors.h: $(COUT)/pit.stamp
	@test -f "$@"
$(COUT)/obj/zoom_patterns_a.o: BANK_FLAGS := -Wf-bo39
$(COUT)/obj/zoom_patterns_b.o: BANK_FLAGS := -Wf-bo40
$(COUT)/obj/zoom_patterns_c.o: BANK_FLAGS := -Wf-bo41
$(COUT)/obj/elevation.o: BANK_FLAGS := -Wf-bo42
$(COUT)/obj/weather.o: BANK_FLAGS := -Wf-bo58
C_BANK_4 := cover score
C_BANK_8 := screen
C_BANK_9 := story
C_BANK_10 := orra foundry
C_BANK_11 := rider master
C_BANK_12 := director
C_BANK_13 := broker
C_BANK_14 := veil
C_BANK_15 := vault journal survey
C_BANK_16 := letters shifts
C_BANK_17 := estates
C_BANK_18 := trade council
C_BANK_19 := sleeper illustrations reader codex_pages
C_BANK_20 := display
C_BANK_21 := navigation trail
C_BANK_22 := desk
C_BANK_23 := land
C_BANK_24 := borough exchange
C_BANK_25 := finance
C_BANK_26 := conclusion
C_BANK_27 := directory
C_BANK_36 := folio8
C_BANK_37 := folio9
C_BANK_38 := folio10
C_BANK_43 := folio11
C_BANK_44 := folio12
C_BANK_45 := folio13
C_BANK_55 := folio14
C_BANK_56 := folio15
C_BANK_57 := folio16
C_BANK_59 := transfer primer
C_BANK_61 := works
C_BANK_62 := socket
C_BANK_60 := actors specimens
C_BANK_63 := country
C_BANK_28 := streets
C_BANK_29 := blocks
C_BANK_30 := cityscape
C_BANK_31 := cityplates
C_BANK_32 := rail
C_BANK_33 := lines
C_BANK_34 := atlas
C_BANK_35 := atlas_plates
C_BANK_46 := tutorial
C_BANK_47 := tutor_pages
C_BANK_48 := reach frontier
C_BANK_49 := range
C_BANK_50 := tenders
C_BANK_51 := waybill
C_BANK_52 := folio17
C_BANK_53 := itinerary
C_BANK_54 := approach
C_NUMBERS := 53 54 50 51 52 28 29 30 31 32 33 34 35 46 47 48 49 59 60 61 62 55 56 57 63 4 43 44 45 36 37 38  8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27
$(foreach n,$(C_NUMBERS),$(eval $(addprefix $(COUT)/,$(addsuffix .o,$(C_BANK_$(n)))): BANK_FLAGS := -Wf-bo$(n)))
# The reader materialises only the selected page in the existing Album.
# Its six text banks fit in the gaps next to the campaign illustrations.
$(foreach n,$(C_BOOK_BANKS),$(eval $(COUT)/codex_bank$(n).o: BANK_FLAGS := -Wf-bo$(n)))
$(COUT)/engraving.o: BANK_FLAGS := -Wf-bo41

include campaign/hours/build.mk

$(COUT)/obj/%.o: src/%.c $(C_HEADERS) $(C_TRACK)
	@mkdir -p $(@D)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"

$(C_INK:.c=.o): $(COUT)/obj/%.o: $(COUT)/obj/%.c $(C_HEADERS) $(C_TRACK)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"

ifneq ($(HOURS),1)
$(CROM): $(C_OBJECTS)
	"$(LCC)" $(CART_LINK_FLAGS) -o "$@" $^
endif

CB := campaign/codex
CB_HEADERS := $(wildcard $(CB)/*/*.h)
CB_SOURCES := $(wildcard $(CB)/entries/*/*.mjs $(CB)/catalogue/*.mjs $(CB)/compiler/*.mjs $(CB)/pages/*.mjs)
ifneq ($(filter 1,$(TRIAL) $(HOURS)),)
CB_SOURCES += campaign/trial/codex.mjs $(filter-out %_test.inc,$(wildcard campaign/trial/*.inc))
endif
ifeq ($(HOURS),1)
CB_SOURCES += campaign/hours/codex.mjs
endif
CB_GENERATED := $(addprefix $(COUT)/,codex.json codex_audit.h codex_pages.h codex_pages.c $(addsuffix .c,$(addprefix codex_bank,$(C_BOOK_BANKS))))
ifneq ($(words $(wildcard $(CB_GENERATED))),$(words $(CB_GENERATED)))
.PHONY: $(COUT)/codex.stamp
endif
$(COUT)/codex.stamp: $(CB_SOURCES) $(CB_HEADERS) $(wildcard $(CB)/specimens/*.mjs $(CB)/engraving/*.mjs) $(wildcard house/art/*.mjs campaign/art/*.mjs campaign/mine/*.mjs) \
    src/art_assets.c src/zoom_assets.h campaign/crossing.inc assets/glyphs.txt $(C_CORE) $(C_HEADERS) $(wildcard campaign/*.c) campaign/album.h house/screen.c house/story.c src/ui.c src/hud.c
	@mkdir -p $(@D)
	$(NODE) $(CB)/compiler/pack.mjs $(COUT) $(C_CODEX_FLAGS)
	@touch $@
$(CB_GENERATED): $(COUT)/codex.stamp
	@test -f "$@"
$(COUT)/specimens.c: campaign/art/works.mjs $(wildcard $(CB)/specimens/* $(CB)/pages/*.mjs campaign/mine/*.mjs house/art/*.mjs) src/art_assets.c src/zoom_assets.h campaign/crossing.inc assets/glyphs.txt $(COUT)/face.h
	$(NODE) $(CB)/specimens/export.mjs $(COUT)
$(COUT)/engraving.c: $(wildcard $(CB)/engraving/*) campaign/art/city.mjs campaign/art/region.mjs campaign/art/pens.mjs campaign/album.h campaign/survey.c house/art/ink.mjs
	@mkdir -p $(@D)
	$(NODE) $(CB)/engraving/export.mjs $(COUT)
$(COUT)/trail.o: $(CB)/navigation/trail.c $(CB_HEADERS) $(C_HEADERS) $(C_TRACK)
	@mkdir -p $(@D)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(COUT)/reader.o: $(CB)/reader/reader.c $(COUT)/codex_pages.h $(CB_HEADERS) $(C_HEADERS) $(C_TRACK)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(addprefix $(COUT)/,$(addsuffix .o,$(C_BOOK))) $(COUT)/obj/render.o $(COUT)/display.o $(COUT)/navigation.o: $(CB_HEADERS) campaign/album.h
$(COUT)/codex_pages.o: $(COUT)/codex_pages.h
$(COUT)/%.o: house/%.c $(C_HEADERS) $(C_TRACK) $(COUT)/face.h
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(COUT)/%.o: $(COUT)/%.c $(C_HEADERS) $(C_TRACK)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(COUT)/%.o: campaign/%.c $(C_HEADERS) $(C_TRACK)
	@mkdir -p $(@D)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(addprefix $(COUT)/,$(addsuffix .o,display navigation desk land borough finance conclusion directory $(C_FOLIOS))): campaign/album.h
$(addprefix $(COUT)/,$(addsuffix .o,desk land borough finance conclusion directory)): campaign/type.h
$(COUT)/desk.o $(COUT)/land.o $(COUT)/layout: campaign/pit_stock.h
$(COUT)/display.o $(COUT)/screen.o: house/letterpress.h
$(COUT)/screen.o: house/station_street.h house/dialogue.inc
$(COUT)/works.c: campaign/art/works.mjs house/art/ink.mjs campaign/mine/press.mjs
	@mkdir -p $(@D)
	$(NODE) $< $(COUT) $(C_HOURS_CART_FLAGS)
$(COUT)/works.o: campaign/album.h
$(COUT)/primer.o $(COUT)/socket.o: campaign/album.h campaign/type.h
$(COUT)/primer.o $(COUT)/desk.o $(COUT)/directory.o $(COUT)/finance.o $(COUT)/borough.o $(COUT)/navigation.o $(COUT)/land.o $(COUT)/layout: campaign/primer.h
$(COUT)/socket.o $(COUT)/trade.o $(COUT)/borough.o $(COUT)/navigation.o: campaign/socket.h
$(COUT)/test $(COUT)/journal-test $(COUT)/layout $(COUT)/settlement-test $(COUT)/balance: campaign/socket.h campaign/type.h campaign/album.h
$(COUT)/display.o: $(COUT)/face.h campaign/atlas.h campaign/cityscape.h
$(COUT)/exchange.o: campaign/type.h campaign/primer.h
$(COUT)/navigation.o: campaign/controls.h
$(COUT)/tutorial.o $(COUT)/tutor_pages.o: $(COUT)/face.h
$(addprefix $(COUT)/,$(addsuffix .o,blocks lines range reach frontier waybill itinerary approach tutorial tutor_pages)): campaign/type.h
$(COUT)/tutorial.o: campaign/tutor_ink.h
ifneq ($(words $(wildcard $(COUT)/cityplates.c $(COUT)/cityplates.h)),2)
.PHONY: $(COUT)/cityplates.stamp
endif
$(COUT)/cityplates.stamp: campaign/scenery/city.mjs campaign/crossing.inc house/art/ink.mjs campaign/mine/press.mjs
	@mkdir -p $(@D)
	$(NODE) $< $(COUT) $(C_HOURS_CART_FLAGS)
	@touch $@
$(COUT)/cityplates.c $(COUT)/cityplates.h: $(COUT)/cityplates.stamp
	@test -f "$@"
$(COUT)/cityscape.o $(COUT)/cityplates.o: $(COUT)/cityplates.h campaign/cityscape.h
$(COUT)/atlas_ink.inc: campaign/scenery/atlas.mjs house/art/ink.mjs
	@mkdir -p $(@D)
	$(NODE) $< $@
$(COUT)/atlas.o: campaign/cityscape.h
$(COUT)/atlas.o $(COUT)/atlas_plates.o: campaign/atlas.h $(COUT)/atlas_ink.inc
$(COUT)/country.o $(COUT)/estates.o $(COUT)/directory.o $(COUT)/land.o: campaign/country.h
$(COUT)/country.o $(COUT)/test: campaign/album.h campaign/type.h
$(COUT)/test $(COUT)/layout: campaign/country.h

$(COUT)/cover.o $(COUT)/screen.o $(COUT)/score.o $(COUT)/obj/game.o: campaign/score.h
$(COUT)/score.o: campaign/album.h
$(COUT)/cover.o: $(COUT)/cover.h
C_DRAWN := $(COUT)/cover.h $(addprefix $(COUT)/,$(addsuffix .c,$(C_FOLIOS)))
ifneq ($(words $(wildcard $(C_DRAWN))),$(words $(C_DRAWN)))
.PHONY: $(COUT)/atlas.stamp
endif
C_RESTORED := $(if $(filter 1,$(HOURS)),$(wildcard campaign/art/restored/*.mjs))
C_TITLE_INPUTS := $(if $(filter 1,$(HOURS)),campaign/hours/build-number.mjs)
$(COUT)/atlas.stamp: $(filter-out campaign/art/works.mjs,$(wildcard campaign/art/*.mjs)) campaign/album.h campaign/survey.c campaign/navigation.c house/art/ink.mjs assets/glyphs.txt $(C_RESTORED) $(C_TITLE_INPUTS)
	$(NODE) campaign/art/export.mjs $(COUT) $(C_HOURS_CART_FLAGS)
	@touch $@
$(C_DRAWN): $(COUT)/atlas.stamp
	@test -f "$@"

C_GENERATED := $(COUT)/face.h $(addprefix $(COUT)/,$(addsuffix .c,$(C_FIRST)))
ifneq ($(words $(wildcard $(C_GENERATED))),$(words $(C_GENERATED)))
.PHONY: $(COUT)/first.stamp
endif
$(COUT)/first.stamp: $(wildcard house/art/*.mjs) assets/glyphs.txt $(C_RESTORED)
	$(NODE) house/art/export.mjs $(COUT) $(C_HOURS_CART_FLAGS)
	@touch $@
$(C_GENERATED): $(COUT)/first.stamp
	@test -f "$@"

C_HOST := $(addprefix campaign/,$(addsuffix .c,$(C_MODEL))) house/story.c $(C_CORE)
$(COUT)/test: campaign/campaign_test.c campaign/country_test.c campaign/socket_test.c $(C_HOST) $(C_HEADERS) $(C_TRACK)
	@mkdir -p $(@D)
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -pedantic -O2 -DMINE_HOUSE -DMINE_CAMPAIGN -Isrc -Ihouse -Icampaign \
		campaign/campaign_test.c campaign/country_test.c campaign/socket_test.c $(C_HOST) -o "$@"
C_PAGES := $(addprefix campaign/,$(addsuffix .c,navigation desk land borough finance conclusion directory primer $(C_REACH_PAGES)))
$(COUT)/layout: campaign/layout_test.c campaign/conclusion_test.inc campaign/primer_test.inc $(C_HOST) $(C_PAGES) $(C_HEADERS) $(C_TRACK) campaign/album.h campaign/type.h $(COUT)/face.h
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -pedantic -O2 -DMINE_HOUSE -DMINE_CAMPAIGN -Isrc -Ihouse -Icampaign -I$(COUT) $(C_LAYOUT_FLAGS) \
		campaign/layout_test.c $(C_HOST) $(C_PAGES) $(C_LAYOUT_LIBS) -o "$@"
include campaign/quality.mk
ifeq ($(TRIAL),1)
$(COUT)/layout: $(wildcard campaign/trial/*.inc)
C_LAYOUT_FLAGS := $(C_TRIAL_FLAGS) -fpack-struct=1
C_LAYOUT_LIBS := $(JOURNAL_LDFLAGS)
endif

campaign-player: campaign
	$(NODE) house/pack.mjs --campaign $(C_PLAYER_FLAGS)
