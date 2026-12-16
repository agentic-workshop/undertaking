#ifndef MINE_HAL_H
#define MINE_HAL_H
#include <stdint.h>

void hal_boot(void);
/* Blank the display at VBlank and return whether it was enabled. */
uint8_t hal_suspend(void);
void hal_enable(void);
void hal_show_objects(uint8_t visible);
uint8_t hal_running(void);
void hal_vsync(void);
uint8_t hal_pad(void);
#if defined(MINE_HOURS) && !defined(MINE_HOST)
/* Watch held directions through a 1x field update. Consume and stop before polling. */
void hal_watch_overview_hold(uint8_t pad);
uint8_t hal_overview_hold_mask(void);
#endif
void hal_load_bg(uint8_t count, const uint8_t *data);
void hal_extra_bg(uint8_t first, uint8_t count, const uint8_t *data);
enum { HAL_SKY_BANDS = 10u, HAL_SKY_BAND_HEIGHT = 4u };
void hal_sky_frame(const uint16_t *palette, const uint16_t *ramp);
void hal_sky_palette(const uint16_t *colors);
void hal_sky_disable(void);
void hal_extra_obj(uint8_t first, uint8_t count, const uint8_t *data);
void hal_obj_palette(uint8_t index, const uint16_t *colors);
void hal_panel_tiles(uint8_t first, uint8_t count, const uint8_t *data);
void hal_panel_text_tiles(uint8_t first, uint8_t count, const uint8_t *data);
void hal_load_obj(uint8_t count, const uint8_t *data);
void hal_bg_palettes(uint8_t count, const uint16_t *colors);
void hal_obj_palettes(uint8_t count, const uint16_t *colors);
void hal_bg_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs);
/* Queue one of eight wrapping panel rows in screen order. Zoom rows must have
 * a measured scanline deadline and use the final camera's ring positions. */
void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                   const uint8_t *attrs);
/* The Hours dial consumes the first three window rows before the meters. */
#if defined(MINE_HOURS) && !defined(MINE_HOST)
enum {
    HAL_PIT_HUD_MAP_ROW = 3u,
    HAL_PIT_METER_ROWS = 4u,
    HAL_PIT_DETAIL_HUD_MAP_ROW = HAL_PIT_HUD_MAP_ROW + HAL_PIT_METER_ROWS,
    HAL_PIT_SHUTTER_MAP_ROW = HAL_PIT_DETAIL_HUD_MAP_ROW + 2u
};
#else
enum { HAL_PIT_HUD_MAP_ROW = 0u, HAL_PIT_SHUTTER_MAP_ROW = 2u };
#endif
/* A null pointer leaves that window plane intact. */
void hal_window_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs);
void hal_bg_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr);
/* Retain the last presented OAM until the next viewport is published. */
void hal_hold_sprites(void);
void hal_sprites(const uint8_t *native_objects, uint8_t count, uint8_t prior_count);
void hal_hide_sprite(uint8_t index);
void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr);
enum { LEGACY_VIEW, ZOOM_VIEW, ZOOM_OVERVIEW, ZOOM_TRANSITION };
void hal_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase);
/* $9800 ring writes. A span may wrap at the right edge. Write synchronously
 * only outside the displayed field or while the transition map is selected. */
void hal_zoom_bg_span(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                      const uint8_t *attrs);
/* Reload explicit CGB pattern banks only while their affected slots are hidden. */
void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data);
void hal_zoom_obj_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data);
enum { HAL_ZOOM_OVERLAP_MAX = 24u };
/* Visible changes are all-or-nothing per call and copied to fixed WRAM.
 * Submit one complete view at a time, then wait for its VBlank serial. */
uint8_t hal_zoom_queue_span(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                           const uint8_t *attrs);
uint8_t hal_zoom_queue_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr);
/* Overlay retained relief rows from top to bottom in an ordinary panel-free pan.
 * Keep both source spans intact until the camera latch. */
uint8_t hal_zoom_stage_relief(uint8_t x, uint8_t y, uint8_t count,
                              const uint8_t *tiles, const uint8_t *attrs);
void hal_zoom_discard(void);
/* Visible terrain changes use the overlap queue. */
void hal_zoom_view(uint8_t scroll_x_px, uint8_t scroll_y_px, uint8_t window_y,
                   uint8_t panel_phase, uint8_t display_serial);
/* Preview the direction of a pending pan at the current field scroll. */
void hal_zoom_pan_intent(uint8_t old_x, uint8_t old_y, int8_t dx, int8_t dy);
void hal_zoom_overview_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase,
                            uint8_t display_serial);
/* Prepare the unused $9C00 window rows after leaving the title or book. */
void hal_zoom_prepare_transition(void);
/* Present the blank field and fixed HUD at VBlank, with objects hidden. */
void hal_zoom_transition(void);
extern volatile uint8_t mine_window_y;
extern volatile uint8_t mine_panel_phase;
extern volatile uint8_t mine_panel_rows_pending;
extern volatile uint8_t mine_view_scroll;
extern volatile uint8_t mine_view_serial;
extern volatile uint8_t mine_view_pending;
#endif
