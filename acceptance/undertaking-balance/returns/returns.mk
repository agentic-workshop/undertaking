# Include after mine/Makefile to reuse the cartridge's native host sources and flags.
RETURNS_SOURCE := $(dir $(lastword $(MAKEFILE_LIST)))returns.c
.PHONY: campaign-returns
campaign-returns:
	$(HOST_CC) $(C_TEST_FLAGS) $(RETURNS_SOURCE) $(C_HOST) -o "$(RETURNS_BINARY)"
