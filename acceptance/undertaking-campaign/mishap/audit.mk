# Use the same model and flags as campaign-host in a private source tree.
MISHAP_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
include Makefile
.PHONY: campaign-mishap
campaign-mishap:
	$(HOST_CC) $(C_TEST_FLAGS) -ffunction-sections -fdata-sections -Wl,--gc-sections "$(MISHAP_DIR)search.c" $(C_HOST) -o ./mishap-search
