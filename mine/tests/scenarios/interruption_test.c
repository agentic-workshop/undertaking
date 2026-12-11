#include <string.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "hal.h"
#include "render.h"
#include "scenario_checks.h"
#include "ui.h"

void mine_cartridge_main(void);

static void frame(uint8_t pad) {
    fake_gbdk.pad = pad;
    game_frame();
}

static void press(uint8_t button) {
    frame(button);
    frame(0);
}

static void move_to(uint8_t x, uint8_t y) {
    while (ui.x > x) press(J_LEFT);
    while (ui.x < x) press(J_RIGHT);
    while (ui.y > y) press(J_UP);
    while (ui.y < y) press(J_DOWN);
}

static void open_build(void) {
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui.selection == 0);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_BUILD);
}

static void check_lift(const SimState *state, const SimLift *before) {
    assert(state->lift.load == before->load && state->lift.tier == before->tier);
    assert(state->lift.y == before->y && state->lift.target == before->target);
    assert(state->lift.phase == before->phase && state->lift.timer == before->timer);
}

static void check_hud_pair(uint8_t x, uint8_t y, uint8_t left, uint8_t right) {
    const uint8_t tile = fake_gbdk.window_tiles[y][x];
    assert(fake_gbdk.window_attributes[y][x] == (ART_P_HUD | 8u));
    for (unsigned row = 0; row < ART_PANEL_FONT_ROWS; ++row) {
        const uint8_t pixels = (mine_panel_font[left - ART_PANEL_FONT_FIRST][row] << 4u) |
                               mine_panel_font[right - ART_PANEL_FONT_FIRST][row];
        assert((fake_gbdk.bg_data_bank_1[tile][2u * (row + 1u)] &
                fake_gbdk.bg_data_bank_1[tile][2u * (row + 1u) + 1u]) == pixels);
    }
}

static void contested_construction(const SimState *state) {
    move_to(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y);
    assert(state->lift.load && state->lift.phase == MINE_FREIGHT_RETURNING);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui_build_kind() == B_FAST_CART);
    assert(strncmp(ui_menu_line(1u), "FAST CART", 9u) == 0);
    assert(strncmp(ui_menu_line(2u), "LAMP", 4u) == 0 || !strcmp(ui_menu_line(2u), "INFO"));
    unsigned tick = state->tick, cash = state->cash, spent = state->spent;
    unsigned machine_count = state->machine_count;
    unsigned revision = world_render_revision();
    SimLift load = state->lift;
    assert(world_building(ui.x, ui.y) == B_RAIL);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui.last_reason == P_LOCKED);
    assert(!strcmp(ui_menu_line(ui_menu_rows() - 1u), "NEEDS HAULAGE RESEARCH"));
    assert(sim_build(ui.x, ui.y, B_DRILL) == P_ORE);
    assert(sim_build(ui.x, ui.y, B_RAIL) == P_OCCUPIED);
    assert(state->cash == cash && state->spent == spent && state->machine_count == machine_count);
    assert(state->tick == tick && world_building(ui.x, ui.y) == B_RAIL);
    assert(world_render_revision() == revision && sim_machine_at(ui.x, ui.y) == NULL);
    check_lift(state, &load);
    printf("orders-refused x=%u y=%u menu=%u selection=%u reason=%u wx=%u wy=%u\n",
           ui.x, ui.y, ui.interaction, ui.selection, ui.last_reason, fake_gbdk.window_x,
           fake_gbdk.window_y);
    checkpoint("invalid-drill-and-duplicate-rail-unchanged-during-loaded-haul", state);
    press(J_B);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
}

static void inject_interruptions(const SimState *state) {
    SimLift load = state->lift;
    unsigned fuel = state->fuel_paid, wages = state->wages_paid;
    unsigned cash = state->cash;
    assert(load.load && load.tier == 1 && state->sold == 0);
    printf("inject steam=0 freight=1 ticks=40 load=%u tier=%u\n", load.load, load.tier);
    for (unsigned i = 0; i < 40u; ++i) {
        sim_tick_with_utilities(0, 1);
        check_lift(state, &load);
        assert(!(state->powered & SIM_POWER_LIFT) && !state->power && !state->sold);
        check_material_and_accounts(state);
    }
    assert(state->fuel_paid > fuel && state->wages_paid > wages && state->cash < cash);
    render_frame();
    assert(fake_gbdk.window_tiles[1][0] == ART_HUD_ICON_FIRST + 4u);
    assert(state->demand < 10u);
    check_hud_pair(3, 1, '0', '/');
    check_hud_pair(4, 1, '0' + state->demand, ' ');
    checkpoint("steam-outage-held-lift-and-kept-paying-fuel-and-wages", state);

    SimCart carts[SIM_CART_COUNT];
    memcpy(carts, state->carts, sizeof carts);
    printf("inject steam=1 freight=0 ticks=7 load=%u tier=%u\n", load.load, load.tier);
    for (unsigned i = 0; i < 7u; ++i) {
        sim_tick_with_utilities(1, 0);
        check_lift(state, &load);
        assert(state->powered & SIM_POWER_LIFT);
        assert(memcmp(carts, state->carts, sizeof carts) == 0);
        assert(!state->crane_load && !state->truck_load && !state->sold);
    }
    checkpoint("carrier-interruption-held-freight-with-steam-restored", state);

    printf("restore clocked play steam=1 freight=1\n");
    unsigned start = state->tick;
    bool crane_seen = false, truck_seen = false;
    for (unsigned i = 0; i < 750u && !state->sold; ++i) {
        frame(0);
        if (state->crane_load) {
            crane_seen = true;
            assert(state->crane_tier == load.tier);
        }
        if (state->truck_load) {
            truck_seen = true;
            assert(state->truck_tier == load.tier);
        }
        check_material_and_accounts(state);
    }
    assert(state->tick > start && crane_seen && truck_seen);
    assert(state->sold == load.load && state->revenue == load.load * 5u);
    assert(!state->truck_load && state->truck_away == MINE_TRUCK_AWAY);
    for (unsigned i = 0; i < 120u; ++i) {
        frame(0);
        assert(state->sold == load.load && state->revenue == load.load * 5u);
    }
    checkpoint("same-load-transferred-to-crane-truck-and-sold-once", state);
}

static void paid_order_and_camera(const SimState *state) {
    move_to(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y);
    press(J_A);
    assert(ui_build_kind() == B_TUNNEL);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);

    press(J_A);
    assert(ui_build_kind() == B_LAMP);
    press(J_A);
    press(J_A);
    assert(world_has_lamp(ui.x, ui.y));

    open_build();
    assert(ui_build_kind() == B_RAIL);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_BUILD);
    assert(world_building(ui.x, ui.y) == B_NONE);
    unsigned spent = state->spent;
    unsigned price = sim_build_price(ui.x, ui.y, B_RAIL);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    assert(world_building(ui.x, ui.y) == B_RAIL && state->spent == spent + price);
    checkpoint("pad-confirmed-valid-rail-charged-once", state);

    move_to(ui.x, WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE);
    assert(ui.scroll > 0 && ui.viewport == MINE_VIEWPORT_MIDDLE);
    assert(fake_gbdk.scroll_y == (uint8_t)(ui.scroll * 8u));
    assert(fake_gbdk.window_y == UI_VIEW_ROWS * 8u);
    uint8_t field_scroll = ui.scroll;
    press(J_SELECT);
    assert(ui.interaction == MINE_INTERACTION_DISPATCH && ui.selection == 0);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_STATUS);
    unsigned paused_tick = state->tick;
    for (unsigned i = 0; i < 25u; ++i) frame(0);
    assert(state->tick == paused_tick);
    assert(mine_panel_phase == MINE_PANEL_OPEN);
    assert(fake_gbdk.window_y == UI_VIEW_ROWS * 8u);
    assert(fake_gbdk.window_tiles[0][0] == ART_HUD_ICON_FIRST);
    assert(fake_gbdk.window_tiles[1][0] == ART_HUD_ICON_FIRST + 4u);
    assert(ui.scroll == field_scroll && fake_gbdk.scroll_y == (uint8_t)(field_scroll * 8u));
    printf("status-focus x=%u y=%u scroll=%u selection=%u wy=%u clock_frames=%u\n",
           ui.x, ui.y, ui.scroll, ui.selection, fake_gbdk.window_y, fake_gbdk.frames);
    press(J_B);
    assert(ui.interaction == MINE_INTERACTION_DISPATCH && ui.selection == 0);
    press(J_UP);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD && ui.y == WORLD_SURFACE_Y && ui.scroll == 0);
    assert(fake_gbdk.scroll_y == 0 && fake_gbdk.window_y == UI_VIEW_ROWS * 8u);
    checkpoint("status-held-clock-and-returned-to-surface-viewport", state);
}

static void new_shift_clock(void) {
    uint16_t session, seed;
    const SimState *state = sim_state();
    /* One active frame before the next tick, order a fresh shift. */
    uint16_t start = state->tick;
    while (state->tick == start) frame(0);
    for (unsigned i = 1; i < MINE_FRAMES_PER_TICK; ++i) frame(0);
    press(J_START);
    press(J_DOWN);
    press(J_A);
    press(J_A);
    assert(ui.mode == MINE_MODE_RESTART_CONFIRM);
    session = ui.session;
    seed = state->seed;
    frame(J_A);
    assert(ui.session != session && ui.mode == MINE_MODE_ACTIVE && !state->tick);
    assert(state->seed != seed);
    for (unsigned i = 1; i < MINE_FRAMES_PER_TICK; ++i) {
        frame(0);
        assert(!state->tick);
    }
    frame(0);
    assert(state->tick == 1 && state->sold == 0 && state->extracted == 0);
}

int main(void) {
    const uint32_t boot_frames = 34;
    setvbuf(stdout, NULL, _IOLBF, 0);
    fake_gbdk_reset();
    fake_gbdk.frame_limit = boot_frames;
    fake_gbdk.pad = J_RIGHT;
    mine_cartridge_main();
    assert(fake_gbdk.frames == boot_frames);
    assert(ui.mode == MINE_MODE_TITLE && ui.session == 0u && sim_state()->tick == 0u);
    press(J_A);
    for (unsigned i = 0; i < boot_frames; ++i) frame(J_RIGHT);
    assert(ui.x > SHAFT_X + 1u && ui.x < WORLD_W);
    assert(ui.y == WORLD_SURFACE_Y && ui.interaction == MINE_INTERACTION_FIELD);
    assert(fake_gbdk.bg_writes && fake_gbdk.window_writes);
    printf("scenario=interruption seed=%u boot_frames=%u held_right x=%u\n",
           MINE_DEFAULT_SEED, boot_frames, ui.x);

    const SimState *state = sim_state();
    for (unsigned i = 0; i < 1600u && !state->lift.load; ++i) frame(0);
    assert(state->lift.load == SIM_CART_CAPACITY && !state->sold);
    checkpoint("first-grade-one-load-on-lift", state);
    contested_construction(state);
    inject_interruptions(state);
    paid_order_and_camera(state);
    new_shift_clock();
    return 0;
}
