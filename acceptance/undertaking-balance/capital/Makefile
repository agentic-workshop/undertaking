# Load after mine/Makefile to link the same campaign model as campaign-host.
capital_dir := $(dir $(lastword $(MAKEFILE_LIST)))

.PHONY: campaign-capital-audit
campaign-capital-audit:
	@test -n "$(CAPITAL_WORK)"
	@mkdir -p "$(CAPITAL_WORK)"
	$(HOST_CC) $(C_TEST_FLAGS) $(capital_dir)capital.c $(C_HOST) -o "$(CAPITAL_WORK)/capital"
