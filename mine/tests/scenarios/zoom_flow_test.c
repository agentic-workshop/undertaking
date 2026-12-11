#include <assert.h>
#include <string.h>

#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "hal.h"
#include "sim.h"
#include "ui.h"
#include "world_internal.h"
#include "zoom_controls.h"

typedef struct {
    SimState sim;
    uint8_t terrain[WORLD_H][WORLD_W];
    uint8_t ore[WORLD_H][WORLD_W];
    BuildingKind sites[WORLD_H][WORLD_W];
} Canonical;

static void capture(Canonical *out)
{
    out->sim = *sim_state();
    memcpy(out->terrain, world_terrain_cells, sizeof out->terrain);
    for (uint8_t y = 0; y < WORLD_H; ++y) {
        for (uint8_t x = 0; x < WORLD_W; ++x) {
            out->ore[y][x] = world_ore_remaining(x, y);
            out->sites[y][x] = world_building(x, y);
        }
    }
}

static void expect_equal(const Canonical *left, const Canonical *right)
{
    assert(memcmp(&left->sim, &right->sim, sizeof left->sim) == 0);
    assert(memcmp(left->terrain, right->terrain, sizeof left->terrain) == 0);
    assert(memcmp(left->ore, right->ore, sizeof left->ore) == 0);
    assert(memcmp(left->sites, right->sites, sizeof left->sites) == 0);
}

static void frame(uint8_t pad)
{
    fake_gbdk.pad = pad;
    game_frame();
}

static void press(uint8_t pad)
{
    frame(pad);
    frame(0);
}

static void move_to(uint8_t x, uint8_t y)
{
    for (unsigned steps = 0; ui.x != x && steps < WORLD_W; ++steps)
        press(ui.x > x ? J_LEFT : J_RIGHT);
    for (unsigned steps = 0; ui.y != y && steps < WORLD_H; ++steps)
        press(ui.y > y ? J_UP : J_DOWN);
    assert(ui.x == x && ui.y == y);
}

static void pay_site_action(uint8_t action)
{
    uint16_t spent = sim_state()->spent;
    uint16_t cash = sim_state()->cash;
    uint8_t price = sim_build_price(ui.x, ui.y, action);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui_build_kind() == action);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD && sim_state()->spent == spent + price);
    assert(sim_state()->cash + price == cash);
}

static void open_shift(void)
{
    fake_gbdk_reset();
    game_boot();
    press(J_A);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD);
}

static void wait_for_scale(uint8_t scale)
{
    for (unsigned elapsed = 0; elapsed < 120u; ++elapsed) {
        if (mine_frame_settled && mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] == scale) return;
        frame(0);
    }
    assert(0 && "zoom never settled to requested scale");
}

static void select_scale(uint8_t scale)
{
    uint8_t x = ui.x, y = ui.y;
    press(J_SELECT);
    assert(ui.interaction == MINE_INTERACTION_DISPATCH);
    press(J_UP);
    press(J_DOWN);
    press(J_A);
    wait_for_scale(scale);
    assert(ui.interaction == MINE_INTERACTION_FIELD && ui.x == x && ui.y == y);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == x);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == y);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] == 128u);
}

static void advance_to(uint16_t tick)
{
    for (unsigned elapsed = 0; sim_state()->tick < tick && elapsed < 640u; ++elapsed) frame(0);
    assert(sim_state()->tick == tick);
}

static void before_detail_tick(void)
{
    uint16_t tick = sim_state()->tick + 1u;
    advance_to(tick);
    for (uint8_t elapsed = 1u; elapsed < MINE_FRAMES_PER_TICK; ++elapsed) frame(0);
    assert(mine_frame_settled && sim_state()->tick == tick);
}

static void expect_late_detail_input(void)
{
    open_shift();
    select_scale(MINE_ZOOM_3X);
    before_detail_tick();
    uint16_t tick = sim_state()->tick;
    uint8_t x = ui.x, y = ui.y;
    fake_gbdk_pad_on_read(2u, J_RIGHT);
    frame(0);
    assert(sim_state()->tick == tick + 1u && mine_pad_sample == J_RIGHT);
    assert(ui.x == x + 1u && ui.y == y && ui.interaction == MINE_INTERACTION_FIELD);
    wait_for_scale(MINE_ZOOM_3X);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] == x + 1u);

    before_detail_tick();
    tick = sim_state()->tick;
    fake_gbdk_pad_on_read(2u, J_SELECT);
    frame(0);
    assert(sim_state()->tick == tick + 1u && mine_pad_sample == 0u);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    frame(0);
    assert(mine_pad_sample == J_SELECT && ui.interaction == MINE_INTERACTION_DISPATCH);
    assert(sim_state()->tick == tick + 1u && ui.x == x + 1u && ui.y == y);

    press(J_B);
    move_to(SHAFT_X, WORLD_FIRST_LEVEL_Y);
    before_detail_tick();
    tick = sim_state()->tick;
    fake_gbdk_pad_on_read(2u, J_A);
    frame(0);
    assert(sim_state()->tick == tick + 1u && mine_pad_sample == 0u);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    uint16_t cash = sim_state()->cash, spent = sim_state()->spent;
    frame(J_B);
    assert(mine_pad_sample == J_A && ui.interaction == MINE_INTERACTION_CONTEXT);
    frame(0);
    assert(mine_pad_sample == J_B && ui.interaction == MINE_INTERACTION_FIELD);
    assert(sim_state()->tick == tick + 1u && sim_state()->cash == cash && sim_state()->spent == spent);
    assert(ui.x == SHAFT_X && ui.y == WORLD_FIRST_LEVEL_Y);
}

static void expect_ordinary_detail_pans(void)
{
    open_shift();
    select_scale(MINE_ZOOM_3X);
    move_to(4u, 6u);
    wait_for_scale(MINE_ZOOM_3X);
    uint8_t scroll_y = SCY_REG;

    press(J_DOWN);
    wait_for_scale(MINE_ZOOM_3X);
    assert(ui.x == 4u && ui.y == 7u && SCY_REG > scroll_y);
    assert(mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == 7u);
    assert(mine_view_serial == mine_zoom_request.serial && WY_REG == 128u);
    assert(!(LCDC_REG & 0x08u));

    scroll_y = SCY_REG;
    move_to(4u, 2u);
    wait_for_scale(MINE_ZOOM_3X);
    assert(SCY_REG < scroll_y && mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == 2u);
    assert(mine_view_serial == mine_zoom_request.serial && WY_REG == 128u);
    assert(!(LCDC_REG & 0x08u));

    move_to(4u, 0u);
    wait_for_scale(MINE_ZOOM_3X);
    assert(SCY_REG == 0u);
    move_to(4u, 6u);
    wait_for_scale(MINE_ZOOM_3X);
    assert(SCY_REG > 32u && mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] == 6u);
    assert(mine_view_serial == mine_zoom_request.serial && WY_REG == 128u);
}

static void refuse_upgrade(void)
{
    Canonical before, after;
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    assert(ui_build_kind() == B_FAST_CART);
    capture(&before);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui.last_reason == P_LOCKED);
    capture(&after);
    expect_equal(&before, &after);
    press(J_B);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
}

static void route(Canonical *out, uint8_t detail, uint8_t switch_during)
{
    open_shift();
    wait_for_scale(MINE_ZOOM_1X);
    if (detail) select_scale(MINE_ZOOM_3X);
    move_to(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y);
    refuse_upgrade();
    move_to(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y);
    advance_to(20u);
    pay_site_action(B_TUNNEL);
    if (switch_during) select_scale(MINE_ZOOM_1X);
    advance_to(40u);
    pay_site_action(B_LAMP);
    assert(world_has_lamp(ui.x, ui.y));
    advance_to(80u);
    capture(out);
}

int main(void)
{
    Canonical overview, detail, mixed;
    route(&overview, 0u, 0u);
    route(&detail, 1u, 0u);
    route(&mixed, 1u, 1u);
    expect_equal(&overview, &detail);
    expect_equal(&overview, &mixed);
    expect_late_detail_input();
    expect_ordinary_detail_pans();
    return 0;
}
