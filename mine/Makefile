GBDK_HOME ?= $(HOME)/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk
LCC := $(GBDK_HOME)/bin/lcc
HOST_CC ?= cc
PYTHON ?= python3
REPLAY_PYTHON ?= $(GBDK_HOME)/../pyboy-venv/bin/python
ROM := build/ono-sendai-mine.gbc
SOURCES := $(sort $(wildcard src/*.c))
OBJECTS := $(patsubst src/%.c,build/obj/%.o,$(SOURCES))
HEADERS := $(wildcard src/*.h src/*.def)

.PHONY: all rom test coverage model model-check model-replay art check preview playtest qualify
all: rom
rom: model-check $(ROM)

$(ROM): $(OBJECTS)
	"$(LCC)" -Wl-m -Wl-j -Wm-yC -Wm-ynONOSENDAI -o "$@" $(OBJECTS)

build/obj/%.o: src/%.c $(HEADERS)
	@mkdir -p build/obj
	"$(LCC)" -Isrc -c -o "$@" "$<"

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

check: rom model model-replay art coverage
	$(PYTHON) tools/coverage/verify.py
	$(PYTHON) tools/replay/qualify_rom.py

preview: rom
	$(PYTHON) tools/preview/serve.py

playtest: rom
	"$(REPLAY_PYTHON)" tools/replay/playtest.py

qualify: check playtest
