market_dir := $(dir $(lastword $(MAKEFILE_LIST)))

.PHONY: campaign-market-trial-evidence
campaign-market-trial-evidence: $(COUT)/face.h
	$(HOST_CC) $(C_TEST_FLAGS) -DMINE_TRIAL -fpack-struct=1 -I"$(COUT)" \
		"$(market_dir)market_test.c" campaign/exchange.c $(C_HOST) $(JOURNAL_LDFLAGS) -o "$(COUT)/market-trial"
	"$(COUT)/market-trial"
