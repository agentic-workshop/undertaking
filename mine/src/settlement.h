#ifndef MINE_SETTLEMENT_H
#define MINE_SETTLEMENT_H

#include "sim.h"

enum { YARD_LAYOUT = 1u, YARD_RESTORE_PALETTE = 2u, YARD_SKY = 4u };

enum {
    SETTLEMENT_CAMP = 0, SETTLEMENT_WORKSHOP = 1, SETTLEMENT_TOWN = 2,
    SETTLEMENT_WORKSHOP_REVENUE = 30, SETTLEMENT_TOWN_REVENUE = 120,
    SETTLEMENT_TOWN_BOILERS = 2, SETTLEMENT_LIGHT_TICKS = 64
};
extern uint8_t settlement_stage;
/* Returns nonzero when cached scenery has changed. */
uint8_t settlement_update(const SimState *sim, uint8_t scroll, uint8_t reset) MINE_BANKED;
void settlement_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;
#endif
