#ifndef MINE_HOURS_GIANTS_H
#define MINE_HOURS_GIANTS_H

#include "sim.h"
#include "zoom_assets.h"

#ifdef MINE_HOURS
void hours_overview_actor_load(void) MINE_BANKED;
uint8_t hours_overview_objects(const SimState *s) MINE_BANKED;
void hours_detail_beast(const SimState *s, uint8_t slot, uint8_t crowded) MINE_BANKED;

/* Implemented by the field renderers. A request reserves the complete
 * visible body or leaves the previous OAM reservations intact. */
uint8_t hours_overview_stamp(int16_t x, int16_t y, const uint8_t *tiles,
                             const uint8_t *attrs, uint8_t count) MINE_BANKED;
uint8_t zoom_sprite_add_wide(int16_t x, int16_t y, uint8_t art,
                             const ZoomObjPiece *pieces, uint8_t count, uint8_t attr,
                             uint8_t width, uint8_t height) MINE_BANKED;
#endif
#endif
