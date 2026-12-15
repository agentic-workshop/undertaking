#ifndef HOURS_STONE_H
#define HOURS_STONE_H

#include "banking.h"
#include <stdint.h>

/* Overview maps use the base tiles. Detail maps select a drawing from the
 * same range by phase, retaining the other eight hardware tiles in the cell. */
enum {
    HOURS_STONE_HARD = 104u,
    HOURS_STONE_CAVERN,
    HOURS_STONE_COAL,
    HOURS_STONE_WATER,
    HOURS_STONE_COPPER = HOURS_STONE_WATER + 3u,
    HOURS_STONE_FOXFIRE = HOURS_STONE_COPPER + 3u,
    HOURS_STONE_END = HOURS_STONE_FOXFIRE + 3u
};

static inline uint8_t hours_stone_tile(uint8_t tile, uint8_t phase)
{
    switch (tile) {
    case HOURS_STONE_WATER:
        phase = (phase >> 1u) & 3u;
        return tile + (phase == 3u ? 1u : phase);
    case HOURS_STONE_COPPER:
        return tile + (phase < 3u ? phase : 0u);
    case HOURS_STONE_FOXFIRE:
        return tile + (phase > 4u && phase < 7u ? phase - 4u : 0u);
    default:
        return tile;
    }
}

void hours_stone_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;
void hours_stone_load(uint8_t phase) MINE_BANKED;
void hours_stone_animate(uint8_t before, uint8_t phase) MINE_BANKED;

#endif
