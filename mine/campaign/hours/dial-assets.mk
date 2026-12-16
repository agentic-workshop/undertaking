$(COUT)/hours/shift_face.inc: campaign/hours/dial.mjs
	@mkdir -p "$(@D)"
	$(NODE) "$<" "$@"

$(COUT)/hours/shift_dial.o: $(COUT)/hours/shift_face.inc house/station_street.h
