#include "hal.h"
#include "art_assets.h"
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>

enum { PANEL_ROWS = 8, PANEL_COLUMNS = 18 };
typedef struct {
    uint8_t x, y, count;
    uint8_t tiles[PANEL_COLUMNS], attrs[PANEL_COLUMNS];
} PanelRow;

static volatile uint8_t next_scroll_row, next_panel_phase;
static PanelRow panel_rows[PANEL_ROWS];
static uint8_t staged_panel_rows;
static volatile uint8_t queued_panel_rows;
volatile uint8_t mine_window_y;
volatile uint8_t mine_panel_phase;
volatile uint8_t mine_view_scroll;

static void present_view(void) {
    uint8_t i, bank = VBK_REG;
    for (i = 0; i < queued_panel_rows; ++i) {
        const PanelRow *row = &panel_rows[i];
        hal_bg_row(row->x, row->y, row->count, row->tiles, row->attrs);
    }
    VBK_REG = bank;
    queued_panel_rows = 0;
    move_bkg(0, next_scroll_row * 8u);
    move_win(7, mine_window_y);
    mine_view_scroll = next_scroll_row;
    mine_panel_phase = next_panel_phase;
}

void hal_boot(void) {
    cpu_fast();
    DISPLAY_OFF;
    staged_panel_rows = queued_panel_rows = 0;
    /* Window on map 9C00, BG on 9800, signed BG tiles and 8x8 objects. */
    LCDC_REG = 0x63u;
    VBK_REG = 0;
    CRITICAL {
        add_VBL(present_view);
    }
}

void hal_enable(void) { DISPLAY_ON; }
void hal_vsync(void) { vsync(); }
uint8_t hal_pad(void) { return joypad(); }

uint8_t hal_running(void) {
#ifdef MINE_HOST
    extern uint8_t mine_host_running(void);
    return mine_host_running();
#else
    return 1u;
#endif
}

void hal_load_bg(uint8_t count, const uint8_t *data) { set_bkg_data(0, count, data); }
void hal_extra_bg(uint8_t first, uint8_t count, const uint8_t *data) { set_bkg_data(first, count, data); }
void hal_sky_palette(const uint16_t *colors) { set_bkg_palette(ART_P_VIOLET, 1u, colors); }
void hal_panel_tiles(uint8_t first, uint8_t count, const uint8_t *data) {
    VBK_REG = 1;
    set_bkg_data(first, count, data);
    VBK_REG = 0;
}
void hal_panel_text_tiles(uint8_t first, uint8_t count, const uint8_t *data) {
    VBK_REG = 1;
    set_bkg_1bpp_data(first, count, data);
    VBK_REG = 0;
}
void hal_load_obj(uint8_t count, const uint8_t *data) { set_sprite_data(0, count, data); }
void hal_bg_palettes(uint8_t count, const uint16_t *colors) { set_bkg_palette(0, count, colors); }
void hal_obj_palettes(uint8_t count, const uint16_t *colors) { set_sprite_palette(0, count, colors); }

void hal_bg_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs) {
    VBK_REG = 1;
    set_bkg_tiles(x, y, count, 1, attrs);
    VBK_REG = 0;
    set_bkg_tiles(x, y, count, 1, tiles);
}

void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                   const uint8_t *attrs) {
    PanelRow *row = &panel_rows[staged_panel_rows++];
    row->x = x;
    row->y = y;
    row->count = count;
    memcpy(row->tiles, tiles, count);
    memcpy(row->attrs, attrs, count);
}

void hal_window_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs) {
    if (attrs) {
        VBK_REG = 1;
        set_win_tiles(x, y, count, 1, attrs);
        VBK_REG = 0;
    }
    if (tiles) set_win_tiles(x, y, count, 1, tiles);
}

void hal_bg_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    hal_bg_row(x, y, 1, &tile, &attr);
}

void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    set_sprite_tile(index, tile);
    set_sprite_prop(index, attr);
    move_sprite(index, x, y);
}

void hal_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase) {
    /* Publish the displayed phase alongside the scroll and HUD offsets at VBlank. */
    CRITICAL {
        next_scroll_row = scroll_row;
        mine_window_y = window_y;
        next_panel_phase = panel_phase;
        queued_panel_rows = staged_panel_rows;
        staged_panel_rows = 0;
    }
    if (!(LCDC_REG & 0x80u)) present_view();
}
