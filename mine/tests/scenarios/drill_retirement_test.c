#include <string.h>

#include "scenario_checks.h"
#include "ui.h"

enum { SEED = 427u, START_X = WORLD_START_DRILL_X, START_Y = WORLD_FIRST_LEVEL_Y };

static void tick_checked(const SimState *state)
{
    sim_tick();
    check_material_and_accounts(state);
}

static void wait_for_sales(const SimState *state, unsigned sold)
{
    for (unsigned i = 0; i < 600u && state->sold < sold; ++i) tick_checked(state);
    assert(state->sold >= sold);
}

static uint8_t drill_slot(const SimState *state, uint8_t x, uint8_t y)
{
    const SimMachine *machine = sim_machine_at(x, y);
    assert(machine);
    return machine - state->machines;
}

static const SimCart *cart_for(const SimState *state, uint8_t target)
{
    for (unsigned i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &state->carts[i];
        if (cart->phase != SIM_IDLE && cart->target == target) return cart;
    }
    return NULL;
}

static void reach(uint8_t x, uint8_t y)
{
    ui_init();
    while (ui.x != x) ui_input(ui.x > x ? UI_LEFT : UI_RIGHT);
    while (ui.y != y) ui_input(ui.y > y ? UI_UP : UI_DOWN);
}

static void choose_site_order(const char *label)
{
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    for (unsigned i = 0; i < UI_MENU_MAX_ROWS; ++i) {
        for (uint8_t row = 1; row + 1u < ui_menu_rows(); ++row) {
            if ((ui_menu_style(row) & UI_ROW_FOCUS) &&
                !strncmp(ui_menu_line(row), label, strlen(label))) {
                ui_input(UI_A);
                return;
            }
        }
        ui_input(UI_DOWN);
    }
    assert(!"expected site order was absent");
}

static void starter_with_live_freight(void)
{
    enum { BACKUP_Y = 10u, BACKUP_X = WORLD_BACKUP_DRILL_X, WEST_X = 4u };
    const SimState *state = sim_state();
    const SimCart *other_cart;
    uint8_t starter, backup, revision;
    unsigned sold, cash, revenue, spent, extracted;
    uint8_t loaded, own_pending = 0u;

    sim_init(SEED);
    assert(sim_retire_drill_value(START_X, START_Y) == 6u);
    assert(sim_retire_drill(START_X, START_Y) == P_ORE_REMAINS);
    assert(!state->salvage && state->cash == SIM_START_CASH);
    wait_for_sales(state, 18u);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_build_price(START_X, START_Y, B_HEAVY_DRILL) == 14u);
    assert(sim_build(START_X, START_Y, B_HEAVY_DRILL) == P_OK);
    assert(sim_retire_drill_value(START_X, START_Y) == 13u);
    assert(sim_build(START_X, START_Y, B_RAIL) == P_OK);
    assert(sim_build(START_X, START_Y, B_LAMP) == P_OK);
    if (world_shaft_bottom() < BACKUP_Y)
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    assert(sim_build(SHAFT_X + 1u, BACKUP_Y, B_TUNNEL) == P_OK);
    assert(sim_build(BACKUP_X, BACKUP_Y, B_TUNNEL) == P_OK);
    assert(sim_build(SHAFT_X + 1u, BACKUP_Y, B_LAMP) == P_OK);
    assert(sim_build(SHAFT_X + 1u, BACKUP_Y, B_RAIL) == P_OK);
    assert(sim_build(BACKUP_X, BACKUP_Y, B_DRILL) == P_OK);
    starter = drill_slot(state, START_X, START_Y);
    backup = drill_slot(state, BACKUP_X, BACKUP_Y);
    assert(starter + 1u == backup);

    for (unsigned i = 0; i < 400u && sim_retire_drill_reason(START_X, START_Y) != P_OK; ++i) {
        const SimCart *own_cart = cart_for(state, starter);
        if (!world_ore_remaining(START_X, START_Y) && state->machines[starter].ore) {
            assert(sim_retire_drill(START_X, START_Y) == P_FREIGHT_PENDING);
            own_pending |= 1u;
        }
        if (!world_ore_remaining(START_X, START_Y) && !state->machines[starter].ore &&
            own_cart && own_cart->load && !(own_pending & 2u)) {
            assert(sim_retire_drill(START_X, START_Y) == P_FREIGHT_PENDING);
            reach(START_X, START_Y);
            ui_input(UI_A);
            choose_site_order("SELL DRILL");
            assert(ui.interaction == MINE_INTERACTION_CONTEXT && ui.last_reason == P_FREIGHT_PENDING);
            assert(!strcmp(ui_menu_line(ui_menu_rows() - 1u), "WAIT FOR ORE HAULAGE"));
            ui_input(UI_B);
            own_pending |= 2u;
        }
        assert(!state->salvage);
        tick_checked(state);
    }
    assert(own_pending == 3u && sim_retire_drill_reason(START_X, START_Y) == P_OK);
    assert(state->lift.load && state->lift.y == START_Y);
    other_cart = cart_for(state, backup);
    assert(other_cart && other_cart->load && other_cart->y == BACKUP_Y);
    loaded = other_cart->load;
    sold = state->sold;
    cash = state->cash;
    revenue = state->revenue;
    spent = state->spent;
    extracted = state->extracted;
    revision = world_row_revision(START_Y);

    reach(START_X, START_Y);
    ui_input(UI_A);
    choose_site_order("INFO");
    assert(!strcmp(ui_menu_line(2), "SEAM DEPLETED"));
    assert(!strcmp(ui_menu_line(4), "SELL DRILL IN SITE ORDERS"));
    ui_input(UI_B);
    {
        bool quoted = false;
        for (uint8_t row = 1; row + 1u < ui_menu_rows(); ++row) {
            const char *line = ui_menu_line(row);
            if (!strncmp(line, "SELL DRILL", 10u) && strstr(line, "+$13")) quoted = true;
        }
        assert(quoted);
    }
    choose_site_order("SELL DRILL");
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    assert(!strcmp(ui_menu_line(0), "SELL DRILL?"));
    assert(!strcmp(ui_menu_line(1), "PROCEEDS +$13"));
    assert(!strcmp(ui_menu_line(2), "HALF INSTALLED VALUE"));
    ui_input(UI_B);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT && state->cash == cash && !state->salvage);
    ui_input(UI_A);
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_FIELD && !strcmp(ui_notice(), "DRILL SOLD"));
    assert(!sim_machine_at(START_X, START_Y) && state->salvage == 13u);
    assert(state->cash == cash + 13u && state->revenue == revenue && state->spent == spent);
    assert(state->extracted == extracted && state->sold == sold && state->lift.load);
    assert(world_row_revision(START_Y) == (uint8_t)(revision + 1u));
    assert(world_rail_kind(START_X, START_Y) == B_RAIL && world_has_lamp(START_X, START_Y));
    assert(drill_slot(state, BACKUP_X, BACKUP_Y) == starter);
    assert(cart_for(state, starter) == other_cart && other_cart->load == loaded);
    assert(sim_retire_drill(START_X, START_Y) == P_KIND);
    assert(state->cash == cash + 13u && state->salvage == 13u);
    checkpoint("starter-retired", state);

    for (uint8_t x = START_X - 1u; x >= WEST_X; --x) {
        assert(sim_build(x, START_Y, B_TUNNEL) == P_OK);
        if (x == START_X - 2u) assert(sim_build(x, START_Y, B_LAMP) == P_OK);
        if (x > WEST_X) assert(sim_build(x, START_Y, B_RAIL) == P_OK);
    }
    assert(sim_build(WEST_X, START_Y, B_DRILL) == P_OK);
    assert(drill_slot(state, WEST_X, START_Y) == backup);
    assert(sim_retire_drill_value(WEST_X, START_Y) == 6u);
    assert(sim_build(START_X, START_Y, B_TURRET) == P_OK);
    assert(world_rail_connected(START_X, START_Y) && world_has_lamp(START_X, START_Y));

    for (unsigned i = 0; i < 600u && !cart_for(state, backup); ++i) {
        if (!sim_machine_at(WEST_X, START_Y)->hp) assert(sim_repair(WEST_X, START_Y) == P_OK);
        if (!state->lift.hp) assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
        tick_checked(state);
    }
    assert(cart_for(state, backup) && cart_for(state, backup)->y == START_Y);
    wait_for_sales(state, sold + SIM_CART_CAPACITY * 3u);
    checkpoint("shared-freight-resumed", state);
}

static void depth_basis_and_hostile_order(void)
{
    enum { X = 13u, Y = 18u };
    const SimState *state = sim_state();
    const SimEnemy *attacker = NULL;
    unsigned value, cash;
    uint8_t slot;

    sim_init(SEED);
    wait_for_sales(state, 30u);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    while (world_shaft_bottom() < Y)
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    for (uint8_t x = SHAFT_X + 1u; x <= X; ++x) {
        assert(sim_build(x, Y, B_TUNNEL) == P_OK);
        if (!world_is_lit(x, Y)) assert(sim_build(x, Y, B_LAMP) == P_OK);
        if (x < X) assert(sim_build(x, Y, B_RAIL) == P_OK);
    }
    unsigned base = sim_build_price(X, Y, B_DRILL);
    assert(base == 13u && sim_build(X, Y, B_DRILL) == P_OK);
    assert(sim_retire_drill_value(X, Y) == 6u);
    unsigned upgrade = sim_build_price(X, Y, B_HEAVY_DRILL);
    assert(upgrade == 15u && sim_build(X, Y, B_HEAVY_DRILL) == P_OK);
    value = sim_retire_drill_value(X, Y);
    assert(value == (base + upgrade) / 2u && value == 14u);
    slot = drill_slot(state, X, Y);

    for (unsigned i = 0; i < 700u && sim_retire_drill_reason(X, Y) != P_OK; ++i) {
        if (state->machines[slot].hp <= 4u) assert(sim_repair(X, Y) == P_OK);
        if (!state->lift.hp) assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
        tick_checked(state);
    }
    for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        if (state->enemies[i].target == slot && state->enemies[i].phase == MINE_THREAT_ATTACKING)
            attacker = &state->enemies[i];
    }
    assert(attacker);
    cash = state->cash;
    assert(sim_retire_drill(X, Y) == P_OK && state->cash == cash + value && state->salvage == value);
    assert(attacker->target >= state->machine_count && attacker->phase == MINE_THREAT_ADVANCING);
    assert(sim_build(X, Y, B_BOILER) == P_OK && drill_slot(state, X, Y) == slot);
    assert(attacker->target != slot && state->machines[slot].hp == state->machines[slot].max_hp);
    checkpoint("depth-retired", state);
    printf("depth=%u standard=$%u upgrade=$%u proceeds=$%u\n", Y, base, upgrade, value);
}

static void proceeds_settle_operating_credit(void)
{
    const SimState *state = sim_state();
    const uint8_t east = SHAFT_X + 1u;
    unsigned before_debt, before_revenue;

    sim_init(SEED);
    wait_for_sales(state, 48u);
    assert(sim_research(SIM_HAULAGE) == P_OK);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_research(SIM_ARMOUR) == P_OK);
    assert(sim_research(SIM_GUNNERY) == P_OK);
    for (uint8_t x = 1u; x <= 4u; ++x) assert(sim_build(x, WORLD_SURFACE_Y, B_BOILER) == P_OK);
    assert(sim_build(8u, START_Y, B_FAST_CART) == P_OK);
    assert(sim_build(SHAFT_X - 1u, WORLD_SURFACE_Y, B_CRANE) == P_OK);
    assert(sim_build(east, START_Y, B_TUNNEL) == P_OK);
    assert(sim_build(WORLD_BACKUP_DRILL_X, START_Y, B_TUNNEL) == P_OK);
    assert(sim_build(east, START_Y, B_LAMP) == P_OK);
    assert(sim_build(east, START_Y, B_RAIL) == P_OK);
    assert(sim_build(WORLD_BACKUP_DRILL_X, START_Y, B_DRILL) == P_OK);

    for (unsigned i = 0; i < 160u && !state->lift.load; ++i) tick_checked(state);
    assert(state->lift.load == SIM_CART_CAPACITY && state->sold == 48u);
    for (unsigned i = 0; i < 170u && state->debt < 6u; ++i) {
        sim_tick_with_utilities(true, false);
        check_material_and_accounts(state);
    }
    before_debt = state->debt;
    before_revenue = state->revenue;
    assert(!state->cash && before_debt >= 6u && state->lift.load == SIM_CART_CAPACITY);
    assert(sim_retire_drill(START_X, START_Y) == P_OK);
    assert(state->salvage == 6u && !state->cash && state->debt == before_debt - 6u);
    assert(state->revenue == before_revenue && state->lift.load == SIM_CART_CAPACITY);
    check_material_and_accounts(state);
    printf("retirement settled operating credit $%u to $%u\n", before_debt, state->debt);
}

static void damaged_starter_shows_distinct_orders(void)
{
    static const char *const expected[] = {
        "REPAIR", "HEAVY DRILL", "RAIL", "LAMP", "SELL DRILL", "INFO"
    };
    const SimState *state = sim_state();
    const SimMachine *drill;

    sim_init(SEED);
    wait_for_sales(state, 48u);
    drill = sim_machine_at(START_X, START_Y);
    for (unsigned i = 0; i < 280u && drill->hp == drill->max_hp; ++i) tick_checked(state);
    assert(drill->hp < drill->max_hp && world_is_lit(START_X, START_Y));
    assert(!world_rail_kind(START_X, START_Y) && !world_has_lamp(START_X, START_Y));
    assert(sim_retire_drill_reason(START_X, START_Y) == P_OK);
    reach(START_X, START_Y);
    ui_input(UI_A);
    for (unsigned i = 0; i < sizeof expected / sizeof *expected; ++i) {
        bool matched = false;
        assert(ui.selection == i);
        for (uint8_t row = 1; row + 1u < ui_menu_rows(); ++row) {
            if (ui_menu_style(row) & UI_ROW_FOCUS) {
                const char *line = ui_menu_line(row);
                assert(!matched && !strncmp(line, expected[i], strlen(expected[i])));
                matched = true;
            }
        }
        assert(matched);
        ui_input(UI_DOWN);
    }
    assert(!ui.selection);
    puts("damaged depleted starter presents six distinct orders without pad-local track or lamp");
}

int main(void)
{
    starter_with_live_freight();
    depth_basis_and_hostile_order();
    proceeds_settle_operating_credit();
    damaged_starter_shows_distinct_orders();
    return 0;
}
