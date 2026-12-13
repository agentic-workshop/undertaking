# Add to mine/Makefile so the model and host flags follow the game.
RAIL_SURVEY := $(dir $(lastword $(MAKEFILE_LIST)))
RAIL_OUT ?= /tmp/seedrail

.PHONY: campaign-seedrail
campaign-seedrail:
	$(HOST_CC) $(C_TEST_FLAGS) $(RAIL_SURVEY)branches.c $(C_HOST) -o "$(RAIL_OUT)"
	"$(RAIL_OUT)" > "$(RAIL_OUT).csv"
	gzip -n -9 -c "$(RAIL_OUT).csv" > "$(RAIL_OUT).csv.gz"
