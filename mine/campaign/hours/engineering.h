#ifndef HOURS_ENGINEERING_H
#define HOURS_ENGINEERING_H

#include "sim.h"
#include "state.h"

/* Read the deed's field patents from any WRAM bank. */
uint8_t hours_field_level(uint8_t tech) MINE_BANKED;
void hours_field_sync(void) MINE_BANKED;

/* One point of damage per strike by a posted drill hand. */
#define HOURS_CREW_STRIKE_TICKS(rank) (12u - (rank))

/* Preserve the original drill cycle while the opening accident is pending. */
uint8_t hours_drill_ticks(uint8_t rate) MINE_BANKED;
void hours_freight_pause(SimCart *cart, uint8_t ticks) MINE_BANKED;

#endif
