# Menu modules share spare space in existing MBC5 banks. Each compiled
# text region is independent and never shares a pointer across banks.
MENU_OUT := $(COUT)/menu
MENU_SRC := campaign/menu
MENU_HEADERS := $(wildcard $(MENU_SRC)/*.h)
C_TRACK += $(MENU_SRC)/build.mk
CFLAGS_GAME += -I$(MENU_OUT)
# Keep bank 95 for the plan and receipt screens. Region 11 shares 101
# with the small relic ledger, leaving room for all of its linked terms.
MENU_LINK_BANKS := 71 73 75 76 78 83 84 85 89 90 92 101 102 103 105 108 110 112 113 114 115 116
MENU_LINK_NUMS := $(shell $(PYTHON) -c 'print(*range($(words $(MENU_LINK_BANKS))))')
MENU_LINK_SOURCES := $(addprefix $(MENU_OUT)/link_,$(addsuffix .c,$(MENU_LINK_NUMS)))
MENU_LINK_OUTPUTS := $(MENU_LINK_SOURCES) $(addprefix $(MENU_OUT)/,reader.json book.inc labels.inc aliases.inc advances.inc)
MENU_PLATES := $(addprefix $(MENU_OUT)/banners_,0.inc 1.inc 2.inc)
MENU_MODULES := $(notdir $(basename $(wildcard $(MENU_SRC)/*.c)))
# Every page builds its own copy of the Album row helpers. Include the
# chapter modules as well as the older campaign pages on an incremental edit.
$(C_HOURS_OBJECTS) $(COUT)/trade.o: campaign/type.h
MENU_OBJECTS := $(addprefix $(MENU_OUT)/,$(addsuffix .o,$(MENU_MODULES))) $(MENU_LINK_SOURCES:.c=.o)
C_OBJECTS += $(MENU_OBJECTS)

$(MENU_OUT)/places.o: BANK_FLAGS := -Wf-bo113
$(MENU_OUT)/panel.o: BANK_FLAGS := -Wf-bo119
$(MENU_OUT)/overture.o: BANK_FLAGS := -Wf-bo122
$(MENU_OUT)/arrival.o: BANK_FLAGS := -Wf-bo121
$(MENU_OUT)/landmarks.o: BANK_FLAGS := -Wf-bo115
$(MENU_OUT)/station.o: BANK_FLAGS := -Wf-bo116
$(MENU_OUT)/prologue.o: BANK_FLAGS := -Wf-bo117
$(MENU_OUT)/paper.o: BANK_FLAGS := -Wf-bo59
$(MENU_OUT)/input.o: BANK_FLAGS := -Wf-bo48
$(MENU_OUT)/warning.o: BANK_FLAGS := -Wf-bo119
$(MENU_OUT)/speech.o: BANK_FLAGS := -Wf-bo81
$(MENU_OUT)/voices.o: BANK_FLAGS := -Wf-bo79
$(MENU_OUT)/paint.o: BANK_FLAGS := -Wf-bo50
$(MENU_OUT)/frame.o: BANK_FLAGS := -Wf-bo52
$(MENU_OUT)/orders.o: BANK_FLAGS := -Wf-bo53
$(MENU_OUT)/words.o: BANK_FLAGS := -Wf-bo54
$(MENU_OUT)/trail.o: BANK_FLAGS := -Wf-bo59
$(MENU_OUT)/keywords.o: BANK_FLAGS := -Wf-bo62
$(MENU_OUT)/tabs.o: BANK_FLAGS := -Wf-bo19
$(MENU_OUT)/settings.o: BANK_FLAGS := -Wf-bo27
$(MENU_OUT)/banner0.o: BANK_FLAGS := -Wf-bo30
$(MENU_OUT)/banner1.o: BANK_FLAGS := -Wf-bo32
$(MENU_OUT)/banner2.o: BANK_FLAGS := -Wf-bo33
define MENU_ASSIGN_REGION
$(MENU_OUT)/link_$(1).o: BANK_FLAGS := -Wf-bo$(firstword $(MENU_LINK_BANKS))
MENU_LINK_BANKS := $(wordlist 2,$(words $(MENU_LINK_BANKS)),$(MENU_LINK_BANKS))
endef
$(foreach n,$(MENU_LINK_NUMS),$(eval $(call MENU_ASSIGN_REGION,$(n))))

ifneq ($(words $(wildcard $(MENU_LINK_OUTPUTS))),$(words $(MENU_LINK_OUTPUTS)))
.PHONY: $(MENU_OUT)/text.stamp
endif
$(MENU_OUT)/text.stamp: $(MENU_SRC)/book.py $(MENU_SRC)/lessons.json campaign/tutorial.h $(wildcard $(MENU_SRC)/entries/*.json) campaign/hours/glossary.h $(COUT)/face.h $(COUT)/codex.json $(COUT)/codex.stamp
	@mkdir -p $(@D)
	$(PYTHON) $< $(COUT)
	@touch $@
$(MENU_LINK_OUTPUTS): $(MENU_OUT)/text.stamp
	@test -f "$@"
ifneq ($(words $(wildcard $(MENU_PLATES))),3)
.PHONY: $(MENU_OUT)/art.stamp
endif
$(MENU_OUT)/art.stamp: $(MENU_SRC)/banners.mjs $(wildcard $(MENU_SRC)/banners/*.mjs) campaign/mine/press.mjs
	@mkdir -p $(@D)
	$(NODE) $< $(MENU_OUT)
	@touch $@
$(MENU_PLATES): $(MENU_OUT)/art.stamp
	@test -f "$@"
$(MENU_OUT)/voices.o: $(MENU_OUT)/voices_gen.h
$(MENU_OUT)/voices_gen.h: $(MENU_SRC)/voices-index.mjs $(MENU_SRC)/voices-lines.mjs
	@mkdir -p $(@D)
	$(NODE) $< $@
$(MENU_OUT)/speech.o: $(MENU_OUT)/speech.inc
$(MENU_OUT)/speech.inc: $(MENU_SRC)/speech.mjs $(MENU_SRC)/voices-lines.mjs
	@mkdir -p $(@D)
	$(NODE) $< $@
$(MENU_OUT)/bestiary.inc: $(MENU_SRC)/bestiary.mjs $(wildcard $(MENU_SRC)/bestiary/*.json)
	@mkdir -p $(@D)
	$(NODE) $< $@
$(MENU_LINK_SOURCES:.c=.o): $(MENU_OUT)/%.o: $(MENU_OUT)/%.c $(MENU_OUT)/text.stamp $(C_HEADERS) $(MENU_HEADERS) $(C_TRACK)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(MENU_OUT)/%.o: $(MENU_SRC)/%.c $(C_HEADERS) $(MENU_HEADERS) $(C_TRACK) campaign/type.h
	@mkdir -p $(@D)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"
$(MENU_OUT)/banner0.o $(MENU_OUT)/banner1.o $(MENU_OUT)/banner2.o: $(MENU_PLATES) $(MENU_OUT)/art.stamp
$(MENU_OUT)/paint.o $(MENU_OUT)/words.o $(MENU_OUT)/frame.o $(MENU_OUT)/overture.o: $(COUT)/face.h house/letterpress.h
$(MENU_OUT)/overture.o: house/dialogue.inc
$(MENU_OUT)/arrival.o: campaign/cityscape.h $(COUT)/face.h
$(COUT)/obj/render.o $(COUT)/obj/zoom_render.o: $(MENU_SRC)/panel.h
$(COUT)/screen.o $(COUT)/story.o $(COUT)/blocks.o $(COUT)/reader.o: $(MENU_HEADERS)
# Depend directly on the stamp as well as each generated input. Older
# make versions cache sibling timestamps before book.py rewrites them.
# Never link yesterday's text banks against today's page offsets.
$(MENU_OUT)/keywords.o: $(MENU_OUT)/aliases.inc $(MENU_OUT)/text.stamp
$(MENU_OUT)/paint.o: $(MENU_OUT)/plates.inc
$(MENU_OUT)/plates.inc: $(MENU_SRC)/plates.py
	@mkdir -p $(@D)
	$(PYTHON) $< $@
$(MENU_OUT)/tabs.o $(MENU_OUT)/frame.o $(MENU_OUT)/orders.o $(MENU_OUT)/words.o $(MENU_OUT)/paper.o: $(MENU_OUT)/advances.inc $(MENU_OUT)/text.stamp
$(COUT)/hours/glossary.o: $(MENU_OUT)/book.inc $(COUT)/codex_pages.h $(MENU_OUT)/text.stamp
$(COUT)/hours/glossary_estate.o: $(MENU_OUT)/labels.inc $(MENU_OUT)/text.stamp
$(COUT)/hours/glossary_studies.o: $(MENU_OUT)/bestiary.inc $(MENU_OUT)/advances.inc $(MENU_OUT)/text.stamp
$(COUT)/obj/ui.o $(COUT)/obj/game.o: $(MENU_SRC)/warning.h $(MENU_SRC)/cash.h
$(COUT)/obj/render.o $(COUT)/obj/zoom_render.o $(COUT)/obj/game.o: $(MENU_SRC)/speech.h $(MENU_SRC)/voices.h
$(addprefix $(COUT)/,navigation.o display.o journal.o desk.o reader.o land.o tutorial.o tutor_pages.o): $(MENU_HEADERS)
$(addprefix $(COUT)/hours/,scroll.o cabinet.o hours_pages.o glossary.o glossary_estate.o glossary_studies.o): $(MENU_HEADERS)
