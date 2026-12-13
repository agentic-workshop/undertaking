# Include after mine/Makefile and link its unchanged host model.
physic_dir := $(dir $(lastword $(MAKEFILE_LIST)))
.PHONY: campaign-physic-audit
campaign-physic-audit:
	$(HOST_CC) $(C_TEST_FLAGS) "$(physic_dir)physic.c" $(C_HOST) -o "$(PHYSIC_BINARY)"
