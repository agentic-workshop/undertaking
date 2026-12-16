#ifndef MINE_TITLE_H
#define MINE_TITLE_H

#include <stdint.h>
#include "banking.h"

void title_render(uint8_t new_screen) MINE_BANKED;
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
void title_acknowledge(void) MINE_BANKED;
#endif

#endif
