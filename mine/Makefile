GBDK_HOME ?= $(HOME)/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk
LCC := $(GBDK_HOME)/bin/lcc
HOST_CC ?= cc
PYTHON ?= python3
REPLAY_PYTHON ?= $(GBDK_HOME)/../pyboy-venv/bin/python
ROM := build/ono-sendai-mine.gbc
ROM_BANKS := 8
ROM_QUALIFIER := tools/replay/qualify_rom.py
ZOOM_PAN_FRAMES := 8
ZOOM_SWITCH_FRAMES := 28
SOURCES := $(sort $(wildcard src/*.c))
OBJECTS := $(patsubst src/%.c,build/obj/%.o,$(SOURCES))
HEADERS := $(wildcard src/*.h src/*.def)
ROM_LINK_FLAGS := -Wl-m -Wl-j -Wm-yC -Wm-ynUNDERTAKING -Wm-yt0x19 -Wm-yo$(ROM_BANKS)

# Bank 0 holds the entry point, interrupts and shared runtime. Keep each
# renderer with the metadata it reads directly. Raw 3x pattern pages share
# banks 3, 4 and 5 with their upload routines.
BANK1_OBJECTS := $(addprefix build/obj/,art_assets.o hud_ink.o render.o)
BANK2_OBJECTS := $(addprefix build/obj/,hud.o ui.o zoom_controls.o zoom_freight.o zoom_objects.o)
BANK3_OBJECTS := $(addprefix build/obj/,sim_combat.o sim_freight.o sim_research.o zoom_patterns_c.o)
BANK4_OBJECTS := $(addprefix build/obj/,title.o title_art.o zoom_patterns_a.o)
BANK5_OBJECTS := $(addprefix build/obj/,book.o zoom_patterns_b.o)
BANK6_OBJECTS := $(addprefix build/obj/,settlement.o settlement_art.o wildlife.o)
BANK7_OBJECTS := $(addprefix build/obj/,zoom_render.o zoom_assets.o)

.PHONY: all rom test coverage model model-check model-replay art zoom-render-check check preview playtest zoom-playtest qualify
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
	"$(PYTHON)" $(ROM_QUALIFIER) --layout-only --zoom --banks $(ROM_BANKS) --rom "$$stage/$@" --objects $(OBJECTS); \
	mv "$$stage/$(@:.gbc=.ihx)" "$$stage/$(@:.gbc=.map)" "$$stage/$(@:.gbc=.noi)" "$(@D)"; \
	mv "$$stage/$@" "$@"

$(BANK1_OBJECTS): BANK_FLAGS := -Wf-bo1
$(BANK2_OBJECTS): BANK_FLAGS := -Wf-bo2
$(BANK3_OBJECTS): BANK_FLAGS := -Wf-bo3
$(BANK4_OBJECTS): BANK_FLAGS := -Wf-bo4
$(BANK5_OBJECTS): BANK_FLAGS := -Wf-bo5
$(BANK6_OBJECTS): BANK_FLAGS := -Wf-bo6
$(BANK7_OBJECTS): BANK_FLAGS := -Wf-bo7

build/obj/%.o: src/%.c $(HEADERS) Makefile
	@mkdir -p build/obj
	"$(LCC)" -DMINE_BANKED_ROM $(BANK_FLAGS) -Isrc -c -o "$@" "$<"

test: model zoom-render-check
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
	$(PYTHON) tools/art/zoom_export.py --check --verify-capture

zoom-render-check:
	@mkdir -p build
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -pedantic -Isrc tests/probes/zoom_render.c \
		src/zoom_render.c src/zoom_projection.c src/zoom_objects.c src/zoom_assets.c \
		src/zoom_patterns_a.c src/zoom_patterns_b.c src/zoom_patterns_c.c -o build/zoom-render-test
	build/zoom-render-test

check: rom model model-replay art coverage zoom-render-check
	$(PYTHON) tools/coverage/verify.py
	$(PYTHON) tools/replay/qualify_rom.py

preview: rom
	$(PYTHON) tools/preview/serve.py

playtest: rom
	"$(REPLAY_PYTHON)" tools/replay/playtest.py

zoom-playtest: rom
	@set -eu; \
	mkdir -p build/playtest; \
	out=$$(mktemp -d build/playtest/zoom.XXXXXX); \
	rom_sha=$$("$(PYTHON)" -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$(ROM)"); \
	noi_sha=$$("$(PYTHON)" -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$(ROM:.gbc=.noi)"); \
	run() { \
		script="$$1"; shift; \
		"$(REPLAY_PYTHON)" "$$script" --rom "$(ROM)" \
			--expected-sha256 "$$rom_sha" --expected-noi-sha256 "$$noi_sha" "$$@"; \
	}; \
	printf '%s\n' 'In LCD frames, zoom requires response within 6, steady tick p95 within 24, pan within $(ZOOM_PAN_FRAMES), and switch or large reposition within $(ZOOM_SWITCH_FRAMES).'; \
	status=0; \
	run tools/replay/zoom_pad.py --pan-budget "$(ZOOM_PAN_FRAMES)" --switch-budget "$(ZOOM_SWITCH_FRAMES)" --out "$$out/pad" || status=1; \
	run tools/replay/zoom_stress.py --pan-frames "$(ZOOM_PAN_FRAMES)" --switch-frames "$(ZOOM_SWITCH_FRAMES)" --out "$$out/stress" || status=1; \
	run tools/replay/zoom_fallback.py --recovery-frames "$(ZOOM_SWITCH_FRAMES)" --out "$$out/fallback" || status=1; \
	run tools/replay/zoom_economy.py --out "$$out/equivalence" || status=1; \
	run tools/replay/zoom_visual.py --pan-budget "$(ZOOM_PAN_FRAMES)" --out "$$out/visual" || status=1; \
	run tests/art/zoom_equipment.py --out "$$out/equipment" || status=1; \
	printf 'Native zoom evidence %s\n' "$$out"; \
	exit "$$status"

qualify: check
	$(MAKE) -k playtest zoom-playtest

ifneq ($(filter house%,$(MAKECMDGOALS)),)
include house/house.mk
endif

ifneq ($(filter campaign% codex% build/campaign/% build/campaign-trial/% build/campaign-hours/%,$(MAKECMDGOALS)),)
include campaign/campaign.mk
endif
