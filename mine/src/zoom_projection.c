#include "zoom_projection.h"

uint8_t zoom_is_small_pan(const ZoomCamera *prior, const ZoomCamera *next)
{
    return (uint8_t)(next->x + ZOOM_CELL_TILES - prior->x) <= 2u * ZOOM_CELL_TILES &&
           (uint8_t)(next->y + ZOOM_CELL_TILES - prior->y) <= 2u * ZOOM_CELL_TILES;
}

void zoom_entering_span(const ZoomCamera *prior, const ZoomCamera *next,
                       uint8_t screen_row, ZoomSpan *span)
{
    uint8_t world_y = next->y + screen_row;
    span->first = 0u;
    span->count = ZOOM_FIELD_COLS;

    if ((uint8_t)(world_y - prior->y) >= ZOOM_FIELD_ROWS ||
        next->x >= prior->x + ZOOM_FIELD_COLS ||
        prior->x >= next->x + ZOOM_FIELD_COLS) return;

    if (next->x < prior->x) {
        span->count = prior->x - next->x;
    } else {
        span->count = next->x - prior->x;
        span->first = ZOOM_FIELD_COLS - span->count;
    }
}
