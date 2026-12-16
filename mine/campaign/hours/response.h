#ifndef HOURS_RESPONSE_H
#define HOURS_RESPONSE_H

#include "banking.h"
#include <stdint.h>

enum {
    HOURS_RESPONSE_WORK,
    HOURS_RESPONSE_READY,
    HOURS_RESPONSE_FLASH,
    HOURS_RESPONSE_RETURN,
    HOURS_RESPONSE_PHASE = 0x7f,
    HOURS_RESPONSE_LEFT = 0x80
};

#ifdef MINE_BANKED_ROM
/* Read only with the active field mapped. Fresh hits from this tick. */
extern __at (0xdc69) uint8_t response_hits;
#endif

/* Read-only pose for the current field station. */
uint8_t hours_response_pose(uint8_t station) MINE_BANKED;
/* True during the tick on which an actual hand strike hit this creature. */
uint8_t hours_response_hit(uint8_t enemy) MINE_BANKED;
/* The drill stage advances this hand once. Return whether work may proceed. */
uint8_t hours_response_work(uint8_t station) MINE_BANKED;

#endif
