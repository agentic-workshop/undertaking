#ifndef HOURS_APPEALS_H
#define HOURS_APPEALS_H

#include "campaign.h"

enum { HOURS_APPEALS=8 };

uint8_t hours_appeal_chunks(uint8_t ref,uint8_t tab) MINE_BANKED;
void hours_page_appeal(void) MINE_BANKED;
uint8_t hours_appeal_review(uint8_t arg) MINE_BANKED;
void hours_appeal_receipt(uint8_t arg) MINE_BANKED;
uint8_t hours_appeal_order(uint8_t arg) MINE_BANKED;
uint8_t hours_appeals_sane(void) MINE_BANKED;
uint8_t hours_appeal_for(uint8_t parent) MINE_BANKED;

#endif
