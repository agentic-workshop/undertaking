#ifndef MINE_ZOOM_PROJECTION_H
#define MINE_ZOOM_PROJECTION_H

#include <stdint.h>

#include "world.h"

enum {
    ZOOM_TILE_PIXELS = 8,
    ZOOM_CELL_TILES = 3,
    ZOOM_CELL_PIXELS = ZOOM_TILE_PIXELS * ZOOM_CELL_TILES,
    ZOOM_FIELD_COLS = 20,
    ZOOM_FIELD_ROWS = 16,
    ZOOM_FIELD_WIDTH = ZOOM_FIELD_COLS * ZOOM_TILE_PIXELS,
    ZOOM_FIELD_HEIGHT = ZOOM_FIELD_ROWS * ZOOM_TILE_PIXELS,
    ZOOM_RING_MASK = 31u,
    ZOOM_DETAIL_MAX_X = WORLD_W * ZOOM_CELL_TILES - ZOOM_FIELD_COLS,
    ZOOM_DETAIL_MAX_Y = WORLD_H * ZOOM_CELL_TILES - ZOOM_FIELD_ROWS
};

typedef struct {
    uint8_t x, y; /* Absolute projected tile origins, not ring slots. */
} ZoomCamera;

typedef struct {
    uint8_t first, count; /* Inclusive first screen column and span length. */
} ZoomSpan;

extern const uint8_t zoom_cell_index[];

/* An ordinary pan may enter cells on both axes without overwriting any
 * physical ring slots used by the currently displayed geographic viewport. */
uint8_t zoom_is_small_pan(const ZoomCamera *prior, const ZoomCamera *next);

/* A 3-tile cell intersects the view even when only its last tile is visible. */
static inline uint8_t zoom_cell_on_axis(uint8_t cell, uint8_t origin, uint8_t extent)
{
    return (uint8_t)(cell * ZOOM_CELL_TILES + (ZOOM_CELL_TILES - 1u) - origin)
        < extent + ZOOM_CELL_TILES - 1u;
}

/* Return only newly exposed terrain, in screen-tile coordinates. This is
 * at most one horizontal span for each row of a rectangular displacement. */
void zoom_entering_span(const ZoomCamera *prior, const ZoomCamera *next,
                       uint8_t screen_row, ZoomSpan *span);

#endif
