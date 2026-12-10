#include "hal.h"
#include <gb/gb.h>
#include <gb/cgb.h>

static volatile uint8_t next_scroll_y;
volatile uint8_t mine_window_y;

static void present_view(void) {
    move_bkg(0, next_scroll_y);
    move_win(7, mine_window_y);
}

void hal_boot(void) {
    cpu_fast();
    DISPLAY_OFF;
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
void hal_load_obj(uint8_t count, const uint8_t *data) { set_sprite_data(0, count, data); }
void hal_bg_palettes(uint8_t count, const uint16_t *colors) { set_bkg_palette(0, count, colors); }
void hal_obj_palettes(uint8_t count, const uint16_t *colors) { set_sprite_palette(0, count, colors); }

void hal_bg_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs) {
    VBK_REG = 1;
    set_bkg_tiles(x, y, count, 1, attrs);
    VBK_REG = 0;
    set_bkg_tiles(x, y, count, 1, tiles);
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

void hal_view(uint8_t scroll_y, uint8_t window_y) {
    /* Latch both offsets together so a scanline never splits two views. */
    CRITICAL {
        next_scroll_y = scroll_y;
        mine_window_y = window_y;
    }
    if (!(LCDC_REG & 0x80u)) present_view();
}
