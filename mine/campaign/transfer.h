#ifndef UNDERTAKING_TRANSFER_H
#define UNDERTAKING_TRANSFER_H
#include <stdint.h>
#include "banking.h"

/* Present an acknowledgement during work that outlasts a frame. */
enum Passage { BY_RAIL=1, TO_FILE, FROM_FILE, BY_ROAD };
#ifdef MINE_BANKED_ROM
void passage_start(uint8_t type) MINE_BANKED;
void passage_picture(uint8_t type) MINE_BANKED;
void passage_end(void) MINE_BANKED;
void passage_lens(void) MINE_BANKED;
#else
#define passage_start(type) ((void)(type))
#endif
#endif
