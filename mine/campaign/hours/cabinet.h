#ifndef HOURS_CABINET_H
#define HOURS_CABINET_H

#include "campaign.h"

enum { HOURS_CABINET_TABS=5 };

uint8_t hours_cabinet_chunks(uint8_t tab) MINE_BANKED;
void hours_cabinet_caption(uint8_t y) MINE_BANKED;

#endif
