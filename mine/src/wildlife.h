#ifndef MINE_WILDLIFE_H
#define MINE_WILDLIFE_H

#include "sim.h"

typedef struct {
    int16_t x, y;
    uint8_t tile, attrs, active;
} WildlifeSprite;

typedef struct {
    WildlifeSprite bird, bat;
} WildlifeSprites;

/* The positions are top-left world pixels. Only visible sprites are active.
 * Advance frame with unpaused shift time, including between simulation ticks. */
void wildlife_update(const SimState *sim, uint16_t frame, uint8_t scroll,
                     WildlifeSprites *out) MINE_BANKED;

#endif
