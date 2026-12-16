#ifndef UNDERTAKING_MENU_SPEECH_H
#define UNDERTAKING_MENU_SPEECH_H

#include <stdint.h>
#include "banking.h"

/* Append speech after the field stages gameplay objects. Scale zero clears
 * the overlay. The camera origin is measured in eight-pixel tiles. */
void speech_draw(uint8_t scale, uint8_t camera_x, uint8_t camera_y) MINE_BANKED;
void speech_ambient(void) MINE_BANKED;
extern __at (0xdca0) uint8_t speech_shown;
void speech_reset(void) MINE_BANKED;

#endif
