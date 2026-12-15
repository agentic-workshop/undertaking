#ifndef UNDERTAKING_CONTROLS_H
#define UNDERTAKING_CONTROLS_H
#include "ui.h"

/* The pair is reserved only while a mine and its overlays are visible.
 * Use a short sampling window so the leading button cannot commit an order. */
enum { LENS_KEYS = UI_A | UI_B, LENS_GRACE_FRAMES = 2u };
void ui_find_lift(void) MINE_BANKED;
#ifdef MINE_HOURS
void ui_find_station(uint8_t station) MINE_BANKED;
#endif
uint8_t lens_buttons(uint8_t pad,uint8_t previous) MINE_BANKED;
#endif
