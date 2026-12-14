WORKLOAD := ../acceptance/undertaking-trials/workload
WORKLOAD_FLAGS := $(C_TEST_FLAGS) -DMINE_TRIAL -fpack-struct=1

.PHONY: campaign-workload
campaign-workload:
	@test -d "$(WORKLOAD_TMP)"
	$(HOST_CC) $(WORKLOAD_FLAGS) -Dcampaign_next=workload_native_next -c campaign/shifts.c -o "$(WORKLOAD_TMP)/shifts.o"
	$(HOST_CC) $(WORKLOAD_FLAGS) $(WORKLOAD)/workload.c $(filter-out campaign/shifts.c,$(C_HOST)) "$(WORKLOAD_TMP)/shifts.o" $(JOURNAL_LDFLAGS) -o "$(WORKLOAD_TMP)/workload"
