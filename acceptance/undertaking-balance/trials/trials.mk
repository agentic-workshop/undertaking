TRIAL_DIR := ../acceptance/undertaking-balance/trials
TRIAL_COPIES := src/world_ore.c src/sim.c campaign/shifts.c campaign/letters.c

.PHONY: campaign-trials
campaign-trials:
	@test -n "$(TRIAL_TMP)" && test -d "$(TRIAL_TMP)"
	$(HOST_CC) $(C_TEST_FLAGS) $(TRIAL_DIR)/trials.c $(filter-out $(TRIAL_COPIES),$(C_HOST)) $(addprefix $(TRIAL_TMP)/,$(notdir $(TRIAL_COPIES))) -o "$(TRIAL_TMP)/trials"
