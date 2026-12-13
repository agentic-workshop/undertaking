# Include after mine/Makefile. All generated files go to the caller's temp directory.
power_dir := $(dir $(lastword $(MAKEFILE_LIST)))
power_work ?= /tmp/undertaking-power

.PHONY: campaign-balance-power campaign-balance-power-native
campaign-balance-power:
	@mkdir -p "$(power_work)"
	@test "$$(grep -Fc 'if (money) campaign_gain(money);' campaign/letters.c)" -eq 1
	awk '{ sub(/if \(money\) campaign_gain\(money\);/, "if (money) power_report_money(id,money);"); print } \
		/#include "campaign.h"/ { print "extern void power_report_money(uint8_t id, uint16_t amount);" }' \
		campaign/letters.c > "$(power_work)/letters.c"
	$(HOST_CC) $(C_TEST_FLAGS) $(power_dir)power.c $(filter-out campaign/letters.c,$(C_HOST)) "$(power_work)/letters.c" -o "$(power_work)/power"

campaign-balance-power-native:
	@mkdir -p "$(power_work)"
	$(HOST_CC) $(C_TEST_FLAGS) -DPOWER_NATIVE $(power_dir)power.c $(C_HOST) -o "$(power_work)/power-native"
