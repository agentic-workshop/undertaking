#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "book.h"
#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "hal.h"
#include "sim.h"
#include "title_art.h"
#include "ui.h"

static void frame(uint8_t pad)
{
    fake_gbdk.pad = pad;
    game_frame();
}

static void tap(uint8_t pad)
{
    frame(pad);
    frame(0);
}

static void assert_title(uint8_t selection)
{
    enum { COLS = 20, ROWS = 18 };
    uint8_t focus_row = selection == UI_TITLE_NEW_GAME ? TITLE_NEW_GAME_Y : TITLE_READ_CODEX_Y;
    assert(ui.mode == MINE_MODE_TITLE && ui.title_selection == selection);
    assert(ui_paused() && ui.session == 0u && ui_menu_rows() == 0u);
    assert(fake_gbdk.window_y == 0u && mine_panel_phase == MINE_PANEL_HIDDEN);
    assert((LCDC_REG & 0x82u) == 0x80u);
    assert(!memcmp(fake_gbdk.bg_palettes, title_bg_palette, sizeof fake_gbdk.bg_palettes));
    for (uint8_t y = 0; y < ROWS; ++y) {
        assert(!memcmp(fake_gbdk.window_attributes[y], title_tile_attributes + y * COLS, COLS));
        for (uint8_t x = 0; x < COLS; ++x) {
            uint8_t tile = y == focus_row && x == TITLE_FOCUS_X ? TITLE_FOCUS_TILE :
                           title_tile_map[y * COLS + x];
            assert(fake_gbdk.window_tiles[y][x] == tile);
        }
    }
}

static void assert_reader(void)
{
    assert(ui.mode == MINE_MODE_TITLE_CODEX);
    assert(ui_paused() && ui.session == 0u && ui_menu_rows() == 0u);
    assert(fake_gbdk.window_y == 0u && mine_panel_phase == MINE_PANEL_HIDDEN);
    assert((LCDC_REG & 0x82u) == 0x80u);
}

static void assert_new_shift(void)
{
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD);
    assert(!ui_paused() && ui.session == 1u);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y && ui.scroll == 0u);
    assert(sim_state()->seed == MINE_DEFAULT_SEED && sim_state()->tick == 0u);
    assert(sim_state()->cash == SIM_START_CASH && sim_state()->sold == 0u);
    assert(fake_gbdk.window_y == UI_VIEW_ROWS * 8u && mine_panel_phase == MINE_PANEL_HIDDEN);
    assert((LCDC_REG & 0x82u) == 0x82u);
}

int main(void)
{
    const SimState *sim = sim_state();
    const SimState before = *sim;
    fake_gbdk_reset();
    game_boot();
    assert_title(UI_TITLE_NEW_GAME);
    assert(!memcmp(fake_gbdk.bg_data, title_tile_data, TITLE_TILE_COUNT * 16u));

    tap(UI_B);
    tap(UI_SELECT);
    assert_title(UI_TITLE_NEW_GAME);
    uint32_t writes = fake_gbdk.window_writes;
    tap(UI_UP);
    assert_title(UI_TITLE_READ_CODEX);
    assert(fake_gbdk.window_writes - writes == 2u);
    tap(UI_DOWN);
    assert_title(UI_TITLE_NEW_GAME);
    tap(UI_DOWN);
    assert_title(UI_TITLE_READ_CODEX);

    tap(UI_A);
    assert_reader();
    assert(codex_page == 0u);
    tap(UI_LEFT);
    assert(codex_page == 0u);
    tap(UI_RIGHT);
    assert(codex_page == 1u);
    for (unsigned frame_no = 0; frame_no < 3u * MINE_FRAMES_PER_TICK; ++frame_no) frame(0);
    assert(!memcmp(sim, &before, sizeof before));
    assert_reader();
    tap(UI_B);
    assert_title(UI_TITLE_READ_CODEX);
    tap(UI_START);
    assert_reader();
    assert(codex_page == 0u);
    tap(UI_START);
    assert_title(UI_TITLE_READ_CODEX);
    tap(UI_UP);
    assert_title(UI_TITLE_NEW_GAME);
    assert(!memcmp(sim, &before, sizeof before));

    frame(UI_A);
    assert_new_shift();
    for (unsigned i = 1u; i < MINE_FRAMES_PER_TICK; ++i) frame(UI_A);
    assert_new_shift();
    frame(0);
    assert(sim->tick == 1u);

    fake_gbdk_reset();
    game_boot();
    assert_title(UI_TITLE_NEW_GAME);
    frame(UI_START);
    assert_new_shift();
    fputs("Title and Codex origin checks passed\n", stderr);
    return 0;
}
