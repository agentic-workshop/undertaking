#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sim_internal.h"
#include "ui.h"

#define TEST_SEED 0x1234u

static void tap(uint8_t button)
{
    ui_input(button);
    ui_input(0);
}

static void reach(uint8_t x, uint8_t y)
{
    assert(!ui_paused());
    while (ui.x > x) tap(UI_LEFT);
    while (ui.x < x) tap(UI_RIGHT);
    while (ui.y > y) tap(UI_UP);
    while (ui.y < y) tap(UI_DOWN);
}

static void start(void)
{
    sim_init(TEST_SEED);
    ui_init();
}

static void pane(const char *title, uint8_t rows)
{
    char positioned[UI_MENU_WIDTH + 1u];
    uint8_t row;

    assert(ui_paused() && ui_menu_rows() == rows && rows <= UI_MENU_MAX_ROWS);
    assert(ui.y >= ui.scroll && ui.y - ui.scroll < UI_VIEW_ROWS);
    if (ui.mode == MINE_MODE_ACTIVE &&
        (ui.interaction == MINE_INTERACTION_CONTEXT || ui.interaction == MINE_INTERACTION_BUILD)) {
        snprintf(positioned, sizeof positioned, "%-17sX %u DEPTH %u", title, ui.x, ui.y);
        title = positioned;
    }
    assert(!strcmp(ui_menu_line(0), title));
    assert(ui_menu_style(0) == UI_ROW_TITLE);
    assert(ui_menu_style(rows - 1u) & UI_ROW_GUIDE);
    for (row = 0; row < rows; ++row) assert(strlen(ui_menu_line(row)) <= UI_MENU_WIDTH);
    assert(!*ui_menu_line(rows) && !ui_menu_style(rows));
}

static void label(uint8_t row, const char *name, uint8_t cost)
{
    char formatted[UI_MENU_WIDTH + 1u];
    if (cost) {
        snprintf(formatted, sizeof formatted, "%-*s$%u",
                 (int)UI_MENU_WIDTH - (cost < 10u ? 2 : cost < 100u ? 3 : 4), name, cost);
        assert(!strcmp(ui_menu_line(row), formatted));
    } else {
        assert(!strcmp(ui_menu_line(row), name));
    }
}

static void focused(uint8_t row, const char *name, uint8_t cost)
{
    assert(ui_menu_style(row) & UI_ROW_FOCUS);
    label(row, name, cost);
}

static void denial(uint8_t reason, const char *message)
{
    uint8_t row = ui_menu_rows() - 1u;
    tap(UI_A);
    if (ui.last_reason != reason || strcmp(ui_menu_line(row), message))
        fprintf(stderr, "Expected denial %s, got %u with %s\n", message, ui.last_reason, ui_menu_line(row));
    assert(ui.last_reason == reason);
    assert(ui_menu_style(row) & UI_ROW_DENIED);
    assert(!strcmp(ui_menu_line(row), message));
}

static void commit_site(uint8_t kind, const char *name)
{
    uint8_t price = sim_build_price(ui.x, ui.y, kind);
    uint16_t cash = sim_state()->cash;
    uint16_t spent = sim_state()->spent;
    assert(ui_build_kind() == kind);
    focused(1u, name, price);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    pane("PLACE ORDER?", kind == B_TUNNEL ? 5u : 4u);
    label(1u, name, price);
    assert(sim_state()->cash == cash && sim_state()->spent == spent);
    tap(UI_A);
    assert(!ui_paused());
    assert(sim_state()->cash == cash - price && sim_state()->spent == spent + price);
}

static void select_last(void)
{
    tap(UI_UP);
}

static void viewport(void)
{
    SimState before;
    uint8_t y;

    start();
    before = *sim_state();
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y && ui.scroll == 0);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.viewport == MINE_VIEWPORT_TOP);
    assert(!ui_paused() && ui_menu_rows() == 0);
    tap(UI_B);
    reach(0, 0);
    tap(UI_LEFT | UI_UP);
    assert(ui.x == 0 && ui.y == 0);
    reach(WORLD_W - 1u, 0);
    tap(UI_RIGHT);
    assert(ui.x == WORLD_W - 1u);

    for (y = 1u; y < WORLD_H; ++y) {
        uint8_t expected = y >= UI_VIEW_ROWS ? y - (UI_VIEW_ROWS - 1u) : 0;
        tap(UI_DOWN);
        assert(ui.y == y && ui.scroll == expected);
        if (!expected) assert(ui.viewport == MINE_VIEWPORT_TOP);
        else if (expected == WORLD_H - UI_VIEW_ROWS) assert(ui.viewport == MINE_VIEWPORT_BOTTOM);
        else assert(ui.viewport == MINE_VIEWPORT_MIDDLE);
    }
    tap(UI_DOWN);
    assert(ui.y == WORLD_H - 1u && ui.scroll == WORLD_H - UI_VIEW_ROWS);
    tap(UI_A);
    pane("ROCK", 3u);
    focused(1u, "INFO", 0);
    assert(ui.scroll == WORLD_H - UI_VIEW_ROWS);
    tap(UI_A);
    pane("ROCK", 4u);
    assert(ui.scroll == WORLD_H - UI_VIEW_ROWS && ui.viewport == MINE_VIEWPORT_BOTTOM);
    tap(UI_B);
    focused(1u, "INFO", 0);
    tap(UI_B);
    assert(!ui_paused() && ui.scroll == WORLD_H - UI_VIEW_ROWS);

    tap(UI_START);
    pane("SHIFT PAUSED", 6u);
    focused(1u, "RESUME", 0);
    label(3u, "INFO / CODEX", 0);
    label(4u, "SEED 1234", 0);
    tap(UI_DOWN);
    focused(2u, "NEW SHIFT", 0);
    tap(UI_START);
    assert(!ui_paused() && ui.y == WORLD_H - 1u);
    reach(ui.x, 0);
    assert(ui.scroll == 0 && ui.viewport == MINE_VIEWPORT_TOP);
    reach(ui.x, WORLD_H - 1u);
    tap(UI_SELECT);
    pane("MINE OFFICE", 5u);
    focused(1u, "ECONOMY", 0);
    tap(UI_UP);
    focused(3u, "SURFACE", 0);
    tap(UI_A);
    assert(!ui_paused() && ui.scroll == 0 && ui.viewport == MINE_VIEWPORT_TOP);
    assert(ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
    assert(!strcmp(ui_notice(), "AT SURFACE"));
    assert(!memcmp(sim_state(), &before, sizeof before));
}

static void codex_navigation(void)
{
    static const char *const titles[] = {
        "CODEX / CASH AND ORE", "CODEX / CREW AND THREATS",
        "CODEX / STEAM AND FUEL", "CODEX / DEPTH AND TRUCK", "CODEX / RESERVE",
        "CODEX / CREDIT", "CODEX / RECOVERY", "CODEX / PLACEMENT", "CODEX / FREIGHT"
    };
    char heading[UI_MENU_WIDTH + 1u];
    MineUi field, site;

    start();
    reach(WORLD_W - 1u, WORLD_H - 1u);
    field = ui;
    tap(UI_A);
    site = ui;
    tap(UI_START);
    tap(UI_UP);
    focused(3u, "INFO / CODEX", 0);
    tap(UI_A);
    assert(ui.mode == MINE_MODE_CODEX);
    tap(UI_LEFT);
    for (unsigned page = 0; page < sizeof titles / sizeof *titles; ++page) {
        snprintf(heading, sizeof heading, "%-27s%u/9", titles[page], page + 1u);
        pane(heading, UI_MENU_MAX_ROWS);
        label(5u, "L/R PAGE   B BACK   START EXIT", 0);
        tap(UI_RIGHT);
    }
    pane(heading, UI_MENU_MAX_ROWS);
    tap(UI_LEFT);
    assert(!strcmp(ui_menu_line(0), "CODEX / PLACEMENT          8/9"));
    tap(UI_A | UI_SELECT | UI_DOWN);
    assert(!strcmp(ui_menu_line(0), "CODEX / PLACEMENT          8/9"));
    tap(UI_B);
    pane("SHIFT PAUSED", 6u);
    focused(3u, "INFO / CODEX", 0);
    tap(UI_A);
    pane("CODEX / CASH AND ORE       1/9", UI_MENU_MAX_ROWS);
    tap(UI_START);
    assert(!memcmp(&ui, &site, sizeof ui));
    tap(UI_B);
    assert(!memcmp(&ui, &field, sizeof ui));
}

static void information(void)
{
    start();
    tap(UI_A);
    pane("LIFT", 4u);
    denial(P_LOCKED, "NEEDS ARMOUR RESEARCH");
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    select_last();
    focused(2u, "INFO", 0);
    tap(UI_A);
    pane("LIFT", 6u);
    label(4u, "ORE LOAD 0", 0);
    tap(UI_B);
    focused(2u, "INFO", 0);
    tap(UI_B);

    reach(WORLD_TRUCK_X, WORLD_SURFACE_Y);
    tap(UI_A);
    pane("TRUCK", 3u);
    tap(UI_A);
    pane("TRUCK", 5u);
    label(3u, "ORE LOAD 0", 0);
    tap(UI_SELECT);
    pane("MINE OFFICE", 5u);
    tap(UI_SELECT);
    assert(!ui_paused());

    reach(WORLD_START_BOILER_X, WORLD_SURFACE_Y);
    tap(UI_A);
    pane("BOILER", 3u);
    tap(UI_A);
    label(2u, "SURFACE / SHELTERED", 0);
    label(3u, "HP 16/16         STEAM 8", 0);
    label(4u, "COAL TICKS 0     STANDBY", 0);
    tap(UI_B);
    tap(UI_B);

    tap(UI_SELECT);
    pane("MINE OFFICE", 5u);
    label(2u, "RESEARCH", 0);
    tap(UI_A);
    pane("MINE STATUS                1/2", 6u);
    label(1u, "CASH $44         FUEL 0", 0);
    label(2u, "STEAM 0/0        CREW OFF", 0);
    label(3u, "WAVE 0           HOSTILES 0", 0);
    label(4u, "LIFT LOAD 0      TRUCK LOAD 0", 0);
    tap(UI_RIGHT);
    pane("ACCOUNTS  TILL $44         2/2", 6u);
    label(1u, "ORE SOLD 0      SALVAGE $0", 0);
    label(2u, "ORE SALES $0     WAGES $0", 0);
    label(3u, "COAL PAID $0     ORDERS $0", 0);
    label(4u, "DEBT $0 KEEP $24 SPEND $20", 0);
    mine_sim.debt = 2u;
    label(4u, "DEBT $2 KEEP $24 SPEND $0", 0);
    mine_sim.debt = 0;
    mine_sim.sold = UINT16_MAX;
    mine_sim.salvage = UINT16_MAX;
    mine_sim.revenue = UINT16_MAX;
    mine_sim.wages_paid = UINT16_MAX;
    mine_sim.fuel_paid = UINT16_MAX;
    mine_sim.spent = UINT16_MAX;
    label(1u, "ORE SOLD 65535  SALVAGE $65535", 0);
    label(2u, "ORE SALES $65535 WAGES $65535", 0);
    label(3u, "COAL PAID $65535 ORDERS $65535", 0);
    tap(UI_RIGHT);
    tap(UI_LEFT);
    pane("ACCOUNTS  TILL $44         2/2", 6u);
    tap(UI_B);
    focused(1u, "ECONOMY", 0);
    tap(UI_B);
    assert(!ui_paused());
}

static void boiler_information(void)
{
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    const uint8_t x = SHAFT_X + 3u;
    SimMachine *plant;
    uint8_t cell;

    start();
    mine_sim.cash = 100u;
    reach(WORLD_START_BOILER_X - 1u, WORLD_SURFACE_Y);
    tap(UI_A);
    tap(UI_A);
    tap(UI_A);
    label(1u, "SHELTERED BOILER 8 STEAM", 22u);
    tap(UI_B);
    tap(UI_B);
    tap(UI_B);

    for (cell = SHAFT_X + 1u; cell <= x; ++cell)
        assert(sim_build(cell, y, B_TUNNEL) == P_OK);
    assert(sim_build(x, y, B_LAMP) == P_OK);
    reach(x, y);
    tap(UI_A);
    tap(UI_A);
    tap(UI_UP);
    assert(ui_build_kind() == B_BOILER);
    tap(UI_A);
    label(1u, "EXPOSED BOILER 10 STEAM", 22u);
    tap(UI_A);
    assert(!ui_paused());
    plant = &mine_sim.machines[mine_sim.machine_count - 1u];
    assert(plant->kind == B_BOILER && plant->x == x && plant->y == y);

    tap(UI_A);
    select_last();
    tap(UI_A);
    pane("BOILER", 6u);
    label(2u, "GALLERY / EXPOSED", 0);
    label(3u, "HP 16/16         STEAM 10", 0);
    label(4u, "COAL TICKS 0     STANDBY", 0);

    mine_sim.machines[0].hp = 0;
    sim_tick_with_utilities(0, 1);
    label(4u, "COAL TICKS 31    STEAM CUT", 0);
    sim_tick();
    label(4u, "COAL TICKS 30    FIRING", 0);

    plant->timer = 0;
    mine_sim.cash = 0;
    mine_sim.debt = 48u;
    sim_tick();
    label(4u, "COAL TICKS 0     NO COAL", 0);
    plant->hp = 0;
    label(3u, "HP 0/16          STEAM 10", 0);
    label(4u, "COAL TICKS 0     DISABLED", 0);
}

static void excavation_and_build(void)
{
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    const uint8_t rail = SHAFT_X + 1u;
    const uint8_t drill = WORLD_BACKUP_DRILL_X;
    uint8_t price;
    uint16_t cash;

    start();
    mine_sim.cash = 500u;
    reach(SHAFT_X, y);
    tap(UI_A);
    pane("SHAFT TIP", 4u);
    commit_site(B_SINK, "SINK");
    assert(world_shaft_bottom() == y + WORLD_SINK_STEP);
    assert(!strcmp(ui_notice(), "SHAFT DEEPER"));

    reach(rail, y);
    tap(UI_A);
    pane("DIG FACE", 4u);
    tap(UI_A);
    tap(UI_A | UI_B);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && !ui.selection);
    assert(world_terrain(rail, y) == TERRAIN_ROCK);
    commit_site(B_TUNNEL, "TUNNEL");
    assert(world_terrain(rail, y) == TERRAIN_AIR);
    assert(!strcmp(ui_notice(), "TUNNEL OPEN"));

    reach(drill, y);
    tap(UI_A);
    commit_site(B_TUNNEL, "TUNNEL");

    reach(rail, y);
    tap(UI_A);
    pane("DARK GALLERY", 5u);
    assert(ui_build_kind() == B_LAMP);
    tap(UI_DOWN);
    focused(2u, "BUILD", 0);
    tap(UI_A);
    pane("BUILD", 3u);
    denial(P_DARK, "NEEDS A LAMP");
    tap(UI_B);
    focused(2u, "BUILD", 0);
    tap(UI_UP);
    commit_site(B_LAMP, "LAMP");
    assert(world_has_lamp(rail, y) && world_is_lit(drill, y));
    assert(!strcmp(ui_notice(), "LAMP LIT"));

    tap(UI_A);
    pane("GALLERY", 4u);
    tap(UI_A);
    pane("BUILD", 3u);
    price = sim_build_price(rail, y, B_RAIL);
    focused(1u, "RAIL", price);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_BUILD && ui_build_kind() == B_RAIL);
    label(1u, "RAIL", price);
    cash = sim_state()->cash;
    tap(UI_SELECT);
    pane("MINE OFFICE", 5u);
    tap(UI_SELECT);
    assert(!ui_paused() && sim_state()->cash == cash && world_building(rail, y) == B_NONE);
    tap(UI_A);
    tap(UI_A);
    tap(UI_A);
    tap(UI_A);
    assert(!ui_paused() && sim_state()->cash == cash - price && world_building(rail, y) == B_RAIL);
    assert(!strcmp(ui_notice(), "BUILT"));

    tap(UI_A);
    pane("RAIL", 4u);
    denial(P_LOCKED, "NEEDS HAULAGE RESEARCH");
    tap(UI_B);

    reach(drill, y);
    tap(UI_A);
    tap(UI_A);
    assert(ui_build_kind() == B_DRILL);
    focused(1u, "DRILL", sim_build_price(drill, y, B_DRILL));
    tap(UI_A);
    tap(UI_B);
    assert(ui.interaction == MINE_INTERACTION_BUILD && ui.selection == 0u);
    tap(UI_A);
    tap(UI_A);
    assert(world_building(drill, y) == B_DRILL && !ui_paused());
    tap(UI_A);
    pane("DRILL", 6u);
    denial(P_LOCKED, "NEEDS EXTRACTION RESEARCH");
    tap(UI_B);
}

static void scrolling_options(void)
{
    uint8_t x;
    uint8_t y = WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE;

    start();
    mine_sim.cash = 1000u;
    while (world_shaft_bottom() < y) assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    for (x = SHAFT_X + 1u; x <= WORLD_GALLERY_RIGHT; ++x) {
        assert(sim_build(x, y, B_TUNNEL) == P_OK);
        if (world_ore_tier(x, y) > 1u && x > SHAFT_X + 1u) break;
    }
    assert(x <= WORLD_GALLERY_RIGHT);
    assert(sim_build(x - 1u, y, B_LAMP) == P_OK);

    reach(x, y);
    tap(UI_A);
    pane("GALLERY", 4u);
    tap(UI_A);
    pane("BUILD", 6u);
    assert((ui_menu_style(1u) & (UI_ROW_THUMB | UI_ROW_SCROLL)) == (UI_ROW_THUMB | UI_ROW_SCROLL));
    tap(UI_UP);
    focused(4u, "BOILER", sim_build_price(x, y, B_BOILER));
    assert(ui_menu_style(4u) & UI_ROW_THUMB);
    tap(UI_UP);
    focused(4u, "HEAVY DRILL", sim_build_price(x, y, B_HEAVY_DRILL));
    denial(P_LOCKED, "NEEDS EXTRACTION RESEARCH");
    tap(UI_DOWN);
    tap(UI_DOWN);
    focused(1u, "RAIL", sim_build_price(x, y, B_RAIL));
    denial(P_ROUTE, "NEEDS ROUTE TO SHAFT");
    tap(UI_B);
    tap(UI_B);
}

static void tunnel_quote(void)
{
    const uint8_t x = SHAFT_X + 1u;
    const uint8_t shallow = 21u;
    const uint8_t deep = 24u;
    uint16_t cash;
    uint8_t cost;

    start();
    mine_sim.cash = 500u;
    while (world_shaft_bottom() < deep)
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    cash = sim_state()->cash;
    reach(x, shallow);
    tap(UI_A);
    tap(UI_A);
    pane("PLACE ORDER?", 5u);
    label(3u, "TWO HIGH / DEPTH 21", 0);
    tap(UI_B);
    tap(UI_B);
    assert(!world_gallery_open(shallow) && sim_state()->cash == cash);
    assert(world_tunnel_frontier(x, shallow) && world_tunnel_frontier(x, deep));

    reach(x, deep);
    tap(UI_A);
    tap(UI_A);
    pane("PLACE ORDER?", 5u);
    label(3u, "TWO HIGH / DEPTH 24", 0);
    cost = sim_build_price(x, deep, B_TUNNEL);
    tap(UI_A);
    assert(world_is_gallery_pad(x, deep) && sim_state()->cash == cash - cost);

    reach(x, deep - 2u);
    tap(UI_A);
    pane("DIG FACE", 4u);
    denial(P_TUNNEL_FLOOR, "NEEDS ROCK BELOW");
    tap(UI_B);
    assert(sim_state()->cash == cash - cost);
    assert(world_tunnel_frontier(x, shallow));
    assert(world_tunnel_frontier(SHAFT_X - 1u, deep - 2u));
}

static void research_orders(void)
{
    uint16_t cash;

    start();
    cash = sim_state()->cash;
    tap(UI_SELECT);
    tap(UI_DOWN);
    tap(UI_A);
    pane("RESEARCH", 6u);
    label(5u, "A REVIEW B BACK $20 TO USE", 0);
    tap(UI_DOWN);
    denial(P_FUNDS, "TILL 44 KEEP 24 USE 20 NEED 4");
    assert(!sim_state()->tech && !sim_state()->spent && sim_state()->cash == cash);
    tap(UI_UP);
    tap(UI_UP);
    denial(P_LOCKED, "NEEDS EXTRACTION RESEARCH");
    tap(UI_UP);
    denial(P_LOCKED, "NEEDS HAULAGE RESEARCH");
    tap(UI_DOWN);
    tap(UI_DOWN);
    focused(1u, "HAULAGE     FAST CART", sim_research_cost(SIM_HAULAGE));
    tap(UI_A);
    pane("PLACE ORDER?", 6u);
    label(1u, "HAULAGE", sim_research_cost(SIM_HAULAGE));
    label(2u, "FAST CART 2 TICKS/CELL", 0);
    label(3u, "CART TICKS/CELL 4 TO 3", 0);
    label(4u, "FAST CART BASE", 10u);
    label(5u, "A CONFIRM B BACK $20 TO USE", 0);
    tap(UI_B);
    assert(sim_state()->tech == 0 && sim_state()->cash == cash);
    tap(UI_A);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_RESEARCH && ui.selection == SIM_HAULAGE);
    assert(sim_state()->tech & TECH_FAST_CART);
    assert(!strcmp(ui_notice(), "RESEARCH COMPLETE"));
    label(1u, "HAULAGE     FAST CART     DONE", 0);
    denial(P_OCCUPIED, "ALREADY KNOWN");
    tap(UI_DOWN);
    denial(P_FUNDS, "TILL 26 KEEP 24 USE 2 NEED 22");
    mine_sim.cash = 60u;
    tap(UI_A);
    pane("PLACE ORDER?", 6u);
    label(2u, "HEAVY DRILL GRADES 1-3", 0);
    label(3u, "DRILL CYCLE 18 TO 14T", 0);
    label(4u, "HEAVY DRILL BASE", 24u);
    tap(UI_A);
    mine_sim.cash = 60u;
    tap(UI_DOWN);
    tap(UI_A);
    pane("PLACE ORDER?", 6u);
    label(2u, "LIFT 32 HP / 1 TICK/ROW", 0);
    label(3u, "1 LESS DAMAGE IF ABOVE 1", 0);
    label(4u, "ARMOUR LIFT BASE", 22u);
    tap(UI_B);
    tap(UI_DOWN);
    tap(UI_A);
    pane("PLACE ORDER?", 6u);
    label(2u, "ARC RANGE 8 / 3 STEAM", 0);
    label(3u, "TURRET SHOTS ADD 1 DAMAGE", 0);
    label(4u, "ARC TURRET BASE", 18u);
    tap(UI_B);
    tap(UI_B);
    focused(2u, "RESEARCH", 0);
    tap(UI_B);
    assert(!ui_paused());
}

static void repair_and_recheck(void)
{
    uint8_t price;
    uint16_t cash;

    start();
    cash = sim_state()->cash;
    mine_sim.lift.hp -= 4u;
    price = sim_repair_cost(SHAFT_X, WORLD_SURFACE_Y);
    tap(UI_A);
    pane("LIFT", 5u);
    focused(1u, "REPAIR", price);
    label(4u, "A REVIEW B BACK CREDIT $48", 0);
    tap(UI_A);
    pane("PLACE ORDER?", 4u);
    label(1u, "REPAIR", price);
    label(2u, "TILL $44 / CREDIT LEFT $48", 0);
    assert(sim_state()->cash == cash);
    tap(UI_B);
    focused(1u, "REPAIR", price);

    tap(UI_A);
    assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
    denial(P_OCCUPIED, "NO DAMAGE");
    assert(sim_state()->cash == cash - price && ui.interaction == MINE_INTERACTION_CONFIRM_REPAIR);
    mine_sim.lift.hp -= 4u;
    tap(UI_A);
    assert(!ui_paused() && sim_state()->cash == cash - price * 2u);
    assert(sim_state()->lift.hp == sim_state()->lift.max_hp);
    assert(!strcmp(ui_notice(), "REPAIRED"));

    reach(WORLD_START_BOILER_X - 1u, WORLD_SURFACE_Y);
    mine_sim.cash = 100u;
    tap(UI_A);
    pane("SURFACE", 4u);
    tap(UI_A);
    pane("BUILD", 4u);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_BUILD);
    assert(sim_build(ui.x, ui.y, B_BOILER) == P_OK);
    tap(UI_A);
    assert(ui.last_reason == P_OCCUPIED);
    label(3u, "OCCUPIED", 0);
    tap(UI_B);
    focused(1u, "BOILER", sim_build_price(ui.x, ui.y, B_BOILER));
    tap(UI_B);
    tap(UI_B);
}

static uint16_t shown_seed(void)
{
    const char *line = ui_menu_line(1u);
    assert(!strncmp(line, "SEED ", 5));
    return (uint16_t)strtoul(line + 5, NULL, 16);
}

static void cash_rules(void)
{
    const uint8_t x = WORLD_START_BOILER_X - 1u;
    const uint8_t y = WORLD_SURFACE_Y;
    const SimState *mine = sim_state();

    start();
    mine_sim.cash = 5u;
    tap(UI_SELECT);
    tap(UI_DOWN);
    tap(UI_A);
    denial(P_FUNDS, "TILL 5 KEEP 24 USE 0 NEED 37");
    assert(mine->cash == 5u && !mine->debt && !mine->spent && !mine->tech);
    mine_sim.cash = 0;
    mine_sim.debt = 47u;
    denial(P_FUNDS, "TILL 0 PAY DEBT 47 NEED 89");
    assert(!mine->cash && mine->debt == 47u && !mine->spent && !mine->tech);
    tap(UI_B);
    tap(UI_B);

    mine_sim.lift.hp -= 4u;
    tap(UI_A);
    denial(P_FUNDS, "TILL $0 CREDIT $1 NEED $3");
    assert(!mine->cash && mine->debt == 47u && mine->lift.hp < mine->lift.max_hp);
    tap(UI_B);

    mine_sim.cash = 1u;
    mine_sim.debt = 0;
    tap(UI_A);
    tap(UI_A);
    label(2u, "TILL $1 + $3 ON CREDIT", 0);
    tap(UI_A);
    assert(!mine->cash && mine->debt == 3u && mine->spent == 1u);
    assert(mine->lift.hp == mine->lift.max_hp);

    mine_sim.cash = UINT16_MAX;
    mine_sim.debt = 0;
    reach(x, y);
    tap(UI_A);
    tap(UI_A);
    tap(UI_A);
    label(2u, "TILL $65535   SPENDABLE $65511", 0);
}

static void new_shift(void)
{
    SimState before;
    uint8_t session;
    uint16_t first, fresh;

    start();
    before = *sim_state();
    session = ui.session;
    tap(UI_SELECT);
    tap(UI_START);
    tap(UI_DOWN);
    tap(UI_A);
    pane("NEW SHIFT", 6u);
    first = shown_seed();
    assert(first != TEST_SEED);
    tap(UI_SELECT);
    assert(shown_seed() == TEST_SEED);
    tap(UI_LEFT);
    tap(UI_DOWN);
    assert(shown_seed() == 0x1233u);
    tap(UI_RIGHT);
    tap(UI_UP);
    assert(shown_seed() == 0x2233u);
    tap(UI_A);
    pane("RESTART SHIFT?", 4u);
    assert(ui.session == session);
    tap(UI_B);
    assert(shown_seed() == 0x2233u);
    tap(UI_B);
    focused(2u, "NEW SHIFT", 0);
    tap(UI_B);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_DISPATCH);
    assert(!memcmp(sim_state(), &before, sizeof before));
    tap(UI_B);

    tap(UI_START);
    tap(UI_DOWN);
    tap(UI_A);
    fresh = shown_seed();
    assert(fresh != TEST_SEED && fresh != first);
    tap(UI_A);
    tap(UI_A);
    assert(!ui_paused() && ui.session == (uint8_t)(session + 1u));
    assert(sim_state()->seed == fresh && sim_state()->cash == SIM_START_CASH);
    assert(!strcmp(ui_notice(), "NEW SHIFT"));

    tap(UI_START);
    tap(UI_DOWN);
    tap(UI_A);
    assert(shown_seed() != fresh);
    tap(UI_SELECT);
    tap(UI_A);
    tap(UI_A);
    assert(!ui_paused() && ui.session == (uint8_t)(session + 2u));
    assert(sim_state()->seed == fresh && sim_state()->cash == SIM_START_CASH);
}

int main(void)
{
    viewport();
    codex_navigation();
    information();
    boiler_information();
    excavation_and_build();
    scrolling_options();
    tunnel_quote();
    research_orders();
    repair_and_recheck();
    cash_rules();
    new_shift();
    puts("PASS compact contextual palette, mine office, order confirmation and seed controls");
    return 0;
}
