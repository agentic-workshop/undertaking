#ifndef UNDERTAKING_CITYSCAPE_H
#define UNDERTAKING_CITYSCAPE_H

#include <stdint.h>
#include "banking.h"

/* The same 13×11 survey drives the street view and the ownership plan. */
void cityscape_draw(uint8_t partial) MINE_BANKED;
void cityscape_point(void) MINE_BANKED;
void cityscape_load(uint8_t plan) MINE_BANKED;
#ifdef MINE_HOURS
/* Opening map: paint the surveyed cells at Window tile (3,1), with
 * blank gutters and no dial. The caller owns the Window and OAM. */
void cityscape_opening(void) MINE_BANKED;
#endif

/* Publish the 14 rows of staged U.line map data just after VBlank.
 * Each row carries 20 tile indices followed by 20 CGB attributes. */
void map_window_paint(void) MINE_BANKED;

#endif
