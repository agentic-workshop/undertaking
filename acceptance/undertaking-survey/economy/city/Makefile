# Include after mine/Makefile to use the release's C_HOST source list.
city_dir := $(dir $(lastword $(MAKEFILE_LIST)))
city_bin ?= /tmp/seedcity
.PHONY: campaign-survey-city
campaign-survey-city:
	$(HOST_CC) $(C_TEST_FLAGS) $(city_dir)city.c $(C_HOST) -o "$(city_bin)"
