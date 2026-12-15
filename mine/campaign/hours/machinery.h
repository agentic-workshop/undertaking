#ifndef HOURS_MACHINERY_H
#define HOURS_MACHINERY_H

#include "zoom_assets.h"
#include "zoom_render.h"

/* Logical role attributes. The resolver emits only palette, bank and flip. */
enum {
    HOURS_CREW_INLAY = 0x10u,
    HOURS_SPECIAL_CARGO = 0x08u,
    HOURS_FREIGHT_INLAY = 0xc0u,
    HOURS_MACHINE_INLAY = HOURS_CREW_INLAY | HOURS_FREIGHT_INLAY
};

void hours_machine_load(void) MINE_BANKED;
uint16_t hours_machine_rows(uint8_t scroll) MINE_BANKED;
void hours_machine_overview(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;
uint8_t hours_machine_detail_rows(uint8_t first_y) MINE_BANKED;
void hours_machine_detail(ZoomMapRoles *row) MINE_BANKED;
void hours_machine_patterns(uint8_t tile, uint8_t attr, uint8_t sub_y,
                            ZoomTile *patterns) MINE_BANKED;

#endif
