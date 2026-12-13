#ifndef UNDERTAKING_TENDERS_H
#define UNDERTAKING_TENDERS_H

#include "campaign.h"

/* Both rewards are totals at today's ask. The next book (ahead=1)
 * previews its destination and line, with WAIT_DUE until the bell. */
typedef struct {
    uint8_t ward, good, station, train, service, charter, done, left;
    uint8_t price, fee, support, cash_result, support_result;
    uint8_t distant, sway, fault;
} Tender;

void tender_quote(uint8_t ward,uint8_t ahead,Tender *q) MINE_BANKED;
uint8_t tender_order(uint8_t code,uint8_t ward) MINE_BANKED;
void tender_bell(void) MINE_BANKED;

#endif
