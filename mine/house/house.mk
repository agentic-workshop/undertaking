# Same mine code, private link directory. Never overwrite the qualified release.
NODE ?= node
HOUSE_OUT := build/house
HOUSE_ROM := $(HOUSE_OUT)/undertaking-house.gbc
HOUSE_MAPS := orra foundry rider director broker master veil
HOUSE_MINE := $(patsubst build/obj/%,$(HOUSE_OUT)/obj/%,$(OBJECTS))
HOUSE_OBJECTS := $(HOUSE_MINE) $(addprefix $(HOUSE_OUT)/,story.o screen.o $(addsuffix .o,$(HOUSE_MAPS)))
HOUSE_FLAGS := -DMINE_BANKED_ROM -DMINE_HOUSE -Isrc -Ihouse -I$(HOUSE_OUT)
HOUSE_BANKS := 16
.PHONY: house house-test
house: model-check $(HOUSE_ROM)

$(HOUSE_ROM): $(HOUSE_OBJECTS)
	"$(LCC)" $(filter-out -Wm-yo%,$(ROM_LINK_FLAGS)) -Wm-yo$(HOUSE_BANKS) -o "$@" $(HOUSE_OBJECTS)

# Reuse the mine bank assignments for the trial link.
$(foreach n,1 2 3 4 5 6 7,$(eval $(patsubst build/obj/%,$(HOUSE_OUT)/obj/%,$(BANK$(n)_OBJECTS)): BANK_FLAGS := -Wf-bo$(n)))
$(HOUSE_OUT)/obj/%.o: src/%.c $(HEADERS) house/house.h Makefile house/house.mk
	@mkdir -p $(@D)
	"$(LCC)" $(HOUSE_FLAGS) $(BANK_FLAGS) -c -o "$@" "$<"

$(HOUSE_OUT)/screen.o: BANK_FLAGS := -Wf-bo8
$(HOUSE_OUT)/screen.o: house/dialogue.inc
$(HOUSE_OUT)/story.o: BANK_FLAGS := -Wf-bo9
$(HOUSE_OUT)/orra.o $(HOUSE_OUT)/foundry.o: BANK_FLAGS := -Wf-bo10
$(HOUSE_OUT)/rider.o $(HOUSE_OUT)/master.o: BANK_FLAGS := -Wf-bo11
$(HOUSE_OUT)/director.o: BANK_FLAGS := -Wf-bo12
$(HOUSE_OUT)/broker.o: BANK_FLAGS := -Wf-bo13
$(HOUSE_OUT)/veil.o: BANK_FLAGS := -Wf-bo14
$(HOUSE_OUT)/%.o: house/%.c $(HEADERS) house/house.h house/letterpress.h house/station_street.h house/house.mk $(HOUSE_OUT)/face.h
	"$(LCC)" $(HOUSE_FLAGS) $(BANK_FLAGS) -c -o "$@" "$<"
$(HOUSE_OUT)/%.o: $(HOUSE_OUT)/%.c src/hal.h house/house.h house/house.mk
	"$(LCC)" $(HOUSE_FLAGS) $(BANK_FLAGS) -c -o "$@" "$<"

HOUSE_GENERATED := $(HOUSE_OUT)/face.h $(addprefix $(HOUSE_OUT)/,$(addsuffix .c,$(HOUSE_MAPS)))
# A single producer works with GNU Make 3.81 as shipped with macOS. Rebuild
# all the pattern pages if any of them have been removed from the cache.
ifneq ($(words $(wildcard $(HOUSE_GENERATED))),$(words $(HOUSE_GENERATED)))
.PHONY: $(HOUSE_OUT)/art.stamp
endif
$(HOUSE_OUT)/art.stamp: $(wildcard house/art/*.mjs) assets/glyphs.txt
	$(NODE) house/art/export.mjs $(HOUSE_OUT)
	@touch $@
$(HOUSE_GENERATED): $(HOUSE_OUT)/art.stamp
	@test -f "$@"

HOUSE_CORE := $(addprefix src/,fsm.c world.c world_ore.c world_sites.c placement.c sim.c sim_freight.c sim_combat.c sim_research.c)
$(HOUSE_OUT)/story-test: house/story_test.c house/story.c $(HOUSE_CORE) house/house.h $(HEADERS) house/house.mk
	@mkdir -p $(@D)
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -pedantic -O2 -DMINE_HOUSE -Isrc -Ihouse \
		house/story_test.c house/story.c $(HOUSE_CORE) -o "$@"

.PHONY: house-host
house-host: $(HOUSE_OUT)/story-test
	$(HOUSE_OUT)/story-test

house-test: house house-host
	"$(REPLAY_PYTHON)" house/playtest.py --rom "$(HOUSE_ROM)"

.PHONY: house-player
house-player: house
	$(NODE) house/pack.mjs
