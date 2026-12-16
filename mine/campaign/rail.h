#ifndef UNDERTAKING_RAIL_H
#define UNDERTAKING_RAIL_H

#include "campaign.h"

/* All addresses except the three trip arguments are station numbers.
 * A pair is the bit number of an unordered connection, or NONE. */
enum { RAIL_PAIRS=190, RAIL_PATH=24 };
typedef struct {
    uint8_t lines, stops, loops, fares;
} Railway;
typedef struct {
    Railway before, after;
    uint8_t distance, works, price, salvage;
    uint8_t old_train, new_train, via, old_orders, new_orders;
#ifdef MINE_HOURS
    uint8_t terminal_discount;
#endif
} RailQuote;

uint8_t rail_pair(uint8_t a,uint8_t b) MINE_BANKED;
uint8_t rail_from(uint8_t pair) MINE_BANKED;
uint8_t rail_to(uint8_t pair) MINE_BANKED;
uint8_t rail_linked(uint8_t a,uint8_t b) MINE_BANKED;
uint8_t rail_connected(uint8_t a,uint8_t b) MINE_BANKED;
uint8_t rail_city(uint8_t station) MINE_BANKED;
uint8_t rail_count(void) MINE_BANKED;
uint8_t rail_income(void) MINE_BANKED;
uint8_t rail_service(uint8_t a,uint8_t b) MINE_BANKED;
uint8_t rail_trip(uint8_t start_hex,uint8_t end_hex,uint8_t road) MINE_BANKED;

/* The estimate and the atlas use identical cells. Both arrays hold
 * RAIL_PATH bytes. Always runs from lower to higher station number. */
uint8_t rail_trace(uint8_t a,uint8_t b,uint8_t *x,uint8_t *y) MINE_BANKED;
uint8_t rail_price(uint8_t a,uint8_t b) MINE_BANKED;
/* Cheapest single new line joining the endpoints' components, or NONE.
 * Ties favour fewer journey legs, then the lower line number. */
uint8_t rail_bridge(uint8_t pair) MINE_BANKED;
/* Write up to STATIONS stops, from rail_from to rail_to, and return the
 * stop count (0 on failure). NONE keeps the paid map. Any valid toggle
 * previews one addition or removal, even away from the endpoints. */
uint8_t rail_route(uint8_t pair,uint8_t toggle,uint8_t *path) MINE_BANKED;
void rail_ledger(Railway *sheet) MINE_BANKED;
uint8_t rail_quote(uint8_t pair,RailQuote *quote) MINE_BANKED;
uint8_t rail_order(uint8_t code,uint8_t pair) MINE_BANKED;
void rail_shift(void) MINE_BANKED;
uint8_t rail_sane(void) MINE_BANKED;

void page_lines(void) MINE_BANKED;
#endif
