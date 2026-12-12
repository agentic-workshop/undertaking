#include "zoom_controls.h"

#include "fsm.h"
#include "ui.h"
#include "world.h"

#ifdef MINE_CAMPAIGN
#include "controls.h"
#include "hal.h"

uint8_t lens_buttons(uint8_t pad,uint8_t previous) MINE_BANKED
{
    uint8_t held = previous & LENS_KEYS;
    uint8_t face = pad & LENS_KEYS;
    /* Treat a chord as held until both contacts clear. A delayed
     * second finger after a committed single press must not also act. */
    if (held == LENS_KEYS || (held && face == LENS_KEYS))
        return (pad & (uint8_t)~LENS_KEYS) | held;
    if (held || face == LENS_KEYS) return pad;
    /* One button alone. Sample immediately for an edge seen late during
     * a redraw, then allow two LCD frames of physical switch skew. */
    for (uint8_t n=0;;++n) {
        uint8_t live=hal_pad() & LENS_KEYS;
        if (live == LENS_KEYS) return pad | LENS_KEYS;
        if (!(live & face) || n == LENS_GRACE_FRAMES) return pad;
        hal_vsync();
    }
}
#endif

#define DETAIL_TILES 3u
#define DETAIL_X_MAX (WORLD_W * DETAIL_TILES - WORLD_W)
#define DETAIL_Y_MAX (WORLD_H * DETAIL_TILES - UI_VIEW_ROWS)
#define OVERVIEW_Y_MAX (WORLD_H - UI_VIEW_ROWS)

MineZoomRequest mine_zoom_request;
uint8_t mine_zoom_state;
uint8_t mine_zoom_failure;
uint8_t mine_zoom_switching;
static uint8_t last_overview_row;

static void record(uint8_t event)
{
    mine_zoom_state = mine_fsm_next(MINE_FSM_ZOOM, mine_zoom_state, event);
}

static void request(uint8_t scale, uint8_t x_tiles, uint8_t y_tiles)
{
    mine_zoom_request.scale = scale;
    mine_zoom_request.x_tiles = x_tiles;
    mine_zoom_request.y_tiles = y_tiles;
    if (++mine_zoom_request.serial == 0u) ++mine_zoom_request.serial;
}

static uint8_t refocus(uint8_t cell, uint8_t extent, uint8_t maximum)
{
#ifdef MINE_CAMPAIGN
    /* From the yard, frame the whole winding wheel and the hill line.
     * The cage remains visible. Deeper targets still centre on the face. */
    if (extent==UI_VIEW_ROWS && cell<=WORLD_SURFACE_Y) return 0;
#endif
    /* Choose the smaller origin when the exact centre is half a tile. */
    int16_t start = (int16_t)cell * 3 + 1 - extent / 2;
    if (start < 0) return 0;
    if (start > maximum) return maximum;
    return (uint8_t)start;
}

static uint8_t follow_axis(uint8_t cell, uint8_t origin, uint8_t extent)
{
    uint8_t start = cell * DETAIL_TILES;
    uint8_t end = start + DETAIL_TILES;

    if (start < origin) return start;
    if (end > origin + extent) return end - extent;
    return origin;
}

void zoom_title(void) MINE_BANKED
{
    mine_zoom_state = mine_fsm_initial(MINE_FSM_ZOOM);
    mine_zoom_request.scale = MINE_ZOOM_1X;
    mine_zoom_request.x_tiles = 0;
    mine_zoom_request.y_tiles = 0;
    mine_zoom_request.serial = 0;
    mine_zoom_failure = MINE_ZOOM_FAILURE_NONE;
    mine_zoom_switching = 0;
    last_overview_row = 0;
}

void zoom_reset(void) MINE_BANKED
{
    record(MINE_ZOOM_RESET);
    request(MINE_ZOOM_1X, 0, 0);
    mine_zoom_failure = MINE_ZOOM_FAILURE_NONE;
    mine_zoom_switching = 0;
    last_overview_row = 0;
}

uint8_t zoom_overview_row(uint8_t y, uint8_t preferred) MINE_BANKED
{
    if (preferred > OVERVIEW_Y_MAX) preferred = OVERVIEW_Y_MAX;
    if (y < preferred) return y;
    if (y - preferred >= UI_VIEW_ROWS) return y + 1u - UI_VIEW_ROWS;
    return preferred;
}

void zoom_reject(void) MINE_BANKED
{
    record(MINE_ZOOM_REJECT);
}

uint8_t zoom_request_scale(uint8_t scale, uint8_t x, uint8_t y) MINE_BANKED
{
    if (scale == mine_zoom_request.scale || mine_zoom_state == MINE_ZOOM_PENDING_FALLBACK ||
        (scale != MINE_ZOOM_1X && scale != MINE_ZOOM_3X)) {
        zoom_reject();
        return 0;
    }
    if (scale == MINE_ZOOM_3X) {
        record(MINE_ZOOM_REQUEST_DETAIL);
        request(scale, refocus(x, WORLD_W, DETAIL_X_MAX), refocus(y, UI_VIEW_ROWS, DETAIL_Y_MAX));
    } else {
        record(MINE_ZOOM_REQUEST_OVERVIEW);
        request(scale, 0, zoom_overview_row(y, last_overview_row));
    }
    mine_zoom_failure = MINE_ZOOM_FAILURE_NONE;
    mine_zoom_switching = 1;
    return 1;
}

static void pan(uint8_t x, uint8_t y)
{
    if (x != mine_zoom_request.x_tiles) {
        record(y == mine_zoom_request.y_tiles ? MINE_ZOOM_PAN_X : MINE_ZOOM_PAN_XY);
    } else if (y != mine_zoom_request.y_tiles) {
        record(MINE_ZOOM_PAN_Y);
    } else {
        return;
    }
    request(mine_zoom_request.scale, x, y);
}

void zoom_follow(uint8_t x, uint8_t y, uint8_t overview_row) MINE_BANKED
{
    if (mine_zoom_request.scale == MINE_ZOOM_3X) {
        pan(follow_axis(x, mine_zoom_request.x_tiles, WORLD_W),
            follow_axis(y, mine_zoom_request.y_tiles, UI_VIEW_ROWS));
    } else {
        pan(0, overview_row);
    }
}

void zoom_focus_surface(uint8_t x, uint8_t y) MINE_BANKED
{
    last_overview_row = 0;
    if (mine_zoom_request.scale == MINE_ZOOM_3X) {
        pan(refocus(x, WORLD_W, DETAIL_X_MAX), refocus(y, UI_VIEW_ROWS, DETAIL_Y_MAX));
    } else {
        pan(0, 0);
    }
}

uint8_t zoom_fallback(uint8_t reason, uint8_t y) MINE_BANKED
{
    if (!reason || mine_zoom_request.scale != MINE_ZOOM_3X) return 0;
    record(MINE_ZOOM_FALLBACK);
    request(MINE_ZOOM_1X, 0, zoom_overview_row(y, last_overview_row));
    mine_zoom_failure = reason;
    mine_zoom_switching = 1;
    return 1;
}

void zoom_present(uint8_t serial) MINE_BANKED
{
    if (!serial || serial != mine_zoom_request.serial ||
        mine_zoom_state == MINE_ZOOM_OVERVIEW || mine_zoom_state == MINE_ZOOM_DETAIL) return;
    record(MINE_ZOOM_PRESENT);
    if (mine_zoom_request.scale == MINE_ZOOM_1X) last_overview_row = mine_zoom_request.y_tiles;
    mine_zoom_switching = 0;
}
