#ifndef MINE_HOURS_PANEL_H
#define MINE_HOURS_PANEL_H

#include <stdint.h>
#include "banking.h"

enum { FIELD_PANEL_TOP = 1u << 6, FIELD_PANEL_BOTTOM = 1u << 7 };

void field_panel_load(void) MINE_BANKED;
void field_panel_focus_text(uint8_t first, uint8_t count, const uint8_t *data) MINE_BANKED;
void field_panel_chrome(uint8_t *tiles, uint8_t *attrs, uint8_t width,
                        uint8_t style) MINE_BANKED;

#endif
