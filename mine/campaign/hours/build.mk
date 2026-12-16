.PHONY: campaign-hours campaign-hours-rom campaign-hours-check
ifeq ($(HOURS),1)
campaign-hours: campaign-player
campaign-hours-rom: campaign
campaign-hours-check: campaign $(COUT)/link.json

C_HOURS_CART_FLAGS := --hours
C_HOURS_HOOKS := $(sort $(wildcard campaign/hours/*-assets.mk))
C_HOURS_GENERATED_SOURCES :=
C_HOURS_GENERATED_HEADERS :=
C_TRACK += campaign/hours/build.mk $(C_HOURS_HOOKS)
include $(C_HOURS_HOOKS)

C_HOURS_INPUTS := $(wildcard campaign/hours/*.h campaign/hours/*.inc campaign/hours/*.mjs \
  campaign/hours/*/*.h campaign/hours/*/*.inc campaign/hours/*/*.mjs)
C_HEADERS += $(C_HOURS_INPUTS) $(C_HOURS_GENERATED_HEADERS) campaign/menu/cash.h
$(COUT)/hours/engineering.o: campaign/menu/meter.inc
CFLAGS_GAME += -Icampaign/hours -I$(COUT)/hours
C_HOURS_SOURCES := $(filter-out %_test.c,$(sort $(wildcard campaign/hours/*.c) $(C_HOURS_GENERATED_SOURCES)))
C_HOURS_OBJECTS := $(addprefix $(COUT)/hours/,$(notdir $(C_HOURS_SOURCES:.c=.o)))
ifneq ($(words $(C_HOURS_OBJECTS)),$(words $(sort $(C_HOURS_OBJECTS))))
$(error Hours source filenames must be unique)
endif
C_OBJECTS += $(C_HOURS_OBJECTS)

# The journal, actors, music, reader and mine controls can grow independently.
$(COUT)/score.o: BANK_FLAGS := -Wf-bo120
$(COUT)/journal.o: BANK_FLAGS := -Wf-bo121
$(COUT)/actors.o: BANK_FLAGS := -Wf-bo122
$(addprefix $(COUT)/obj/,zoom_controls.o zoom_freight.o zoom_objects.o): BANK_FLAGS := -Wf-bo123
$(COUT)/trail.o: BANK_FLAGS := -Wf-bo124
$(COUT)/primer.o: BANK_FLAGS := -Wf-bo125
$(COUT)/exchange.o: BANK_FLAGS := -Wf-bo126
# Keep the entry point, interrupt handlers and simulation in fixed ROM.
$(COUT)/obj/game.o: BANK_FLAGS := -Wf-bo127
# Keep the expanded field controls together in bank 2.
$(COUT)/obj/hud.o: BANK_FLAGS := -Wf-bo127

# Assign a whole bank to each Hours source. Recompile when sorting the source
# set changes an assignment, and relink when a module disappears.
C_HOURS_BANKS := $(shell $(PYTHON) -c 'print(*range(64, 120))')
C_HOURS_BANK_MAP :=
define C_HOURS_ASSIGN_BANK
$(if $(C_HOURS_BANKS),,$(error Hours source files exceed the available ROM banks))
$(1): BANK_FLAGS := -Wf-bo$(firstword $(C_HOURS_BANKS))
C_HOURS_BANK_MAP += $(notdir $(1)):$(firstword $(C_HOURS_BANKS))
C_HOURS_BANKS := $(wordlist 2,$(words $(C_HOURS_BANKS)),$(C_HOURS_BANKS))
endef
$(foreach obj,$(C_HOURS_OBJECTS),$(eval $(call C_HOURS_ASSIGN_BANK,$(obj))))

.PHONY: check-hours-assignments
$(COUT)/hours-banks: check-hours-assignments
	@mkdir -p $(@D)
	@set -eu; \
	file=$$(mktemp "$(@D)/.hours-banks.XXXXXX"); \
	trap 'rm -f "$$file"' EXIT; \
	printf '%s\n' $(C_HOURS_BANK_MAP) > "$$file"; \
	if ! cmp -s "$$file" "$@"; then mv "$$file" "$@"; fi

$(COUT)/hours/%.o: campaign/hours/%.c $(C_HEADERS) $(C_TRACK) $(COUT)/hours-banks
	@mkdir -p $(@D)
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"

$(COUT)/hours/%.o: $(COUT)/hours/%.c $(C_HEADERS) $(C_TRACK) $(COUT)/hours-banks
	"$(LCC)" $(CFLAGS_GAME) $(BANK_FLAGS) -c -o "$@" "$<"

include campaign/menu/build.mk

C_HOURS_LINK_OUTPUTS := $(CROM) $(CROM:.gbc=.ihx) $(CROM:.gbc=.map) $(CROM:.gbc=.noi)
C_HOURS_VERIFY := ../acceptance/undertaking-hours/link/verify.py
ifneq ($(words $(wildcard $(C_HOURS_LINK_OUTPUTS))),$(words $(C_HOURS_LINK_OUTPUTS)))
.PHONY: restore-hours-link-outputs
$(CROM): restore-hours-link-outputs
endif

$(CROM): $(C_OBJECTS) $(COUT)/hours-banks $(C_HOURS_VERIFY) $(ROM_QUALIFIER)
	@set -eu; \
	stage=$$(mktemp -d "$(@D)/.hours-link.XXXXXX"); \
	trap 'rm -r "$$stage"' EXIT; \
	for object in $(C_OBJECTS); do \
		mkdir -p "$$stage/$$(dirname "$$object")"; \
		ln -s "$$PWD/$$object" "$$stage/$$object"; \
	done; \
	lcc="$(LCC)"; \
	case "$$lcc" in /*) ;; *) lcc="$$PWD/$$lcc";; esac; \
	(cd "$$stage" && "$$lcc" $(CART_LINK_FLAGS) -o "$@" $(C_OBJECTS)); \
	"$(PYTHON)" -B $(C_HOURS_VERIFY) --layout-only --rom "$$stage/$@"; \
	mv "$$stage/$(@:.gbc=.ihx)" "$$stage/$(@:.gbc=.map)" "$$stage/$(@:.gbc=.noi)" "$(@D)"; \
	mv "$$stage/$@" "$@"

$(filter-out $(CROM),$(C_HOURS_LINK_OUTPUTS)): $(CROM)
	@test -f "$@"

$(COUT)/link.json: $(CROM) $(COUT)/undertaking-volatile.gbc $(CROM:.gbc=.noi) $(COUT)/hours-banks $(C_HOURS_VERIFY) $(ROM_QUALIFIER)
	"$(PYTHON)" -B $(C_HOURS_VERIFY) --rom $(CROM) --out "$@" --objects $(C_OBJECTS)
else
.PHONY: build-hours-targets
campaign-hours campaign-hours-rom campaign-hours-check: build-hours-targets
build-hours-targets:
	$(MAKE) HOURS=1 $(filter campaign-hours campaign-hours-rom campaign-hours-check,$(MAKECMDGOALS))
endif
