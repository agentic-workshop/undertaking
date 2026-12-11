#include <assert.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "gb/gb.h"
#include "hal.h"

static void test_overview(void) {
    fake_gbdk_reset();
    hal_boot();
    assert(!(LCDC_REG & 0x80u) && VBK_REG == 0);
    hal_bg_cell(31, 31, 19, 5);
    assert(fake_gbdk.bg_tiles[31][31] == 19 && fake_gbdk.bg_attributes[31][31] == 5);
    assert(fake_gbdk.bg_tiles[31][30] == 0 && fake_gbdk.bg_attributes[31][30] == 0);
    assert(fake_gbdk.bg_writes == 2 && VBK_REG == 0);
    hal_enable();
    assert(LCDC_REG & 0x80u);
    hal_view(33, 128, 1);
    assert(SCY_REG == 0 && mine_panel_phase == 0 && mine_view_pending);
    hal_vsync();
    assert(SCY_REG == 8 && WY_REG == 128 && mine_panel_phase == 1 && mine_view_scroll == 33);
    assert(!mine_view_pending);
}

static void test_zoom(void) {
    const uint8_t tiles[] = {42u, 43u, 44u, 45u};
    const uint8_t attrs[] = {3u, 4u, 5u, 6u};
    const uint8_t pattern[16] = {0x55u};
    uint8_t x, y, i;

    fake_gbdk_reset();
    hal_boot();
    hal_window_row(0u, 0u, 4u, tiles, attrs);
    hal_window_row(0u, 1u, 4u, tiles, attrs);
    hal_zoom_prepare_transition();
    assert(fake_gbdk.window_tiles[0][0] == 42u && fake_gbdk.window_tiles[1][3] == 45u);
    assert(fake_gbdk.window_attributes[0][0] == 3u && fake_gbdk.window_attributes[1][3] == 6u);
    for (y = 2u; y < 18u; ++y) {
        for (x = 0u; x < 20u; ++x) {
            assert(fake_gbdk.window_tiles[y][x] == ART_PANEL_EMPTY);
            assert(fake_gbdk.window_attributes[y][x] == (ART_P_PANEL | 8u));
        }
    }

    hal_zoom_overview_view(33u, 128u, 1u, 8u);
    assert(!mine_view_pending);
    hal_enable();
    hal_zoom_transition();
    assert((LCDC_REG & 0x0au) == 0x02u && mine_view_serial == 8u && mine_view_pending);
    hal_vsync();
    assert((LCDC_REG & 0x0au) == 0x08u && mine_view_serial == 0u);
    assert(SCX_REG == 0u && SCY_REG == 16u && WY_REG == 128u);
    hal_bg_row(30, 31, 4, tiles, attrs);
    assert(fake_gbdk.bg_tiles[31][31] == 43u && fake_gbdk.bg_tiles[31][0] == 44u);
    assert(fake_gbdk.bg_attributes[31][31] == 4u && fake_gbdk.bg_attributes[31][0] == 5u);
    assert(fake_gbdk.window_tiles[31][0] == 0u && VBK_REG == 0u);
    hal_zoom_bg_pattern(1u, 3u, 1u, pattern);
    hal_zoom_obj_pattern(1u, 3u, 1u, pattern);
    assert(fake_gbdk.bg_data[3][0] == 0u && fake_gbdk.bg_data_bank_1[3][0] == 0x55u);
    assert(fake_gbdk.obj_data[3][0] == 0u && fake_gbdk.obj_data_bank_1[3][0] == 0x55u);
    assert(VBK_REG == 0u);

    assert(hal_zoom_queue_cell(2u, 31u, 55u, 5u));
    hal_zoom_discard();
    for (i = 0u; i < HAL_ZOOM_OVERLAP_MAX - 2u; ++i) {
        assert(hal_zoom_queue_cell(i, 18u, 60u + i, 6u));
    }
    assert(!hal_zoom_queue_span(28u, 5u, 4u, tiles, attrs));
    assert(hal_zoom_queue_span(31u, 5u, 2u, tiles, attrs));
    assert(!hal_zoom_queue_cell(2u, 5u, 49u, 5u));
    hal_panel_row(30u, 32u, 4u, tiles, attrs);
    hal_zoom_view(251u, 253u, 128u, 2u, 9u);
    assert(!hal_zoom_queue_cell(4u, 4u, 50u, 3u));
    assert(SCX_REG == 0u && SCY_REG == 16u && mine_view_serial == 0u);
    assert(fake_gbdk.bg_tiles[5][31] == 0u && fake_gbdk.bg_tiles[0][31] == 0u);
    hal_vsync();
    assert(SCX_REG == 251u && SCY_REG == 253u && WY_REG == 128u && mine_window_y == 128u);
    assert((LCDC_REG & 0x0au) == 0x02u && mine_view_serial == 9u && mine_panel_phase == 2u);
    assert(!mine_view_pending);
    assert(fake_gbdk.bg_tiles[5][31] == 42u && fake_gbdk.bg_tiles[5][0] == 43u);
    assert(fake_gbdk.bg_attributes[5][31] == 3u && fake_gbdk.bg_attributes[5][0] == 4u);
    assert(fake_gbdk.bg_tiles[0][31] == 43u && fake_gbdk.bg_tiles[0][0] == 44u);
    assert(fake_gbdk.bg_attributes[0][31] == 4u && fake_gbdk.bg_attributes[0][0] == 5u);
    assert(fake_gbdk.bg_tiles[31][2] == 0u && fake_gbdk.bg_tiles[5][28] == 0u);
    assert(mine_view_scroll == 33u);
    assert(hal_zoom_queue_cell(4u, 4u, 50u, 3u));

    hal_vsync();
    assert(fake_gbdk.bg_tiles[4][4] == 0u);
    hal_zoom_overview_view(48u, 127u, 0u, 10u);
    assert(mine_window_y == 128u);
    hal_vsync();
    assert(SCX_REG == 0u && SCY_REG == 128u && WY_REG == 127u && mine_window_y == 127u);
    assert(mine_view_scroll == 48u && mine_view_serial == 10u);
    assert(fake_gbdk.bg_tiles[4][4] == 50u);
}

static void test_relief_latch(void) {
    const uint8_t tiles[] = {42u, 43u, 44u, 45u};
    const uint8_t attrs[] = {3u, 4u, 5u, 6u};
    fake_gbdk_reset();
    hal_boot();
    hal_zoom_view(224u, 40u, 128u, 0u, 1u);
    hal_enable();
    hal_panel_row(1u, 9u, 4u, tiles, attrs);
    assert(!hal_zoom_stage_relief(31u, 10u, 4u, tiles, attrs));
    hal_zoom_discard();
    assert(hal_zoom_stage_relief(31u, 10u, 4u, tiles, attrs));
    assert(hal_zoom_stage_relief(1u, 11u, 2u, tiles, attrs));
    hal_zoom_view(248u, 64u, 128u, 0u, 2u);
    assert(!hal_zoom_stage_relief(31u, 10u, 4u, tiles, attrs));
    assert(SCX_REG == 224u && SCY_REG == 40u && mine_view_serial == 1u);
    assert(!fake_gbdk.bg_tiles[10][31] && !fake_gbdk.bg_tiles[11][1]);
    hal_vsync();
    assert(SCX_REG == 248u && SCY_REG == 64u && mine_view_serial == 2u);
    assert(fake_gbdk.bg_tiles[10][31] == 42u && fake_gbdk.bg_tiles[10][2] == 45u);
    assert(fake_gbdk.bg_attributes[10][31] == 3u && fake_gbdk.bg_attributes[10][2] == 6u);
    assert(fake_gbdk.bg_tiles[11][1] == 42u && !fake_gbdk.bg_tiles[9][1]);
}

static void test_pan_intent(void) {
    fake_gbdk_reset();
    hal_boot();
    hal_zoom_view(144u, 216u, 128u, 0u, 11u);
    hal_enable();
    hal_sprite(0u, 128u, 120u, 4u, 8u);
    hal_sprite(1u, 144u, 120u, 4u, 0x28u);
    hal_sprite(2u, 128u, 136u, 4u, 0x48u);
    hal_sprite(3u, 144u, 136u, 4u, 0x68u);
    hal_sprite(4u, 48u, 64u, 5u, 13u);

    hal_zoom_pan_intent(145u, 216u, 4, 4);
    assert(!mine_view_pending && fake_gbdk.sprites[0].x == 128u);
    hal_zoom_pan_intent(144u, 216u, 4, 4);
    assert(mine_view_pending && mine_view_serial == 11u);
    hal_vsync();
    assert(SCX_REG == 144u && SCY_REG == 216u && WY_REG == 128u && mine_view_serial == 0u);
    assert(fake_gbdk.sprites[0].x == 132u && fake_gbdk.sprites[0].y == 124u);
    assert(fake_gbdk.sprites[3].x == 148u && fake_gbdk.sprites[3].y == 136u);
    assert(fake_gbdk.sprites[3].tile == 4u && fake_gbdk.sprites[3].prop == 0x68u);
    assert(fake_gbdk.sprites[4].x == 48u && fake_gbdk.sprites[4].y == 64u);

    assert(hal_zoom_queue_cell(3u, 4u, 42u, 3u));
    hal_zoom_pan_intent(144u, 216u, 0, 4);
    assert(!mine_view_pending && !fake_gbdk.bg_tiles[4][3]);
    hal_zoom_view(144u, 240u, 128u, 0u, 12u);
    hal_vsync();
    assert(SCY_REG == 240u && fake_gbdk.bg_tiles[4][3] == 42u);

    const uint8_t tile = 43u, attr = 4u;
    assert(hal_zoom_stage_relief(3u, 5u, 1u, &tile, &attr));
    hal_zoom_pan_intent(144u, 240u, 0, -4);
    assert(!mine_view_pending && !fake_gbdk.bg_tiles[5][3]);
    hal_zoom_view(144u, 216u, 128u, 0u, 13u);
    hal_vsync();
    assert(SCY_REG == 216u && fake_gbdk.bg_tiles[5][3] == 43u);
}

int main(void) {
    test_overview();
    test_zoom();
    test_relief_latch();
    test_pan_intent();
    return 0;
}
