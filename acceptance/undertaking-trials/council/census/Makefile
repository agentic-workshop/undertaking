# Include after mine/Makefile and the council Makefile.
census_dir := $(dir $(lastword $(MAKEFILE_LIST)))

.PHONY: campaign-council-census
campaign-council-census:
	$(HOST_CC) $(council_flags) -DMINE_TRIAL $(council_defines) $(census_defines) $(census_dir)census.c \
		$(council_archive)/save.c $(council_model) $(council_link) -o "$(council_work)/census"
