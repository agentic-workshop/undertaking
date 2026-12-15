C_HOURS_DOCKETS := bell stag moth petitions
C_HOURS_GENERATED_SOURCES += $(addprefix $(COUT)/hours/docket_,$(addsuffix .c,$(C_HOURS_DOCKETS)))

$(COUT)/hours/docket_%.c: campaign/hours/stories/%.mjs campaign/hours/docket.mjs campaign/codex/pages/layout.mjs house/art/export.mjs assets/glyphs.txt
	$(NODE) campaign/hours/docket.mjs --story $* $@
