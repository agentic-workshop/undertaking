#ifndef MINE_MINERALS_H
#define MINE_MINERALS_H

#include "world.h"

enum {
    MINE_FOXFIRE_STOCK_BONUS = 8,
    MINE_FOXFIRE_EXTRA_TICKS = 2,
    MINE_CLEAVABLE_HEAVY_QUANTITY = 4,
    /* Bank-one BG tiles 0–6 are the panel frame. Its text starts at 16. */
    MINE_FOXFIRE_BG_TILE = 7
};

/* Coordinates name the drill pad above the seam. Empty sites return TERRAIN_ROCK. */
Terrain world_ore_kind(uint8_t x, uint8_t y);

#endif
