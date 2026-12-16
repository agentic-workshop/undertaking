#ifndef UNDERTAKING_ATLAS_H
#define UNDERTAKING_ATLAS_H
#include "campaign.h"
#ifdef MINE_HOURS
/* 14-row plates leave text rows 10..13 idle. Their bank-one patterns
 * can carry the rare landscape cameos, clear of the clock and seal. */
#define SURVEY_CAMEOS 352u
#endif

/* The four instrument rows below the atlas belong to the House.
 * A nonzero partial flag means that the same lens is still open. */
void atlas_draw(uint8_t partial) MINE_BANKED;
void atlas_point(void) MINE_BANKED;
void atlas_load(uint8_t fold) MINE_BANKED;
void atlas_project(uint8_t tile,uint8_t plate,uint8_t mask) MINE_BANKED;
#endif
