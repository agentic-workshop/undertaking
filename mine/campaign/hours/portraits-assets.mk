HOURS_PORTRAITS := $(addprefix $(COUT)/hours/,portraits_local.inc portraits_reach.inc portraits_surround.inc)
ifneq ($(words $(wildcard $(HOURS_PORTRAITS))),$(words $(HOURS_PORTRAITS)))
.PHONY: $(COUT)/hours/portraits.stamp
endif
$(COUT)/hours/portraits.stamp: campaign/hours/portraits.mjs campaign/hours/portrait-founders.mjs campaign/hours/portrait-sitters.mjs campaign/hours/leaders.c house/art/ink.mjs
	$(NODE) campaign/hours/portraits.mjs "$(@D)"
	@touch "$@"
$(HOURS_PORTRAITS): $(COUT)/hours/portraits.stamp
	@test -f "$@"
$(COUT)/hours/portraits.o $(COUT)/hours/portraits_reach.o: $(COUT)/hours/portraits.stamp
$(COUT)/hours/portraits.o: $(COUT)/hours/portraits_local.inc $(COUT)/hours/portraits_surround.inc campaign/hours/portraits-render.inc
$(COUT)/hours/portraits_reach.o: $(COUT)/hours/portraits_reach.inc campaign/hours/portraits-render.inc
