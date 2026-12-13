# Include after mine/Makefile and use the same host compiler and model.
market_dir := $(dir $(lastword $(MAKEFILE_LIST)))
market_model := $(if $(MARKET_TRADE),$(filter-out campaign/trade.c,$(C_HOST)) $(MARKET_TRADE),$(C_HOST))

.PHONY: campaign-market-audit
campaign-market-audit:
	$(HOST_CC) $(C_TEST_FLAGS) -DMARKET_SHIFT=$(MARKET_SHIFT) -DMARKET_MADE_SHIFT=$(MARKET_MADE_SHIFT) -I"$(market_dir)" "$(market_dir)market.c" $(market_model) -o "$(MARKET_BINARY)"
