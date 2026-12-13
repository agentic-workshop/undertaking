#ifndef UNDERTAKING_ATLAS_H
#define UNDERTAKING_ATLAS_H
#include "campaign.h"

/* The four instrument rows below the atlas belong to the House.
 * A nonzero partial flag means that the same lens is still open. */
void atlas_draw(uint8_t partial) MINE_BANKED;
void atlas_point(void) MINE_BANKED;
void atlas_load(uint8_t fold) MINE_BANKED;
void atlas_project(uint8_t tile,uint8_t plate,uint8_t mask) MINE_BANKED;
#endif
