.PHONY: campaign-seams
campaign-seams:
	@set -eu; \
	tmp=$$(mktemp -d "$${TMPDIR:-/tmp}/ono-seams.XXXXXX"); \
	trap 'rm -rf "$$tmp"' EXIT; \
	$(HOST_CC) $(C_TEST_FLAGS) -DMINE_TRIAL -fpack-struct=1 \
		../acceptance/undertaking-trials/seams/seams.c \
		$(filter-out campaign/journal.c,$(C_HOST)) $(JOURNAL_LDFLAGS) -o "$$tmp/seams" \
		2>"$$tmp/build.log" || { cat "$$tmp/build.log"; exit 1; }; \
	"$$tmp/seams"
