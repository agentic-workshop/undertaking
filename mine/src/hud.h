#ifndef MINE_HUD_H
#define MINE_HUD_H

#include "sim.h"

/* Initialize tile patterns and the two fixed window rows with the LCD off. */
void hud_init(void);
void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats);

#endif
