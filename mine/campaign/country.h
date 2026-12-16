#ifndef UNDERTAKING_COUNTRY_H
#define UNDERTAKING_COUNTRY_H
#include "campaign.h"

/* The same survey order files an open report (0) or accepts the local
 * private offer (1). A failed order leaves both available. */
uint8_t country_search(uint8_t offer) MINE_BANKED;
void country_label(uint8_t y,uint8_t hex) MINE_BANKED;
void country_page(void) MINE_BANKED;
void country_news(void) MINE_BANKED;
#ifdef MINE_HOURS
void country_review(void) MINE_BANKED;
#endif

#endif
