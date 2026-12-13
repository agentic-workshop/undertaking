# Merge this file with mine/Makefile to share exactly the host model.
.PHONY: campaign-reach-balance
campaign-reach-balance:
	@set -eu; tmp=$$(mktemp -d); trap 'rm -f "$$tmp/economy"; rmdir "$$tmp"' EXIT; \
	$(HOST_CC) $(C_TEST_FLAGS) ../acceptance/undertaking-reach/balance/economy.c $(C_HOST) -o "$$tmp/economy"; \
	"$$tmp/economy"
