#ifndef MINE_ZOOM_CONTROLS_H
#define MINE_ZOOM_CONTROLS_H

#include <stdint.h>

#include "banking.h"

enum {
    MINE_ZOOM_OFFSCREEN = 0u,
    MINE_ZOOM_1X = 1u,
    MINE_ZOOM_3X = 3u
};

enum {
    MINE_ZOOM_FAILURE_NONE = 0u,
    MINE_ZOOM_FAILURE_STREAM = 1u,
    MINE_ZOOM_FAILURE_TIMEOUT = 2u
};

enum { MINE_ZOOM_TELEMETRY_VERSION = 1u };

enum {
    MINE_ZOOM_READ_VERSION,
    MINE_ZOOM_READ_SCALE,
    MINE_ZOOM_READ_CAMERA_X,       /* little-endian absolute pixels */
    MINE_ZOOM_READ_CAMERA_Y = MINE_ZOOM_READ_CAMERA_X + 2u,
    MINE_ZOOM_READ_SCX = MINE_ZOOM_READ_CAMERA_Y + 2u,
    MINE_ZOOM_READ_SCY,
    MINE_ZOOM_READ_CURSOR_X,
    MINE_ZOOM_READ_CURSOR_Y,
    MINE_ZOOM_READ_HUD_Y,
    MINE_ZOOM_READ_PANEL,
    MINE_ZOOM_READ_TICK,           /* little-endian simulation tick */
    MINE_ZOOM_READ_GENERATION = MINE_ZOOM_READ_TICK + 2u,
    MINE_ZOOM_READ_FAILURE,
    MINE_ZOOM_READ_STATE,
    MINE_ZOOM_READ_SIZE
};

typedef struct {
    uint8_t scale, x_tiles, y_tiles, serial;
} MineZoomRequest;

/* Serial zero denotes an offscreen or transitional display in the HAL. */
extern MineZoomRequest mine_zoom_request;
extern uint8_t mine_zoom_state;
extern uint8_t mine_zoom_failure;
extern uint8_t mine_zoom_switching;

/* Read as one frame only while mine_frame_settled is set. */
extern volatile uint8_t mine_zoom_telemetry[MINE_ZOOM_READ_SIZE];

void zoom_title(void) MINE_BANKED;
void zoom_reset(void) MINE_BANKED;
uint8_t zoom_overview_row(uint8_t y, uint8_t preferred) MINE_BANKED;
uint8_t zoom_request_scale(uint8_t scale, uint8_t x, uint8_t y) MINE_BANKED;
void zoom_follow(uint8_t x, uint8_t y, uint8_t overview_row) MINE_BANKED;
void zoom_focus_surface(uint8_t x, uint8_t y) MINE_BANKED;
uint8_t zoom_fallback(uint8_t reason, uint8_t y) MINE_BANKED;
void zoom_present(uint8_t serial) MINE_BANKED;
void zoom_reject(void) MINE_BANKED;

#endif
