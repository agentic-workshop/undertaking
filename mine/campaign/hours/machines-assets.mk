C_HOURS_GENERATED_HEADERS += $(COUT)/hours_machinery.h
$(COUT)/pit.stamp: campaign/hours/machines.mjs
ifeq ($(wildcard $(COUT)/hours_machinery.h),)
.PHONY: $(COUT)/pit.stamp
endif
$(COUT)/hours_machinery.h: $(COUT)/pit.stamp
	@test -f "$@"
$(COUT)/hours/machinery.o: $(COUT)/actors.h
C_HOURS_GENERATED_HEADERS += $(COUT)/hours_actors.h
$(COUT)/pit.stamp: campaign/hours/actors.mjs
ifeq ($(wildcard $(COUT)/hours_actors.h),)
.PHONY: $(COUT)/pit.stamp
endif
$(COUT)/hours_actors.h: $(COUT)/pit.stamp
	@test -f "$@"
$(COUT)/hours/giants.o: $(COUT)/hours_actors.h
