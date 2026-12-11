#include <assert.h>
#include <string.h>

#include "fake_gbdk.h"
#include "gb/cgb.h"
#include "gb/gb.h"

FakeGbdk fake_gbdk;
static void (*vblank_handler)(void);
static uint8_t pad_reads, next_pad;
uint8_t LCDC_REG, VBK_REG, SCX_REG, SCY_REG, WX_REG, WY_REG;

void fake_gbdk_reset(void) {
    vblank_handler = 0;
    pad_reads = next_pad = 0u;
    memset(&fake_gbdk, 0, sizeof fake_gbdk);
    LCDC_REG = VBK_REG = SCX_REG = SCY_REG = WX_REG = WY_REG = 0;
}

uint8_t mine_host_running(void) {
    return fake_gbdk.frames < fake_gbdk.frame_limit;
}

void fake_gbdk_pad_on_read(uint8_t reads, uint8_t pad) {
    assert(reads);
    pad_reads = reads;
    next_pad = pad;
}

uint8_t joypad(void) {
    if (pad_reads && --pad_reads == 0u) fake_gbdk.pad = next_pad;
    return fake_gbdk.pad;
}

void add_VBL(void (*handler)(void)) {
    vblank_handler = handler;
}

void cpu_fast(void) {
    /* Host fixtures advance by VBlank boundaries. */
}

void vsync(void) {
    ++fake_gbdk.frames;
    if (vblank_handler) vblank_handler();
}

void set_bkg_data(uint8_t first, uint8_t count, const uint8_t *source) {
    uint8_t (*bank)[16] = VBK_REG & 1u ? fake_gbdk.bg_data_bank_1 : fake_gbdk.bg_data;
    assert((unsigned)first + count <= 256u);
    memcpy(&bank[first], source, (unsigned)count * 16u);
}

void set_bkg_1bpp_data(uint8_t first, uint8_t count, const uint8_t *source) {
    uint8_t (*bank)[16] = VBK_REG & 1u ? fake_gbdk.bg_data_bank_1 : fake_gbdk.bg_data;
    assert((unsigned)first + count <= 256u);
    for (unsigned tile = first; tile < (unsigned)first + count; ++tile) {
        for (unsigned i = 0; i < 16u; i += 2u) {
            bank[tile][i] = bank[tile][i + 1u] = *source++;
        }
    }
}

void set_sprite_data(uint8_t first, uint8_t count, const uint8_t *source) {
    uint8_t (*bank)[16] = VBK_REG & 1u ? fake_gbdk.obj_data_bank_1 : fake_gbdk.obj_data;
    assert((unsigned)first + count <= 256u);
    memcpy(&bank[first], source, (unsigned)count * 16u);
}

void set_bkg_palette(uint8_t first, uint8_t count, const uint16_t *source) {
    assert((unsigned)first + count <= 8u);
    memcpy(&fake_gbdk.bg_palettes[first], source, (unsigned)count * 4u * sizeof *source);
}

void set_sprite_palette(uint8_t first, uint8_t count, const uint16_t *source) {
    assert((unsigned)first + count <= 8u);
    memcpy(&fake_gbdk.obj_palettes[first], source, (unsigned)count * 4u * sizeof *source);
}

static void write_tiles(uint8_t map[32][32], uint8_t x, uint8_t y,
                        uint8_t width, uint8_t height, const uint8_t *source) {
    for (unsigned row = 0; row < height; ++row) {
        for (unsigned col = 0; col < width; ++col) {
            map[(y + row) & 31u][(x + col) & 31u] = *source++;
        }
    }
}

void set_bkg_tiles(uint8_t x, uint8_t y, uint8_t width, uint8_t height, const uint8_t *source) {
    uint8_t (*map)[32] = (VBK_REG & 1u) ? fake_gbdk.bg_attributes : fake_gbdk.bg_tiles;
    write_tiles(map, x, y, width, height, source);
    ++fake_gbdk.bg_writes;
}

void set_win_tiles(uint8_t x, uint8_t y, uint8_t width, uint8_t height, const uint8_t *source) {
    uint8_t (*map)[32] = (VBK_REG & 1u) ? fake_gbdk.window_attributes : fake_gbdk.window_tiles;
    write_tiles(map, x, y, width, height, source);
    ++fake_gbdk.window_writes;
}

void fill_win_rect(uint8_t x, uint8_t y, uint8_t width, uint8_t height, uint8_t value) {
    uint8_t (*map)[32] = VBK_REG & 1u ? fake_gbdk.window_attributes : fake_gbdk.window_tiles;
    for (unsigned row = 0; row < height; ++row) {
        for (unsigned col = 0; col < width; ++col) {
            map[(y + row) & 31u][(x + col) & 31u] = value;
        }
    }
    ++fake_gbdk.window_writes;
}

void move_bkg(uint8_t x, uint8_t y) {
    SCX_REG = fake_gbdk.scroll_x = x;
    SCY_REG = fake_gbdk.scroll_y = y;
}

void move_win(uint8_t x, uint8_t y) {
    WX_REG = fake_gbdk.window_x = x;
    WY_REG = fake_gbdk.window_y = y;
}

void set_sprite_tile(uint8_t index, uint8_t tile) {
    assert(index < 40u);
    fake_gbdk.sprites[index].tile = tile;
}

void set_sprite_prop(uint8_t index, uint8_t properties) {
    assert(index < 40u);
    fake_gbdk.sprites[index].prop = properties;
}

void move_sprite(uint8_t index, uint8_t x, uint8_t y) {
    assert(index < 40u);
    fake_gbdk.sprites[index].x = x;
    fake_gbdk.sprites[index].y = y;
}
