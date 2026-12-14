CHAPEL_TEST := ../acceptance/undertaking-trials/chapel/chapel_test.c
CHAPEL_INPUTS := $(CHAPEL_TEST) $(C_HOST) $(C_PAGES) $(C_HEADERS) campaign/trial.h \
	campaign/type.h campaign/quality.mk $(wildcard campaign/trial/*.inc) $(COUT)/face.h \
	$(lastword $(MAKEFILE_LIST))

.PHONY: campaign-chapel-trial-test
campaign-chapel-trial-test: $(COUT)/chapel-test $(COUT)/chapel-cap-three-test
	"$(COUT)/chapel-test"
	"$(COUT)/chapel-cap-three-test"

$(COUT)/chapel-cap-three-test: CHAPEL_FLAGS := -DTRIAL_CHAPEL_CAP=3
$(COUT)/chapel-test $(COUT)/chapel-cap-three-test: $(CHAPEL_INPUTS)
	$(HOST_CC) $(C_TEST_FLAGS) -fpack-struct=1 -DMINE_TRIAL $(CHAPEL_FLAGS) -I$(COUT) \
		$(CHAPEL_TEST) $(C_HOST) $(C_PAGES) $(JOURNAL_LDFLAGS) -o "$@"
