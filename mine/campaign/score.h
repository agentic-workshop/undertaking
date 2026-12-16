#ifndef UNDERTAKING_SCORE_H
#define UNDERTAKING_SCORE_H
#include <stdint.h>
#include "banking.h"

void score_title(uint8_t moved) MINE_BANKED;
void score_opening(void) MINE_BANKED;
void score_field(void) MINE_BANKED;
#ifdef MINE_HOURS
void score_shift(void) MINE_BANKED;
#endif
#endif
