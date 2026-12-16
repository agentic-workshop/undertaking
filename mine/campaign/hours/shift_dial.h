#ifndef HOURS_SHIFT_DIAL_H
#define HOURS_SHIFT_DIAL_H

#include <stdint.h>
#include "banking.h"

/* A pending bell carries the new numeral (1..99), or the full drum marker.
 * Keep the complete face until the next live tick, including during Pause. */
enum { SHIFT_DIAL_FULL_DRUM=127u, SHIFT_DIAL_CLEAR=128u,
       SHIFT_DIAL_COMPLETE=132u };
extern uint8_t shift_dial_dirty;
void shift_dial_pit_restore(void) MINE_BANKED;
void shift_dial_pit_update(uint8_t dirty) MINE_BANKED;

/* Signed Window patterns in bank one. The facing page uses 87..95
 * for the transition stamp. The last eight type rows start at 96. */
enum { DIAL_TILE=78, DIAL_COLUMN=17, DIAL_MAP=1, DIAL_CURTAIN=2 };
void shift_dial_book(uint8_t flags) MINE_BANKED;
void shift_dial_map(uint8_t column) MINE_BANKED;
void station_street(void) MINE_BANKED;
void station_post(void) MINE_BANKED;

#endif
