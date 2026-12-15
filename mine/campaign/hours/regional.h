#ifndef HOURS_REGIONAL_H
#define HOURS_REGIONAL_H

#include "campaign.h"

enum { HOURS_PORT_LOT=2, HOURS_PORT_DEMAND=4 };
enum HoursFrontage { HR_IDLE, HR_WORKING, HR_TARGETED };

/* The destination is part of the signed order. The next book cannot
 * honour a signature carried from a different stop. */
#define HOURS_PORT_ARG(ward,relay,station) (((station)-PLACES)*8u+((relay) ? 4u : 0u)+(ward))

typedef struct {
    uint16_t gross;
    uint8_t result, station, good, left, linked, fee;
    uint8_t charter, logistics, batch, frontage, crane;
    uint8_t standing, after, favour, demand;
} HoursPortQuote;

void hours_region_quote(uint8_t ward,uint8_t relay,HoursPortQuote *q) MINE_BANKED;
uint8_t hours_freight_demand(uint8_t ware) MINE_BANKED;
void hours_freight_signal(uint8_t ware,uint8_t demand) MINE_BANKED;
void hours_workshop_dispatch(uint8_t ward) MINE_BANKED;
void hours_region_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_region_receipt(uint8_t arg) MINE_BANKED;

#endif
