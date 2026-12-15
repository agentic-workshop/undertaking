#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root="$here/../../.."
work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-graph.XXXXXXXX")
trap 'rm -rf "$work"' EXIT

cd "$root"
node mine/campaign/hours/docket.mjs --check
node "$here/graph.mjs" > "$work/CASE_GRAPH.md"
diff -u "$here/CASE_GRAPH.md" "$work/CASE_GRAPH.md"

cd mine
node house/art/export.mjs "$work" >/dev/null
node campaign/mine/export.mjs "$work" --hours >/dev/null
node campaign/hours/portraits.mjs "$work" >/dev/null
if ! make -s -f Makefile -f campaign/campaign.mk -f - HOURS=1     GRAPH_HERE="$here" GRAPH_WORK="$work" graph-host >"$work/build.log" 2>&1 <<'MAKE'
ifeq ($(shell uname -s),Darwin)
GRAPH_DISCARD := -Wl,-dead_strip
else
GRAPH_DISCARD := -Wl,--gc-sections
endif
.PHONY: graph-host
graph-host: $(addprefix $(GRAPH_WORK)/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))
	$(HOST_CC) $(C_TEST_FLAGS) $(C_TRIAL_FLAGS) -fpack-struct=1 -ffunction-sections -fdata-sections \
	  -Icampaign/hours -I"$(GRAPH_WORK)" "$(GRAPH_HERE)/model.c" $(C_HOST) \
	  $(filter-out $(C_HOURS_GENERATED_SOURCES),$(C_HOURS_SOURCES)) $^ \
	  $(JOURNAL_LDFLAGS) $(GRAPH_DISCARD) -o "$(GRAPH_WORK)/model"
$(GRAPH_WORK)/docket_%.c:
	$(NODE) campaign/hours/docket.mjs --story $* "$@"
MAKE
then
    tail -60 "$work/build.log" >&2
    exit 1
fi
"$work/model"
