#include "zoom_projection.h"

uint8_t zoom_is_small_pan(const ZoomCamera *prior, const ZoomCamera *next)
{
    return (uint8_t)(next->x + ZOOM_CELL_TILES - prior->x) <= 2u * ZOOM_CELL_TILES &&
           (uint8_t)(next->y + ZOOM_CELL_TILES - prior->y) <= 2u * ZOOM_CELL_TILES;
}

#ifndef MINE_BANKED_ROM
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
#endif

/* Avoid a software divide for each entering span on SM83. */
const uint8_t zoom_cell_index[] = {
    0u, 0u, 0u, 1u, 1u, 1u, 2u, 2u, 2u, 3u, 3u, 3u, 4u, 4u, 4u, 5u, 5u, 5u,
    6u, 6u, 6u, 7u, 7u, 7u, 8u, 8u, 8u, 9u, 9u, 9u, 10u, 10u, 10u, 11u, 11u, 11u,
    12u, 12u, 12u, 13u, 13u, 13u, 14u, 14u, 14u, 15u, 15u, 15u, 16u, 16u, 16u, 17u, 17u, 17u,
    18u, 18u, 18u, 19u, 19u, 19u, 20u, 20u, 20u, 21u, 21u, 21u, 22u, 22u, 22u, 23u, 23u, 23u,
    24u, 24u, 24u, 25u, 25u, 25u, 26u, 26u, 26u, 27u, 27u, 27u, 28u, 28u, 28u, 29u, 29u, 29u,
    30u, 30u, 30u, 31u, 31u, 31u, 32u, 32u, 32u, 33u, 33u, 33u, 34u, 34u, 34u, 35u, 35u, 35u,
    36u, 36u, 36u, 37u, 37u, 37u, 38u, 38u, 38u, 39u, 39u, 39u, 40u, 40u, 40u, 41u, 41u, 41u,
    42u, 42u, 42u, 43u, 43u, 43u, 44u, 44u, 44u, 45u, 45u, 45u, 46u, 46u, 46u, 47u, 47u, 47u,
    48u, 48u, 48u, 49u, 49u, 49u, 50u, 50u, 50u, 51u, 51u, 51u, 52u, 52u, 52u, 53u, 53u, 53u,
    54u, 54u, 54u, 55u, 55u, 55u, 56u, 56u, 56u, 57u, 57u, 57u, 58u, 58u, 58u, 59u, 59u, 59u,
    60u, 60u, 60u, 61u, 61u, 61u, 62u, 62u, 62u, 63u, 63u, 63u
};
typedef char CellIndexCoversWorld[sizeof zoom_cell_index == WORLD_H * ZOOM_CELL_TILES ? 1 : -1];
