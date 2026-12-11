#include <string.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "scenario_checks.h"
#include "ui.h"

static void frame(uint8_t pad)
{
    fake_gbdk.pad = pad;
    game_frame();
}

static void press(uint8_t button)
{
    frame(button);
    frame(0);
}

static void target(uint8_t x, uint8_t y)
{
    while (ui.x > x) press(J_LEFT);
    while (ui.x < x) press(J_RIGHT);
    while (ui.y > y) press(J_UP);
    while (ui.y < y) press(J_DOWN);
}

static void focus_kind(uint8_t kind)
{
    uint8_t first = ui.selection;
    while (ui_build_kind() != kind) {
        press(J_DOWN);
        assert(ui.selection != first);
    }
}

static void open_build(void)
{
    uint8_t first = ui.selection;
    /* The focus applies to at most four option rows at once. */
    for (;;) {
        for (uint8_t row = 1u; row + 1u < ui_menu_rows(); ++row) {
            if ((ui_menu_style(row) & UI_ROW_FOCUS) && strcmp(ui_menu_line(row), "BUILD") == 0) {
                press(J_A);
                assert(ui.interaction == MINE_INTERACTION_BUILD);
                return;
            }
        }
        press(J_DOWN);
        assert(ui.selection != first);
    }
}

static void order(uint8_t x, uint8_t kind, bool under_build, bool verify_cancel)
{
    const SimState *state = sim_state();
    target(x, WORLD_FIRST_LEVEL_Y);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    if (under_build) open_build();
    focus_kind(kind);

    uint16_t cash = state->cash, spent = state->spent;
    uint8_t revision = world_render_revision();
    uint8_t price = sim_build_price(x, ui.y, kind);
    MineUi focused = ui;
    press(J_A);
    assert(ui.interaction == (under_build ? MINE_INTERACTION_CONFIRM_BUILD : MINE_INTERACTION_CONFIRM_SITE));
    assert(ui_build_kind() == kind && state->cash == cash && state->spent == spent);
    if (verify_cancel) {
        press(J_B);
        assert(ui.x == focused.x && ui.y == focused.y && ui.selection == focused.selection);
        assert(ui.interaction == focused.interaction && world_render_revision() == revision);
        assert(state->cash == cash && state->spent == spent);
        press(J_A);
    }
    frame(J_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    assert(ui.x == focused.x && ui.y == focused.y && ui.scroll == focused.scroll);
    assert(state->spent == spent + price && state->cash == cash - price);
    assert(world_render_revision() != revision);
    printf("paid x=%u depth=%u kind=%u charge=%u\n", x, ui.y, kind, price);
    check_material_and_accounts(state);
    frame(0);
}

static void extend_west(const SimState *state)
{
    enum { INNER = WORLD_START_DRILL_X, OUTER = 5 };
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    const SimMachine *pilot = sim_machine_at(INNER, y);
    assert(pilot && pilot->connected && world_ore_tier(OUTER, y) == 1u);
    assert(world_rail_kind(INNER, y) == B_NONE);
    order(6, B_TUNNEL, false, false);
    order(OUTER, B_TUNNEL, false, false);
    order(6, B_LAMP, true, false);
    order(INNER, B_RAIL, false, true);
    order(6, B_RAIL, true, false);
    order(OUTER, B_RAIL, true, false);

    assert(sim_machine_at(INNER, y) == pilot && world_building(INNER, y) == B_DRILL);
    assert(world_rail_kind(INNER, y) == B_RAIL && world_rail_connected(OUTER, y));
    assert(world_building(OUTER, y) == B_RAIL && world_has_lamp(6, y));
    order(OUTER, B_DRILL, true, true);
    assert(world_building(OUTER, y) == B_DRILL && world_rail_kind(OUTER, y) == B_RAIL);
    const SimMachine *outer = sim_machine_at(OUTER, y);
    assert(outer && outer != pilot && outer->connected && pilot->connected);
    checkpoint("two-layered-west-drills", state);
}

static void haul_from_both(const SimState *state)
{
    enum { INNER = WORLD_START_DRILL_X, OUTER = 5 };
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    uint8_t previous_load[SIM_CART_COUNT] = {0};
    uint8_t pickup_mask = 0, cart_id = SIM_CART_COUNT, outer_load = 0;
    uint16_t sold_at_lift = 0, revenue_at_lift = 0;
    bool crossed_inner = false, lifted = false, craned = false, trucked = false;

    for (unsigned i = 0; i < 5500u; ++i) {
        frame(0);
        check_material_and_accounts(state);
        for (uint8_t c = 0; c < SIM_CART_COUNT; ++c) {
            const SimCart *cart = &state->carts[c];
            if (cart->y == y && cart->phase == MINE_FREIGHT_OUTBOUND &&
                cart->x == INNER && state->machines[cart->target].x == OUTER) {
                crossed_inner = true;
            }
            if (cart->y == y && cart->load && !previous_load[c]) {
                const SimMachine *source = &state->machines[cart->target];
                assert(source->y == y && cart->x == source->x + 1u);
                assert(source->x == INNER || source->x == OUTER);
                if (cart_id == SIM_CART_COUNT) cart_id = c;
                assert(c == cart_id);
                pickup_mask |= source->x == INNER ? 1u : 2u;
                if (!outer_load && source->x == OUTER) outer_load = cart->load;
                printf("pickup x=%u depth=%u cart=%u dock=%u load=%u tick=%u\n",
                       source->x, y, c, cart->x, cart->load, state->tick);
            }
            if (!lifted && outer_load && c == cart_id && previous_load[c] && !cart->load) {
                assert(state->lift.y == y && state->lift.load == outer_load);
                assert(state->lift.tier == 1u && !state->crane_load && !state->truck_load);
                lifted = true;
                sold_at_lift = state->sold;
                revenue_at_lift = state->revenue;
            }
            previous_load[c] = cart->load;
        }
        if (lifted) {
            craned |= state->crane_load != 0u;
            trucked |= state->truck_load != 0u;
            if (state->sold > sold_at_lift) break;
        }
    }

    assert(crossed_inner && pickup_mask == 3u && lifted && craned && trucked);
    assert(state->sold == sold_at_lift + outer_load);
    assert(state->revenue == revenue_at_lift + 5u * outer_load);
    assert(fake_gbdk.bg_tiles[y][INNER] == ART_TRACK_DRILL);
    assert(fake_gbdk.bg_tiles[y][OUTER] == ART_TRACK_DRILL);
    checkpoint("same-cart-loaded-both-drills-and-sold-ore", state);
}

static void haul_over_fast_track(const SimState *state)
{
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    uint16_t cash = state->cash, spent = state->spent;
    uint8_t price = sim_research_cost(SIM_HAULAGE);
    press(J_SELECT);
    press(J_DOWN);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_RESEARCH && ui.selection == SIM_HAULAGE);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH);
    press(J_A);
    assert(ui.interaction == MINE_INTERACTION_RESEARCH && (state->tech & TECH_FAST_CART));
    assert(state->cash == cash - price && state->spent == spent + price);
    press(J_B);
    press(J_B);

    order(WORLD_START_DRILL_X, B_FAST_CART, false, false);
    assert(world_building(WORLD_START_DRILL_X, y) == B_DRILL);
    assert(world_rail_kind(WORLD_START_DRILL_X, y) == B_FAST_CART);
    for (unsigned i = 0; i < 2600u; ++i) {
        frame(0);
        check_material_and_accounts(state);
        const SimCart *cart = &state->carts[0];
        if (cart->y == y && cart->phase == MINE_FREIGHT_OUTBOUND &&
            cart->x == WORLD_START_DRILL_X && state->machines[cart->target].x == 5u) {
            assert(cart->timer == 2u || cart->timer == 1u);
            assert(fake_gbdk.bg_tiles[y][WORLD_START_DRILL_X] == ART_FAST_TRACK_DRILL);
            checkpoint("outer cart crosses track upgraded under the pilot drill", state);
            return;
        }
    }
    assert(0 && "outer cart did not cross upgraded track");
}

void mine_cartridge_main(void);

int main(void)
{
    fake_gbdk_reset();
    fake_gbdk.frame_limit = 1;
    mine_cartridge_main();
    assert(ui.mode == MINE_MODE_TITLE && ui.session == 0u);
    press(J_A);
    const SimState *state = sim_state();
    assert(state->seed == MINE_DEFAULT_SEED);

    /* Finance the extension with the pilot instead of injecting cash. */
    for (unsigned i = 0; i < 3500u && state->sold < 12u; ++i) frame(0);
    assert(state->sold == 12u && state->cash > SIM_CASH_RESERVE);
    extend_west(state);
    haul_from_both(state);
    haul_over_fast_track(state);
    return 0;
}
