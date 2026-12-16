C_HOURS_GENERATED_HEADERS += $(COUT)/hours_machinery.h
$(COUT)/pit.stamp: campaign/hours/machines.mjs
ifeq ($(wildcard $(COUT)/hours_machinery.h),)
.PHONY: $(COUT)/pit.stamp
endif
$(COUT)/hours_machinery.h: $(COUT)/pit.stamp
	@test -f "$@"
# Make 3.81 may cache a sibling generated file's old modification time.
# Upload the matching patterns whenever the renderer regenerates its table.
$(COUT)/hours/machinery.o $(C_INK:.c=.o): $(COUT)/pit.stamp
$(COUT)/hours/machinery.o: $(COUT)/actors.h
C_HOURS_GENERATED_HEADERS += $(COUT)/hours_actors.h
$(COUT)/pit.stamp: campaign/hours/actors.mjs
ifeq ($(wildcard $(COUT)/hours_actors.h),)
.PHONY: $(COUT)/pit.stamp
endif
$(COUT)/hours_actors.h: $(COUT)/pit.stamp
	@test -f "$@"
$(COUT)/hours/giants.o: $(COUT)/hours_actors.h $(COUT)/pit.stamp
