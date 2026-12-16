#ifndef HOURS_MENU_WARNING_H
#define HOURS_MENU_WARNING_H

#include <stdint.h>
#include "banking.h"

enum { PIT_WARNING_NONE, PIT_WARNING_CANCEL, PIT_WARNING_SPEND };
enum { PIT_ORDER_CREDIT=1u, PIT_ORDER_DRUM=2u, PIT_ORDER_DENIED=4u };

uint8_t pit_warning_needed(uint8_t cost) MINE_BANKED;
void pit_warning_line(char *text, uint8_t row, uint8_t cost) MINE_BANKED;
void pit_order_cash_line(char *text, uint8_t cost, uint8_t flags) MINE_BANKED;

#endif
