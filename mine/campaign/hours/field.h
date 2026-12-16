#ifndef HOURS_FIELD_H
#define HOURS_FIELD_H

#include "sim.h"

enum HoursFieldLink {
    FIELD_PATENTS, FIELD_CREWS, FIELD_BUNKER, FIELD_ORDER_COST, FIELD_KEYS,
    FIELD_STAFFER, FIELD_FUEL_INFO, FIELD_CORE, FIELD_GUIDE, FIELD_BOOKS, FIELD_LIBRARY,
    FIELD_HAULAGE, FIELD_EXTRACTION, FIELD_ARMOUR, FIELD_GUNNERY, FIELD_BOILERS, FIELD_CITY,
    FIELD_LINK_COUNT
};
enum HoursFieldStation { FIELD_NO_STATION, FIELD_STAFFED, FIELD_MISSING };

uint8_t hours_field_open(uint8_t link) MINE_BANKED;
uint8_t hours_field_study_link(uint8_t kind) MINE_BANKED;
uint8_t hours_field_installation(uint8_t tech) MINE_BANKED;
uint8_t hours_field_post(const SimMachine *machine) MINE_BANKED;
uint8_t hours_field_creature(uint8_t slot) MINE_BANKED;
uint8_t hours_creatures_at(uint8_t x, uint8_t y) MINE_BANKED;
uint8_t hours_creature_slot(void) MINE_BANKED;
void hours_creature_name(uint8_t slot, uint8_t targets, char *text) MINE_BANKED;
/* Return the active pit for a field excursion, or NONE. */
uint8_t hours_field_departure(void) MINE_BANKED;
uint8_t hours_field_active(void) MINE_BANKED;
uint8_t hours_field_home(void) MINE_BANKED;
/* Station index requested by the current field excursion, or NONE. */
uint8_t hours_field_crew_focus(void) MINE_BANKED;
/* Consume a request after the books have been mapped. */
uint8_t hours_field_route(uint8_t *ref) MINE_BANKED;
uint8_t hours_field_station(const SimMachine *machine) MINE_BANKED;
void hours_field_crews(uint8_t *staffed, uint8_t *missing) MINE_BANKED;

/* Both hooks preserve the active mine camera and have no book-bank writes. */
void ui_mine_command(void) MINE_BANKED;
void ui_live_return(void) MINE_BANKED;
void ui_refresh_context(void) MINE_BANKED;
uint8_t hours_opening_shortcut(uint8_t key) MINE_BANKED;

#endif
