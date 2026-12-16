#ifndef UNDERTAKING_ARRIVAL_H
#define UNDERTAKING_ARRIVAL_H

#ifdef MINE_HOURS
#include <stdint.h>
#include "banking.h"

void hours_opening_city(void) MINE_BANKED;
void hours_opening_city_focus(uint8_t site) MINE_BANKED;
uint8_t hours_opening_city_move(uint8_t site, uint8_t key) MINE_BANKED;
#endif

#endif
