# Include after mine/Makefile. The runner owns the temporary build directory.
council_dir := $(dir $(lastword $(MAKEFILE_LIST)))
council_model := $(filter-out campaign/journal.c,$(C_HOST))
council_archive := $(council_dir)../../undertaking-balance/chapel
council_flags := $(C_TEST_FLAGS) -fpack-struct=1
ifeq ($(shell uname -s),Darwin)
council_link := -Wl,-no_fixup_chains,-unaligned_pointers,suppress
endif

.PHONY: campaign-council-matrix campaign-council-r8 campaign-council-r8-classic
campaign-council-matrix:
	$(HOST_CC) $(council_flags) -DMINE_TRIAL $(council_defines) $(council_dir)council.c \
		$(council_archive)/save.c $(council_model) $(council_link) -o "$(council_work)/matrix"

campaign-council-r8:
	$(HOST_CC) $(council_flags) -DCHAPEL_ARCHIVE $(council_archive)/chapel.c \
		$(council_archive)/save.c $(council_model) $(council_link) -o "$(council_work)/r8"

campaign-council-r8-classic:
	$(HOST_CC) $(council_flags) -DCHAPEL_ARCHIVE -DMINE_TRIAL $(council_archive)/chapel.c \
		$(council_archive)/save.c $(council_model) $(council_link) -o "$(council_work)/classic"
