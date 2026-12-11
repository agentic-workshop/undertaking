GBDK_HOME ?= $(HOME)/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk
LCC := $(GBDK_HOME)/bin/lcc
HOST_CC ?= cc
PYTHON ?= python3
REPLAY_PYTHON ?= $(GBDK_HOME)/../pyboy-venv/bin/python
ROM := build/ono-sendai-mine.gbc
ROM_BANKS := 8
ROM_QUALIFIER := tools/replay/qualify_rom.py
SOURCES := $(sort $(wildcard src/*.c))
OBJECTS := $(patsubst src/%.c,build/obj/%.o,$(SOURCES))
HEADERS := $(wildcard src/*.h src/*.def)
ROM_LINK_FLAGS := -Wl-m -Wl-j -Wm-yC -Wm-ynUNDERTAKING -Wm-yt0x19 -Wm-yo$(ROM_BANKS)

# Bank 0 holds the entry point, interrupts and shared runtime. Keep each
# renderer with its own ROM tables so its tile and font pointers stay valid.
BANK1_OBJECTS := $(addprefix build/obj/,art_assets.o hud.o render.o)
BANK2_OBJECTS := build/obj/ui.o
BANK3_OBJECTS := $(addprefix build/obj/,sim_combat.o sim_freight.o sim_research.o)
BANK4_OBJECTS := $(addprefix build/obj/,title.o title_art.o)
BANK5_OBJECTS := build/obj/book.o
BANK6_OBJECTS := $(addprefix build/obj/,settlement.o settlement_art.o wildlife.o)

.PHONY: all rom test coverage model model-check model-replay art check preview playtest qualify
.DELETE_ON_ERROR:
all: rom
rom: model-check $(ROM)

$(ROM): $(OBJECTS) $(ROM_QUALIFIER)
	@set -eu; \
	stage=$$(mktemp -d "$(@D)/.rom-link.XXXXXX"); \
	trap 'rm -r "$$stage"' EXIT; \
	mkdir "$$stage/build"; \
	ln -s ../../obj "$$stage/build/obj"; \
	lcc="$(LCC)"; \
	case "$$lcc" in /*) ;; *) lcc="$$PWD/$$lcc";; esac; \
	(cd "$$stage" && "$$lcc" $(ROM_LINK_FLAGS) -o "$@" $(OBJECTS)); \
	"$(PYTHON)" $(ROM_QUALIFIER) --layout-only --banks $(ROM_BANKS) --rom "$$stage/$@" --objects $(OBJECTS); \
	mv "$$stage/$(@:.gbc=.ihx)" "$$stage/$(@:.gbc=.map)" "$$stage/$(@:.gbc=.noi)" "$(@D)"; \
	mv "$$stage/$@" "$@"

$(BANK1_OBJECTS): BANK_FLAGS := -Wf-bo1
$(BANK2_OBJECTS): BANK_FLAGS := -Wf-bo2
$(BANK3_OBJECTS): BANK_FLAGS := -Wf-bo3
$(BANK4_OBJECTS): BANK_FLAGS := -Wf-bo4
$(BANK5_OBJECTS): BANK_FLAGS := -Wf-bo5
$(BANK6_OBJECTS): BANK_FLAGS := -Wf-bo6

build/obj/%.o: src/%.c $(HEADERS) Makefile
	@mkdir -p build/obj
	"$(LCC)" -DMINE_BANKED_ROM $(BANK_FLAGS) -Isrc -c -o "$@" "$<"

test: model
	$(PYTHON) tools/coverage/run.py --test-only

coverage: model-check
	$(PYTHON) tools/coverage/run.py

model-check:
	$(PYTHON) tools/fsm_graph.py --check

model:
	@mkdir -p build/model
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -pedantic -DMINE_FSM_TRACE -Isrc src/fsm.c tests/fsm_test.c -o build/model/fsm-test
	build/model/fsm-test --trace > build/model/fsm-table.tsv
	$(PYTHON) tools/fsm_graph.py --check --self-test --trace build/model/fsm-table.tsv --require-all --manifest build/model/fsm-model.json

model-replay: model-check
	$(PYTHON) tools/model/replay.py --out build/model/replayed

art:
	$(PYTHON) tools/art/export.py --check
	$(PYTHON) tools/art/settlement.py --check
	$(PYTHON) tools/art/undertaking_title.py --check

check: rom model model-replay art coverage
	$(PYTHON) tools/coverage/verify.py
	$(PYTHON) tools/replay/qualify_rom.py

preview: rom
	$(PYTHON) tools/preview/serve.py

playtest: rom
	"$(REPLAY_PYTHON)" tools/replay/playtest.py

qualify: check playtest
