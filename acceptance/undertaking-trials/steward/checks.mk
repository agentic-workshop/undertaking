.PHONY: campaign-steward-checks
campaign-steward-checks: $(COUT)/face.h
	@test -n "$(TRIAL_TMP)" && test -d "$(TRIAL_TMP)"
	$(HOST_CC) $(C_TEST_FLAGS) -DMINE_TRIAL -fpack-struct=1 -I$(COUT) \
		../acceptance/undertaking-trials/steward/checks.c $(C_HOST) $(C_PAGES) \
		$(JOURNAL_LDFLAGS) -o "$(TRIAL_TMP)/steward-checks"
	"$(TRIAL_TMP)/steward-checks"
