#ifndef HOURS_MARKET_H
#define HOURS_MARKET_H
#include "campaign.h"

typedef struct {
    uint16_t total;
    uint8_t first, last, filled;
} HoursLot;

uint8_t hours_market_ask(uint8_t ware) MINE_BANKED;
uint8_t hours_market_bid(uint8_t ware) MINE_BANKED;
uint8_t hours_market_resale_ceiling(uint8_t ware) MINE_BANKED;
void hours_market_refresh(void) MINE_BANKED;
void hours_market_reprice(uint8_t ware) MINE_BANKED;
void hours_market_depth(uint8_t ware,uint8_t buy,uint8_t cap,uint16_t funds,HoursLot *lot) MINE_BANKED;
uint8_t hours_lot_quote(uint8_t code,uint8_t ware,uint8_t count,HoursLot *lot) MINE_BANKED;
#endif
