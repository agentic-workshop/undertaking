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
/* Queue one of eight panel rows for the next VBlank view. */
void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                   const uint8_t *attrs);
/* A null pointer leaves that window plane intact. */
void hal_window_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs);
void hal_bg_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr);
/* Retain the last presented OAM until the next viewport is published. */
void hal_hold_sprites(void);
void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr);
void hal_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase);
extern volatile uint8_t mine_window_y;
extern volatile uint8_t mine_panel_phase;
extern volatile uint8_t mine_panel_rows_pending;
extern volatile uint8_t mine_view_scroll;
#endif
