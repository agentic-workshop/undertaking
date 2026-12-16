#ifndef HOURS_MACHINERY_H
#define HOURS_MACHINERY_H

#include "sim.h"
#include "zoom_assets.h"
#include "zoom_render.h"

/* Logical role attributes. The resolver emits only palette, bank and flip. */
enum {
    HOURS_CREW_INLAY = 0x10u,
    HOURS_SPECIAL_CARGO = 0x08u,
    HOURS_FREIGHT_INLAY = 0xc0u,
    HOURS_MACHINE_INLAY = HOURS_CREW_INLAY | HOURS_FREIGHT_INLAY,
    /* Freight never uses the special bit together with grade three. */
    HOURS_PLANT_INLAY = HOURS_SPECIAL_CARGO | HOURS_FREIGHT_INLAY,
    HOURS_PLANT_SIGNAL_MASK = 7u
};

enum {
    HOURS_PLANT_LIFT = SIM_MACHINE_CAPACITY,
    HOURS_PLANT_CART = HOURS_PLANT_LIFT + 1u,
    HOURS_PLANT_FRESH = 0x80u
};

/* Current field contacts. Aging a strike clears its fresh bit. */
extern uint8_t hours_plant_strikes[SIM_ENEMY_CAPACITY];

void hours_plant_reset(void) MINE_BANKED;
void hours_plant_age(void) MINE_BANKED;
void hours_plant_remove(uint8_t slot) MINE_BANKED;
void hours_plant_repaired(uint8_t target) MINE_BANKED;
void hours_plant_strike(uint8_t attacker, uint8_t target) MINE_BANKED;
uint8_t hours_plant_impact(uint8_t attacker) MINE_BANKED;
/* Overview OBJ attributes in the high byte, signed BG/OBJ tile ID in the low byte. */
uint16_t hours_freight_ink(uint8_t target) MINE_BANKED;

void hours_machine_load(void) MINE_BANKED;
uint16_t hours_machine_rows(uint8_t scroll) MINE_BANKED;
void hours_machine_overview(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;
uint8_t hours_machine_detail_rows(uint8_t first_y) MINE_BANKED;
void hours_machine_detail(ZoomMapRoles *row) MINE_BANKED;
void hours_machine_patterns(uint8_t tile, uint8_t *base_attr, uint8_t sub_y,
                            ZoomTile *patterns) MINE_BANKED;

#endif
