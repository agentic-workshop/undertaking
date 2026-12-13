SURVEY_HOME := ../acceptance/undertaking-survey/economy
FIELD_TMP ?= /tmp
.PHONY: campaign-survey-plan
campaign-survey-plan:
	$(HOST_CC) $(C_TEST_FLAGS) $(SURVEY_HOME)/plan.c $(C_HOST) -o "$(FIELD_TMP)/campaign-survey-plan"
	"$(FIELD_TMP)/campaign-survey-plan" > "$(FIELD_TMP)/plans.bin"
