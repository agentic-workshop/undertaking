#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "fsm.h"
#include "zoom_controls.h"
#include "ui.h"
#include "world.h"
#ifndef ZOOM_CONTROLLER_ONLY
#include "fake_gbdk.h"
#include "game.h"
#include "hal.h"
#include "sim.h"
#endif

static void present(uint8_t state)
{
    zoom_present(mine_zoom_request.serial);
    assert(mine_zoom_state == state);
    assert(!mine_zoom_switching);
}

static void check_camera(uint8_t x, uint8_t y)
{
    const uint8_t scale = mine_zoom_request.scale;
    const uint8_t x_tiles = mine_zoom_request.x_tiles;
    const uint8_t y_tiles = mine_zoom_request.y_tiles;

    assert(x_tiles <= (scale - 1u) * WORLD_W);
    assert(y_tiles <= scale * WORLD_H - UI_VIEW_ROWS);
    assert(x * scale >= x_tiles && (x + 1u) * scale <= x_tiles + WORLD_W);
    assert(y * scale >= y_tiles && (y + 1u) * scale <= y_tiles + UI_VIEW_ROWS);
}

static void controller(void)
{
    zoom_title();
    assert(!zoom_request_scale(MINE_ZOOM_1X, 10, 10));
    assert(mine_zoom_request.serial == 0);
    zoom_reset();
    assert(!zoom_request_scale(MINE_ZOOM_1X, 10, 10));
    present(MINE_ZOOM_OVERVIEW);

    zoom_follow(10, 16, 1);
    assert(mine_zoom_state == MINE_ZOOM_PENDING_OVERVIEW);
    zoom_follow(10, 17, 2);
    check_camera(10, 17);
    present(MINE_ZOOM_OVERVIEW);

    assert(zoom_request_scale(MINE_ZOOM_3X, 10, 20));
    assert(mine_zoom_request.x_tiles == 21 && mine_zoom_request.y_tiles == 53);
    uint8_t outdated = mine_zoom_request.serial;
    assert(!zoom_request_scale(MINE_ZOOM_3X, 10, 20));
    assert(zoom_request_scale(MINE_ZOOM_1X, 10, 20));
    assert(mine_zoom_request.x_tiles == 0 && mine_zoom_request.y_tiles == 5);
    assert(zoom_request_scale(MINE_ZOOM_3X, 10, 20));
    zoom_present(outdated);
    zoom_present(0u);
    assert(mine_zoom_state == MINE_ZOOM_PENDING_DETAIL && mine_zoom_switching);
    check_camera(10, 20);
    present(MINE_ZOOM_DETAIL);
    assert(!zoom_request_scale(0u, 10, 20));

    zoom_follow(19, 20, 2);
    assert(mine_zoom_request.x_tiles == 40 && mine_zoom_request.y_tiles == 53);
    zoom_follow(0, 20, 2);
    assert(mine_zoom_request.x_tiles == 0 && mine_zoom_request.y_tiles == 53);
    present(MINE_ZOOM_DETAIL);
    zoom_follow(0, 63, 2);
    assert(mine_zoom_request.y_tiles == 176);
    zoom_follow(0, 0, 2);
    assert(mine_zoom_request.y_tiles == 0);
    present(MINE_ZOOM_DETAIL);
    zoom_follow(19, 63, 2);
    assert(mine_zoom_request.x_tiles == 40 && mine_zoom_request.y_tiles == 176);
    check_camera(19, 63);
    zoom_follow(0, 0, 2);
    assert(mine_zoom_request.x_tiles == 0 && mine_zoom_request.y_tiles == 0);
    check_camera(0, 0);
    present(MINE_ZOOM_DETAIL);

    assert(!zoom_fallback(MINE_ZOOM_FAILURE_NONE, 0));
    assert(zoom_fallback(MINE_ZOOM_FAILURE_STREAM, 0));
    assert(!zoom_request_scale(MINE_ZOOM_3X, 0, 0));
    present(MINE_ZOOM_OVERVIEW);
    assert(mine_zoom_failure == MINE_ZOOM_FAILURE_STREAM);
    assert(!zoom_fallback(MINE_ZOOM_FAILURE_STREAM, 0));
    assert(zoom_request_scale(MINE_ZOOM_3X, 19, 63));
    assert(mine_zoom_failure == MINE_ZOOM_FAILURE_NONE);
    assert(zoom_fallback(MINE_ZOOM_FAILURE_TIMEOUT, 63));
    check_camera(19, 63);
    assert(mine_zoom_request.y_tiles == 48);
    present(MINE_ZOOM_OVERVIEW);

    zoom_follow(10, 20, 8);
    present(MINE_ZOOM_OVERVIEW);
    assert(zoom_request_scale(MINE_ZOOM_3X, 10, 20));
    present(MINE_ZOOM_DETAIL);
    assert(zoom_request_scale(MINE_ZOOM_1X, 10, 40));
    assert(mine_zoom_request.y_tiles == 25);
    assert(zoom_request_scale(MINE_ZOOM_3X, 10, 40));
    assert(zoom_request_scale(MINE_ZOOM_1X, 10, 12));
    assert(mine_zoom_request.y_tiles == 8);
    present(MINE_ZOOM_OVERVIEW);
    assert(zoom_overview_row(7, 48) == 7);
    assert(zoom_overview_row(63, 255) == 48);
}

static void every_reset_source(void)
{
    for (uint8_t source = MINE_ZOOM_OVERVIEW; source <= MINE_ZOOM_PENDING_FALLBACK; ++source) {
        zoom_title();
        if (source == MINE_ZOOM_PENDING_OVERVIEW) zoom_reset();
        else if (source != MINE_ZOOM_OVERVIEW) {
            assert(zoom_request_scale(MINE_ZOOM_3X, 10, 20));
            if (source == MINE_ZOOM_DETAIL) present(MINE_ZOOM_DETAIL);
            if (source == MINE_ZOOM_PENDING_FALLBACK) assert(zoom_fallback(MINE_ZOOM_FAILURE_STREAM, 5));
        }
        assert(mine_zoom_state == source);
        uint8_t previous = mine_zoom_request.serial;
        zoom_reset();
        assert(previous != mine_zoom_request.serial && mine_zoom_request.serial);
        assert(mine_zoom_request.scale == MINE_ZOOM_1X);
        assert(mine_zoom_request.y_tiles == 0);
        assert(mine_zoom_failure == MINE_ZOOM_FAILURE_NONE);
        present(MINE_ZOOM_OVERVIEW);
    }
    for (uint16_t i = 0; i < 260; ++i) {
        zoom_reset();
        assert(mine_zoom_request.serial);
    }
}

#ifndef ZOOM_CONTROLLER_ONLY
static void choose_zoom(void)
{
    ui_input(UI_SELECT);
    assert(ui_menu_rows() == 6);
    assert(!strcmp(ui_menu_line(1), "ECONOMY"));
    assert(!strcmp(ui_menu_line(2), "RESEARCH"));
    assert(!strcmp(ui_menu_line(3), "SURFACE"));
    ui_input(UI_UP);
    assert(ui.selection == 2);
    ui_input(UI_DOWN);
    assert(ui.selection == 3);
    assert(ui_menu_style(4) == UI_ROW_FOCUS);
    assert(!strcmp(ui_menu_line(4), mine_zoom_request.scale == MINE_ZOOM_3X ? "ZOOM TO 1X" : "ZOOM TO 3X"));
    assert(!strcmp(ui_menu_line(5), "A SWITCH    B BACK"));
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
}

static void pad(void)
{
    SimState initial;

    sim_init(MINE_DEFAULT_SEED);
    ui_init();
    memcpy(&initial, sim_state(), sizeof initial);
    present(MINE_ZOOM_OVERVIEW);
    ui_input(UI_RIGHT);
    ui_input(UI_DOWN);
    uint8_t x = ui.x, y = ui.y;
    choose_zoom();
    assert(ui.x == x && ui.y == y);
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    ui_input(UI_START | UI_SELECT | UI_A | UI_RIGHT);
    assert(ui.mode == MINE_MODE_PAUSED && ui.x == x);
    present(MINE_ZOOM_DETAIL);
    ui_input(UI_START);
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    ui_input(UI_START);
    ui_input(UI_UP);
    ui_input(UI_A);
    assert(ui.mode == MINE_MODE_CODEX);
    ui_input(UI_START);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_CONTEXT);
    ui_input(UI_B);
    assert(ui.x == x && ui.y == y);
    assert(mine_zoom_request.scale == MINE_ZOOM_3X);

    while (ui.y < WORLD_H - 1u) ui_input(UI_DOWN | UI_RIGHT);
    assert(ui.x == WORLD_W - 1u);
    assert(ui.scroll == 0);
    present(MINE_ZOOM_DETAIL);
    choose_zoom();
    assert(ui.viewport == MINE_VIEWPORT_BOTTOM && ui.scroll == 48);
    present(MINE_ZOOM_OVERVIEW);
    choose_zoom();
    present(MINE_ZOOM_DETAIL);
    ui_input(UI_SELECT);
    ui_input(UI_UP);
    ui_input(UI_A);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    assert(ui.scroll == 0 && mine_zoom_request.scale == MINE_ZOOM_3X);
    check_camera(ui.x, ui.y);
    present(MINE_ZOOM_DETAIL);
    assert(!memcmp(&initial, sim_state(), sizeof initial));

    assert(ui_zoom_fallback(MINE_ZOOM_FAILURE_TIMEOUT));
    ui_input(UI_LEFT | UI_UP);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    ui_input(UI_SELECT);
    ui_input(UI_UP);
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_DISPATCH && ui.selection == 2);
    ui_input(UI_B);
    present(MINE_ZOOM_OVERVIEW);
    assert(ui_menu_rows() == 3 && !ui_paused());
    assert(!strcmp(ui_menu_line(0), "OVERVIEW RESTORED"));
    assert(!strcmp(ui_menu_line(1), "DETAIL STREAM TIMED OUT"));
    assert(!strcmp(ui_menu_line(2), "1X AT THE SAME SITE"));
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    ui_input(UI_B);
    assert(ui_menu_rows() == 0);

    choose_zoom();
    present(MINE_ZOOM_DETAIL);
    ui_input(UI_A);
    uint8_t selection = ui.selection;
    assert(ui_zoom_fallback(MINE_ZOOM_FAILURE_STREAM));
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui.selection == selection);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    present(MINE_ZOOM_OVERVIEW);
    ui_input(UI_B);
    assert(!strcmp(ui_menu_line(1), "DETAIL UNAVAILABLE"));
    ui_input(UI_B);

    choose_zoom();
    present(MINE_ZOOM_DETAIL);
    ui_input(UI_START);
    ui_input(UI_DOWN);
    ui_input(UI_A);
    ui_input(UI_SELECT);
    ui_input(UI_A);
    ui_input(UI_A);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.session == 2);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    assert(mine_zoom_request.scale == MINE_ZOOM_1X);
    assert(mine_zoom_failure == MINE_ZOOM_FAILURE_NONE);
    assert(sim_state()->seed == MINE_DEFAULT_SEED && sim_state()->tick == 0u);
}

static uint16_t observed_word(uint8_t offset)
{
    return (uint16_t)mine_zoom_telemetry[offset] | ((uint16_t)mine_zoom_telemetry[offset + 1u] << 8);
}

static void frame(uint8_t buttons)
{
    fake_gbdk.pad = buttons;
    game_frame();
}

static void tap(uint8_t buttons)
{
    frame(buttons);
    frame(0);
}

static void wait_view(uint8_t scale)
{
    for (uint8_t i = 0; !mine_frame_settled && i < 48; ++i) frame(0);
    assert(mine_frame_settled);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] == scale);
}

static void choose_view(uint8_t scale)
{
    tap(UI_SELECT);
    tap(UI_UP);
    tap(UI_DOWN);
    tap(UI_A);
    wait_view(scale);
}

static void wait_panel(uint8_t phase)
{
    for (uint8_t i = 0; mine_panel_phase != phase && i < 48; ++i) frame(0);
    assert(mine_panel_phase == phase);
}

static void detail_readback(void)
{
    game_boot();
    tap(UI_A);
    wait_view(MINE_ZOOM_1X);
    for (uint8_t i = 0; i < 4; ++i) tap(UI_DOWN);
    wait_view(MINE_ZOOM_1X);
    uint8_t x = ui.x, y = ui.y;
    choose_view(MINE_ZOOM_3X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_STATE] == MINE_ZOOM_DETAIL);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == y);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_X) == 168);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_Y) == 136);
    assert(observed_word(MINE_ZOOM_READ_TICK) == sim_state()->tick);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] == 128);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_PANEL] == mine_panel_phase);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_SCX] == fake_gbdk.scroll_x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_SCY] == fake_gbdk.scroll_y);

    tap(UI_A);
    wait_panel(MINE_PANEL_OPEN);
    wait_view(MINE_ZOOM_3X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_PANEL] == MINE_PANEL_OPEN);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == y);
    tap(UI_B);
    wait_panel(MINE_PANEL_HIDDEN);
    wait_view(MINE_ZOOM_3X);

    uint8_t generation = mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION];
    for (uint8_t i = 0; i < 7; ++i) {
        tap(UI_RIGHT | UI_DOWN);
        wait_view(MINE_ZOOM_3X);
    }
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == ui.x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == ui.y);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION] != generation);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_X) > 168);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_Y) > 136);

    tap(UI_START);
    tap(UI_UP);
    tap(UI_A);
    wait_view(MINE_ZOOM_OFFSCREEN);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] == 0);
    tap(UI_START);
    wait_view(MINE_ZOOM_3X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == ui.x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == ui.y);

    choose_view(MINE_ZOOM_1X);
    assert(!observed_word(MINE_ZOOM_READ_CAMERA_X));
    assert(!observed_word(MINE_ZOOM_READ_CAMERA_Y));
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == ui.x && ui.x == x + 7);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == ui.y && ui.y == y + 7);

    choose_view(MINE_ZOOM_3X);
    assert(ui_zoom_fallback(MINE_ZOOM_FAILURE_STREAM));
    tap(UI_B);
    wait_view(MINE_ZOOM_1X);
    wait_panel(MINE_PANEL_OPEN);
    wait_view(MINE_ZOOM_1X);
    assert(!strcmp(ui_menu_line(0), "OVERVIEW RESTORED"));
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_FAILURE] == MINE_ZOOM_FAILURE_STREAM);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == x + 7);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == y + 7);
}

static void telemetry(void)
{
    game_boot();
    assert(mine_frame_settled);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_VERSION] == MINE_ZOOM_TELEMETRY_VERSION);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] == MINE_ZOOM_OFFSCREEN);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] == 0);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_PANEL] == MINE_PANEL_HIDDEN);

    frame(UI_A);
    frame(0);
    assert(mine_frame_settled);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] == MINE_ZOOM_1X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_STATE] == MINE_ZOOM_OVERVIEW);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_X) == 0);
    assert(observed_word(MINE_ZOOM_READ_CAMERA_Y) == 0);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] == UI_VIEW_ROWS * 8u);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == SHAFT_X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == WORLD_SURFACE_Y);
    assert(observed_word(MINE_ZOOM_READ_TICK) == sim_state()->tick);

    uint8_t generation = mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION];
    frame(UI_RIGHT);
    assert(!mine_view_pending || !mine_frame_settled);
    frame(0);
    assert(mine_frame_settled);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == ui.x && ui.x == SHAFT_X + 1u);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION] == generation);

    for (uint8_t i = 0; i < MINE_FRAMES_PER_TICK; ++i) frame(0);
    assert(mine_frame_settled);
    assert(sim_state()->tick == 1u && observed_word(MINE_ZOOM_READ_TICK) == 1u);
}
#endif

int main(void)
{
    controller();
    every_reset_source();
#ifndef ZOOM_CONTROLLER_ONLY
    pad();
    telemetry();
    detail_readback();
#endif
    puts("Zoom control fixture passed");
    return 0;
}
