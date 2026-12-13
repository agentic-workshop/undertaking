LIFE_HOME := ../acceptance/undertaking-balance/life

.PHONY: campaign-life
campaign-life:
	@test -n "$(LIFE_TMP)" && test -d "$(LIFE_TMP)"
	$(HOST_CC) $(C_TEST_FLAGS) -Dcampaign_next=life_native_next -c campaign/shifts.c -o "$(LIFE_TMP)/shifts.o"
	$(HOST_CC) $(C_TEST_FLAGS) -Dcampaign_dispatch=life_native_dispatch -c campaign/letters.c -o "$(LIFE_TMP)/letters.o"
	$(HOST_CC) $(C_TEST_FLAGS) $(LIFE_HOME)/life.c $(filter-out campaign/shifts.c campaign/letters.c,$(C_HOST)) "$(LIFE_TMP)/shifts.o" "$(LIFE_TMP)/letters.o" -o "$(LIFE_TMP)/life"
