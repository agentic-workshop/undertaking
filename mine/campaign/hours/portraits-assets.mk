HOURS_PORTRAITS := $(addprefix $(COUT)/hours/,portraits_local.inc portraits_reach.inc)
ifneq ($(words $(wildcard $(HOURS_PORTRAITS))),2)
.PHONY: $(COUT)/hours/portraits.stamp
endif
$(COUT)/hours/portraits.stamp: campaign/hours/portraits.mjs campaign/hours/leaders.c campaign/art/portraits.mjs house/art/rider.mjs house/art/ink.mjs
	$(NODE) campaign/hours/portraits.mjs "$(@D)"
	@touch "$@"
$(HOURS_PORTRAITS): $(COUT)/hours/portraits.stamp
	@test -f "$@"
$(COUT)/hours/portraits.o: $(COUT)/hours/portraits_local.inc campaign/hours/portraits-render.inc
$(COUT)/hours/portraits_reach.o: $(COUT)/hours/portraits_reach.inc campaign/hours/portraits-render.inc
