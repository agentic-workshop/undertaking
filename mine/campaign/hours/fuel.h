#ifndef HOURS_FUEL_H
#define HOURS_FUEL_H

#include "sim.h"

enum { HH_BUNKER_MAX=48, HH_OPENING_COAL=16 };
enum HoursFuelOrder { HH_FUEL_SMALL, HH_FUEL_LARGE, HH_FUEL_HAND };
#define HH_FUEL_ARG(pit,kind) ((pit)|((kind)<<2))
#define HH_COAL_TIER 0u
#define HH_BID(pit,ceiling) ((pit)|((ceiling)<<2))
enum { HH_BID_RESERVE=12, HH_BID_LOT=4, HH_BID_TRIGGER=2, HH_BID_MAX=4 };

/* Archive and fetch run with the current Realm mapped. The field uses
 * the fixed copies while the lens has control of banked RAM. */
void hours_fuel_init(uint8_t pit) MINE_BANKED;
void hours_fuel_fetch(uint8_t pit) MINE_BANKED;
void hours_fuel_archive(uint8_t pit) MINE_BANKED;
uint8_t hours_fuel_stock(void) MINE_BANKED;
uint8_t hours_fuel_ignite(void) MINE_BANKED;
uint8_t hours_fuel_is_coal(uint8_t x,uint8_t y) MINE_BANKED;
uint8_t hours_fuel_unload(uint8_t amount) MINE_BANKED;

/* Away work uses the same bunker and burn length. Store returns what
 * fits. Remote returns the duration covered, in ticks up to FIELD_TICKS. */
uint8_t hours_fuel_store(uint8_t pit,uint8_t amount) MINE_BANKED;
uint8_t hours_fuel_remote(uint8_t pit,SimState *sim) MINE_BANKED;

uint8_t hours_fuel_order(uint8_t arg) MINE_BANKED;
void hours_page_supply(void) MINE_BANKED;
uint8_t hours_fuel_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_fuel_receipt(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t hours_bid_order(uint8_t arg) MINE_BANKED;
uint8_t hours_bid_review(uint8_t arg) MINE_BANKED;
void hours_bid_receipt(uint8_t arg) MINE_BANKED;
void hours_buy_coal(void) MINE_BANKED;

#endif
