ifeq ($(wildcard $(COUT)/stone_art.h),)
.PHONY: $(COUT)/pit.stamp
endif

$(COUT)/pit.stamp: campaign/hours/strata.mjs
$(COUT)/stone_art.h: $(COUT)/pit.stamp
	@test -f "$@"
$(COUT)/hours/stone.o: $(COUT)/stone_art.h
