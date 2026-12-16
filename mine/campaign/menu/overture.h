#ifndef UNDERTAKING_OVERTURE_H
#define UNDERTAKING_OVERTURE_H
#include "house.h"

void house_ink(uint8_t row) MINE_BANKED;
void house_button_price(const char *label, const char *value, uint8_t selected) MINE_BANKED;
void overture_dialogue(void) MINE_BANKED;
void overture_town(void) MINE_BANKED;
void overture_place(void) MINE_BANKED;
void overture_repaint(uint8_t previous) MINE_BANKED;

#endif
