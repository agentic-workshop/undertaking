#ifndef MINE_HUD_H
#define MINE_HUD_H

#include "sim.h"

/* Initialize tile patterns and the two fixed window rows with the LCD off. */
void hud_init(void) MINE_BANKED;
/* Restore the window map, including live alerts, after reading the Codex. */
void hud_restore(void) MINE_BANKED;
void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats) MINE_BANKED;

/* The renderer bank owns the art used by these transfers. */
void hud_paint_ink(const uint8_t *characters, uint8_t first, uint8_t count,
                   uint8_t red) MINE_BANKED;
void hud_paint_icons(void) MINE_BANKED;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
void hud_paint_till_glint(uint8_t active) MINE_BANKED;
/* Window pattern bank 1, between the overview scenery and dial. */
enum { HUD_CASH_METER_FIRST = 110u, HUD_CASH_METER_MINI = 114u, HUD_CASH_REINK = 0x80u };
enum {
    RASTER_IDLE = 0xffu, PIT_FIELD_LAST_LINE = 127u,
    PIT_DIAL_TOP_START = 3u, PIT_DIAL_LOW_START = 103u,
    PIT_DETAIL_DIAL_TOP = 0x80u | PIT_DIAL_TOP_START, PIT_DETAIL_DIAL_LOW_START = 71u
};
uint8_t hud_pit_window(uint8_t type, uint8_t prior, uint8_t window_y) MINE_BANKED;
void hud_cash_lens(uint8_t detail) MINE_BANKED;
void hud_cash_reset(void) MINE_BANKED;
uint8_t hud_cash_update(uint16_t cash, uint8_t debt) MINE_BANKED;
#endif
void hud_paint_alert(uint8_t x, uint8_t active) MINE_BANKED;

#endif
