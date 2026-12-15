#ifndef HOURS_GEOLOGY_H
#define HOURS_GEOLOGY_H

#include "banking.h"
#include "world.h"

/* Feature coordinates and mineral types are immutable for each lease.
 * Mined stock and excavations remain in the claim's packed terrain. */
enum {
    HOURS_FIRST_CAVERN_LEVEL = 20u,
    HOURS_FIRST_COAL_LEVEL = 12u,
    HOURS_LAST_COAL_LEVEL = 44u
};

static inline uint8_t hours_rock_row(uint8_t y)
{
    return y >= HOURS_FIRST_CAVERN_LEVEL - 1u && y <= WORLD_LAST_LEVEL_Y &&
           ((y - (HOURS_FIRST_CAVERN_LEVEL - 1u)) & (WORLD_LEVEL_STRIDE - 1u)) <=
               WORLD_SHALLOW_OFFSET + 1u && !((y + 1u) & 2u);
}

uint8_t hours_rock(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED;
uint8_t hours_coal(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED;
uint8_t hours_coal_column(uint16_t seed, uint8_t y) MINE_BANKED;
uint16_t hours_cavern_seam(uint16_t seed, uint8_t band) MINE_BANKED;
void hours_open_cavern(uint16_t seed, uint8_t y) MINE_BANKED;
PlacementReason hours_cut_reason(uint16_t seed, uint8_t x, uint8_t y) MINE_BANKED;

/* Set with the legacy ore labels whenever the active world is rebuilt. */
extern uint16_t world_geology_seed;

#endif
