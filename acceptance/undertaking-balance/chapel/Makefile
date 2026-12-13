# Include after the R8 mine/Makefile. All objects and altered files are temporary.
chapel_dir := $(dir $(lastword $(MAKEFILE_LIST)))
chapel_flags := $(C_TEST_FLAGS) -fpack-struct=1 -DCHAPEL_ARCHIVE
ifeq ($(shell uname -s),Darwin)
chapel_ldflags := -Wl,-no_fixup_chains,-unaligned_pointers,suppress
endif
chapel_common := $(chapel_dir)chapel.c $(chapel_dir)save.c $(filter-out campaign/journal.c,$(C_HOST))

.PHONY: campaign-chapel-native campaign-chapel-rent
campaign-chapel-native:
	$(HOST_CC) $(chapel_flags) $(chapel_common) $(chapel_ldflags) -o "$(chapel_work)/native"

campaign-chapel-rent:
	$(HOST_CC) $(chapel_flags) -DCHAPEL_RENT_HOOK $(filter-out campaign/letters.c,$(chapel_common)) \
		"$(chapel_work)/letters.c" $(chapel_ldflags) -o "$(chapel_work)/receipt"
