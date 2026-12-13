#ifndef UNDERTAKING_REACH_H
#define UNDERTAKING_REACH_H

#include "campaign.h"

enum ReachTerrain { MOOR, WOOD, CRAG, RIVER, ASHFIELD, FEN, HAMLET, RIFT };
uint8_t reach_x(uint8_t hex) MINE_BANKED;
uint8_t reach_y(uint8_t hex) MINE_BANKED;
uint8_t reach_cell(uint8_t x,uint8_t y) MINE_BANKED;
uint8_t reach_hex(uint8_t station) MINE_BANKED;
uint8_t reach_node(uint8_t hex) MINE_BANKED;
uint8_t reach_terrain(uint8_t hex) MINE_BANKED;
uint8_t reach_seen(uint8_t hex) MINE_BANKED;
uint8_t reach_charter(uint8_t station) MINE_BANKED;
void reach_name(uint8_t row,uint8_t station) MINE_BANKED;
uint8_t reach_running(uint8_t station) MINE_BANKED;
uint8_t reach_frequency(uint8_t station) MINE_BANKED;
uint8_t reach_price(uint8_t station) MINE_BANKED;
uint8_t reach_sample(uint8_t hex) MINE_BANKED;
uint8_t reach_wage(uint8_t hex) MINE_BANKED;
uint8_t reach_value(uint8_t station) MINE_BANKED;
uint8_t reach_sane(void) MINE_BANKED;
uint8_t reach_order(uint8_t code,uint8_t arg) MINE_BANKED;
void reach_shift(void) MINE_BANKED;
void page_range(void) MINE_BANKED;
void reach_sign(uint8_t row,uint8_t hex) MINE_BANKED;
void reach_receipt(void) MINE_BANKED;

#endif
