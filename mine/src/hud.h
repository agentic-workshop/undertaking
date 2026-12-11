#ifndef MINE_HUD_H
#define MINE_HUD_H

#include "sim.h"

/* Initialize tile patterns and the two fixed window rows with the LCD off. */
void hud_init(void) MINE_BANKED;
/* Restore the window map, including live alerts, after reading the Codex. */
void hud_restore(void) MINE_BANKED;
void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats) MINE_BANKED;

/* The renderer bank owns the art used by these transfers. */
void hud_paint_ink(const uint8_t *characters, uint8_t first, uint8_t count) MINE_BANKED;
void hud_paint_icons(void) MINE_BANKED;
void hud_paint_alert(uint8_t x, uint8_t active) MINE_BANKED;

#endif
