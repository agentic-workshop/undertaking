#ifndef MINE_SETTLEMENT_H
#define MINE_SETTLEMENT_H

#include "sim.h"

enum { YARD_LAYOUT = 1u, YARD_RESTORE_PALETTE = 2u };

enum {
    SETTLEMENT_CAMP = 0, SETTLEMENT_WORKSHOP = 1, SETTLEMENT_TOWN = 2,
    SETTLEMENT_WORKSHOP_REVENUE = 30, SETTLEMENT_TOWN_REVENUE = 120,
    SETTLEMENT_TOWN_BOILERS = 2, SETTLEMENT_LIGHT_TICKS = 64,
    SETTLEMENT_SUN = 112, SETTLEMENT_MOON = 113, SETTLEMENT_BAT_FAINT0 = 114,
    SETTLEMENT_SKY_OBJ_PALETTE = 7
};
typedef struct {
    int16_t x, y;
    uint8_t tile;
} SettlementDisc;

extern uint8_t settlement_stage;
uint8_t settlement_stage_for(const SimState *sim) MINE_BANKED;
/* Returns nonzero when cached scenery has changed. */
uint8_t settlement_update(const SimState *sim, uint8_t scroll, uint8_t reset) MINE_BANKED;
void settlement_sky(const SimState *sim, uint8_t subframe, SettlementDisc *disc) MINE_BANKED;
uint8_t settlement_zoom_sky(const SimState *sim, uint8_t subframe, uint8_t camera_y,
                         SettlementDisc *disc) MINE_BANKED;
void settlement_invalidate_light(void) MINE_BANKED;
void settlement_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;
#endif
