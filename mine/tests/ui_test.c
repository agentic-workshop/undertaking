#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "sim_internal.h"
#include "ui.h"

#define TEST_SEED 0x1234u

static void tap(uint8_t buttons)
{
    ui_input(buttons);
    ui_input(0);
}

static void repeat(uint8_t button, uint8_t count)
{
    while (count--) tap(button);
}

static void start(void)
{
    sim_init(TEST_SEED);
    ui_init();
}

static void lines(const char *title)
{
    uint8_t row;
    uint8_t rows = ui_menu_rows();

    assert(rows && rows <= UI_VIEW_ROWS);
    assert(!strcmp(ui_menu_line(0), title));
    for (row = 0; row < rows; ++row) {
        assert(strlen(ui_menu_line(row)) <= UI_MENU_WIDTH);
    }
    assert(!*ui_menu_line(rows));
}

static void close_context(void)
{
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    tap(UI_B);
    assert(ui.interaction == MINE_INTERACTION_FIELD && !ui_paused());
}

static void enter_build(void)
{
    tap(UI_A);
    tap(UI_DOWN);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_BUILD);
    lines("BUILD          PRICE");
}

static void enter_research(void)
{
    tap(UI_A);
    repeat(UI_DOWN, 2);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_RESEARCH);
    lines("RESEARCH       PRICE");
}

static void viewport_and_pause(void)
{
    SimState before;
    uint8_t y;

    start();
    before = *sim_state();
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y && ui.scroll == 0);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.viewport == MINE_VIEWPORT_TOP);
    assert(!ui_paused() && ui_menu_rows() == 0);
    tap(UI_B);
    repeat(UI_LEFT, WORLD_W);
    assert(ui.x == 0);
    repeat(UI_RIGHT, WORLD_W);
    assert(ui.x == WORLD_W - 1u);
    repeat(UI_UP, WORLD_H);
    assert(ui.y == 0 && ui.scroll == 0);

    for (y = 1; y < WORLD_H; ++y) {
        uint8_t expected = y >= UI_VIEW_ROWS ? y - (UI_VIEW_ROWS - 1u) : 0;
        tap(UI_DOWN);
        assert(ui.y == y && ui.scroll == expected);
        if (!expected) assert(ui.viewport == MINE_VIEWPORT_TOP);
        else if (expected == WORLD_H - UI_VIEW_ROWS) assert(ui.viewport == MINE_VIEWPORT_BOTTOM);
        else assert(ui.viewport == MINE_VIEWPORT_MIDDLE);
    }
    tap(UI_DOWN);
    assert(ui.y == WORLD_H - 1u && ui.scroll == WORLD_H - UI_VIEW_ROWS);

    tap(UI_START);
    assert(ui.mode == MINE_MODE_PAUSED && ui_paused());
    lines("SHIFT PAUSED");
    assert(!strcmp(ui_menu_line(1), "SEED 1234"));
    tap(UI_LEFT);
    tap(UI_DOWN);
    assert(!strcmp(ui_menu_line(4), "> NEW SHIFT"));
    tap(UI_UP);
    tap(UI_START);
    assert(!ui_paused() && ui.y == WORLD_H - 1u);

    repeat(UI_UP, WORLD_H);
    assert(ui.y == 0 && ui.scroll == 0 && ui.viewport == MINE_VIEWPORT_TOP);
    repeat(UI_DOWN, WORLD_H);
    tap(UI_SELECT);
    assert(ui.selection == 4u && ui_paused());
    tap(UI_DOWN);
    tap(UI_A);
    assert(!ui_paused() && ui.scroll == 0 && ui.viewport == MINE_VIEWPORT_TOP);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    assert(!strcmp(ui_notice(), "AT SURFACE"));
    assert(!memcmp(sim_state(), &before, sizeof before));
}

static void inspect_current(const char *facility, const char *load, const char *availability)
{
    tap(UI_A);
    lines("SITE ORDERS");
    tap(UI_A);
    lines("SITE INSPECTION");
    assert(!strcmp(ui_menu_line(3), facility));
    assert(!strncmp(ui_menu_line(7), load, strlen(load)));
    assert(!strcmp(ui_menu_line(8), availability));
    tap(UI_UP);
    assert(ui.interaction == MINE_INTERACTION_INSPECT);
    tap(UI_B);
    close_context();
}

static void information_and_navigation(void)
{
    start();
    inspect_current("LIFT", "LIFT LOAD ", "");
    repeat(UI_RIGHT, WORLD_TRUCK_X - SHAFT_X);
    inspect_current("TRUCK", "TRUCK LOAD ", "");
    tap(UI_RIGHT);
    inspect_current("CLEAR", "", "");
    repeat(UI_LEFT, WORLD_TRUCK_X + 1u - WORLD_START_BOILER_X);
    inspect_current("BOILER", "ORE HELD ", "NO STEAM");
    mine_sim.machines[0].powered = 1;
    inspect_current("BOILER", "ORE HELD ", "STEAM AVAILABLE");
    mine_sim.cash = 100;
    mine_sim.tech |= TECH_ARC;
    assert(sim_build(13u, WORLD_FIRST_LEVEL_Y, B_TURRET) == P_OK);
    assert(sim_build(13u, WORLD_FIRST_LEVEL_Y, B_ARC) == P_OK);
    repeat(UI_RIGHT, 14u - WORLD_START_BOILER_X);
    repeat(UI_DOWN, WORLD_FIRST_LEVEL_Y - WORLD_SURFACE_Y);
    inspect_current("ARC CAPACITOR", "", "PART OF ARC TURRET");

    tap(UI_SELECT);
    assert(!strcmp(ui_menu_line(5), "> MINE STATUS"));
    tap(UI_A);
    lines("MINE STATUS");
    assert(!strcmp(ui_menu_line(12), "HOSTILES 0"));
    assert(!strcmp(ui_menu_line(6), "DEBT 0 CREW OFF"));
    mine_sim.cash = UINT16_MAX;
    mine_sim.crew = 1;
    mine_sim.enemies[0].kind = SIM_THREAT_FUNGUS;
    assert(!strcmp(ui_menu_line(1), "CASH 65535"));
    assert(!strcmp(ui_menu_line(6), "DEBT 0 CREW ON"));
    assert(!strcmp(ui_menu_line(12), "HOSTILES 1"));
    tap(UI_B);
    assert(ui.selection == 4u);
    repeat(UI_DOWN, 2);
    tap(UI_A);
    assert(ui.mode == MINE_MODE_PAUSED);
    tap(UI_A);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_CONTEXT);
    tap(UI_DOWN);
    tap(UI_DOWN);
    assert(ui.selection == 0);
    tap(UI_UP);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
}

static void construction_orders(void)
{
    const uint8_t rail_x = SHAFT_X + 1u;
    const uint8_t rail_y = WORLD_FIRST_LEVEL_Y;
    uint16_t cash;
    uint16_t spent;

    start();
    cash = sim_state()->cash;
    enter_build();
    tap(UI_A);
    assert(ui.last_reason == P_SHAFT);
    assert(!strcmp(ui_menu_line(B_COUNT), "SHAFT RESERVED"));
    tap(UI_UP);
    assert(!strcmp(ui_menu_line(B_COUNT), "NEEDS ARMOUR"));
    tap(UI_A);
    assert(ui.last_reason == P_LOCKED);
    tap(UI_DOWN);
    assert(ui.selection == 0);
    tap(UI_B);
    assert(ui.selection == 1);
    close_context();

    tap(UI_RIGHT | UI_DOWN);
    repeat(UI_DOWN, rail_y - WORLD_SURFACE_Y - 1u);
    assert(ui.x == rail_x && ui.y == rail_y);
    enter_build();
    tap(UI_DOWN);
    assert(strlen(ui_menu_line(B_RAIL)) > 0 && ui_menu_line(B_RAIL)[0] == '>');
    assert(!strcmp(ui_menu_line(B_COUNT), "SITE READY"));
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_BUILD);
    lines("CONFIRM ORDER");
    assert(!strcmp(ui_menu_line(1), "RAIL"));
    assert(!strcmp(ui_menu_line(2), "PRICE 4"));
    assert(sim_state()->cash == cash && world_building(rail_x, rail_y) == B_NONE);
    tap(UI_DOWN);
    assert(ui.selection == B_RAIL - 1u);
    tap(UI_A | UI_B);
    assert(ui.interaction == MINE_INTERACTION_BUILD && ui.selection == B_RAIL - 1u);
    assert(sim_state()->cash == cash && world_building(rail_x, rail_y) == B_NONE);

    tap(UI_A);
    assert(sim_build(rail_x, rail_y, B_RAIL) == P_OK);
    spent = sim_state()->spent;
    tap(UI_A);
    assert(ui.last_reason == P_OCCUPIED && sim_state()->spent == spent);
    assert(!strcmp(ui_menu_line(4), "OCCUPIED"));
    tap(UI_B);
    tap(UI_B);
    close_context();

    start();
    tap(UI_RIGHT);
    repeat(UI_DOWN, rail_y - WORLD_SURFACE_Y);
    enter_build();
    tap(UI_DOWN);
    tap(UI_A);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD && !ui_paused());
    assert(world_building(rail_x, rail_y) == B_RAIL);
    assert(sim_state()->cash == cash - sim_build_cost(B_RAIL));
    assert(!strcmp(ui_notice(), "BUILT"));
}

static void research_orders(void)
{
    uint16_t cash;
    uint16_t paid;

    start();
    cash = sim_state()->cash;
    enter_research();
    assert(!strcmp(ui_menu_line(SIM_RESEARCH_COUNT + 1u), "AVAILABLE"));
    tap(UI_UP);
    assert(ui.selection == SIM_GUNNERY);
    assert(!strcmp(ui_menu_line(SIM_RESEARCH_COUNT + 1u), "NEEDS EXTRACTION"));
    tap(UI_UP);
    tap(UI_A);
    assert(ui.last_reason == P_LOCKED);
    assert(!strcmp(ui_menu_line(SIM_RESEARCH_COUNT + 1u), "NEEDS HAULAGE"));
    tap(UI_UP);
    tap(UI_UP);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH);
    lines("CONFIRM ORDER");
    assert(!strcmp(ui_menu_line(1), "HAULAGE"));
    assert(!strcmp(ui_menu_line(2), "PRICE 18"));
    tap(UI_B);
    assert(sim_state()->tech == 0 && sim_state()->cash == cash);
    tap(UI_A);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_RESEARCH && ui.selection == SIM_HAULAGE);
    assert(sim_state()->tech & TECH_FAST_CART);
    assert(!strcmp(ui_menu_line(SIM_RESEARCH_COUNT + 1u), "ALREADY KNOWN"));
    assert(!strcmp(ui_notice(), "RESEARCH COMPLETE"));
    tap(UI_DOWN);
    tap(UI_A);
    assert(ui.last_reason == P_FUNDS);
    assert(!strcmp(ui_menu_line(SIM_RESEARCH_COUNT + 1u), "LOW CASH"));
    tap(UI_B);
    assert(ui.selection == 2);
    close_context();

    start();
    enter_research();
    tap(UI_A);
    assert(sim_research(SIM_HAULAGE) == P_OK);
    paid = sim_state()->spent;
    tap(UI_A);
    assert(ui.last_reason == P_OCCUPIED && sim_state()->spent == paid);
    assert(!strcmp(ui_menu_line(4), "ALREADY KNOWN"));
}

static void repair_orders(void)
{
    uint8_t damage = 4;
    uint16_t cash;
    uint8_t price;

    start();
    cash = sim_state()->cash;
    tap(UI_A);
    repeat(UI_DOWN, 3);
    tap(UI_A);
    assert(ui.last_reason == P_OCCUPIED);
    assert(!strcmp(ui_menu_line(9), "NO DAMAGE"));
    close_context();
    tap(UI_LEFT);
    tap(UI_A);
    repeat(UI_DOWN, 3);
    tap(UI_A);
    assert(ui.last_reason == P_KIND);
    assert(!strcmp(ui_menu_line(9), "NO EQUIPMENT"));
    close_context();
    tap(UI_RIGHT);

    /* Inject isolated damage so the same transactional UI runs as on hardware. */
    mine_sim.lift.hp -= damage;
    price = sim_repair_cost(SHAFT_X, WORLD_SURFACE_Y);
    tap(UI_A);
    repeat(UI_DOWN, 3);
    lines("SITE ORDERS");
    assert(!strcmp(ui_menu_line(9), "REPAIR AVAILABLE"));
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_REPAIR);
    lines("CONFIRM ORDER");
    tap(UI_B);
    assert(sim_state()->lift.hp == sim_state()->lift.max_hp - damage);
    assert(sim_state()->cash == cash && ui.selection == 3u);

    tap(UI_A);
    assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
    tap(UI_A);
    assert(ui.last_reason == P_OCCUPIED && sim_state()->cash == cash - price);
    assert(!strcmp(ui_menu_line(4), "NO DAMAGE"));
    tap(UI_B);
    mine_sim.lift.hp -= damage;
    tap(UI_A);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD && !ui_paused());
    assert(sim_state()->lift.hp == sim_state()->lift.max_hp);
    assert(sim_state()->cash == cash - 2u * price);
    assert(!strcmp(ui_notice(), "REPAIRED"));
}

static void new_shift(void)
{
    SimState before;
    uint8_t session;

    start();
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL) == P_OK);
    before = *sim_state();
    session = ui.session;
    tap(UI_SELECT);
    tap(UI_START);
    tap(UI_DOWN);
    tap(UI_A);
    assert(ui.mode == MINE_MODE_SEED_EDITOR && ui_paused());
    lines("SET MINE SEED");
    assert(!strcmp(ui_menu_line(1), "SEED 1234"));
    tap(UI_LEFT);
    tap(UI_DOWN);
    assert(!strcmp(ui_menu_line(1), "SEED 1233"));
    tap(UI_RIGHT);
    tap(UI_UP);
    assert(!strcmp(ui_menu_line(1), "SEED 2233"));
    tap(UI_START);
    assert(ui.mode == MINE_MODE_SEED_EDITOR);
    tap(UI_A);
    lines("START NEW SHIFT?");
    tap(UI_DOWN);
    assert(ui.mode == MINE_MODE_RESTART_CONFIRM && ui.session == session);
    tap(UI_B);
    tap(UI_B);
    tap(UI_B);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_CONTEXT);
    assert(!memcmp(sim_state(), &before, sizeof before));
    close_context();

    tap(UI_START);
    tap(UI_DOWN);
    tap(UI_A);
    tap(UI_RIGHT);
    tap(UI_UP);
    tap(UI_A);
    assert(sim_state()->seed == TEST_SEED);
    tap(UI_A);
    assert(!ui_paused() && ui.session == (uint8_t)(session + 1u));
    assert(sim_state()->seed == 0x1334u && sim_state()->cash == SIM_START_CASH);
    assert(world_building(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y) == B_NONE);
    assert(!strcmp(ui_notice(), "NEW SHIFT"));
}

int main(void)
{
    viewport_and_pause();
    information_and_navigation();
    construction_orders();
    research_orders();
    repair_orders();
    new_shift();
    puts("PASS controller menus, viewport and atomic build/research/repair/shift orders");
    return 0;
}
