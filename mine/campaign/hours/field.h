#ifndef HOURS_FIELD_H
#define HOURS_FIELD_H

#include "sim.h"

enum HoursFieldLink {
    FIELD_PATENTS, FIELD_CREWS, FIELD_BUNKER, FIELD_ORDER_COST, FIELD_KEYS,
    FIELD_STAFFER, FIELD_FUEL_INFO, FIELD_LINK_COUNT
};
enum HoursFieldStation { FIELD_NO_STATION, FIELD_STAFFED, FIELD_MISSING };

uint8_t hours_field_open(uint8_t link) MINE_BANKED;
/* Consume a request after the books have been mapped. */
uint8_t hours_field_route(uint8_t *ref) MINE_BANKED;
uint8_t hours_field_station(const SimMachine *machine) MINE_BANKED;
void hours_field_crews(uint8_t *staffed, uint8_t *missing) MINE_BANKED;

#endif
