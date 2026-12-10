#include "scenario_checks.h"
#include "ui.h"
#include <string.h>

enum { SEED = 3, PILOT_ORE = 48, DEPTH = 24, NEXT_DEPTH = 40 };

static void work(const SimState *state, bool freight) {
    sim_tick_with_utilities(true, freight);
    check_material_and_accounts(state);
}

static void order(const SimState *state, uint8_t x, uint8_t y, uint8_t kind) {
    unsigned quote = sim_build_price(x, y, kind);
    unsigned paid = state->spent, cash = state->cash;
    uint8_t reason = sim_build_reason(x, y, kind);
    if (reason != P_OK)
        fprintf(stderr, "Order kind=%u (%u,%u) quote=%u cash=%u reason=%u\n",
                kind, x, y, quote, cash, reason);
    assert(quote && reason == P_OK);
    assert(sim_build(x, y, kind) == P_OK);
    assert(state->spent == paid + quote && state->cash == cash - quote);
    check_material_and_accounts(state);
}

static void study(const SimState *state, uint8_t id) {
    unsigned cost = sim_research_cost(id);
    unsigned paid = state->spent, cash = state->cash;
    assert(sim_research_reason(id) == P_OK && sim_research(id) == P_OK);
    assert(state->spent == paid + cost && state->cash == cash - cost);
    assert(sim_research(id) == P_OCCUPIED && state->spent == paid + cost);
    check_material_and_accounts(state);
}

static unsigned next_sale(const SimState *state, unsigned limit, uint8_t grade) {
    unsigned sold = state->sold, gross = state->revenue, pre_sale = 0;
    for (unsigned ticks = 0; ticks < limit && state->sold == sold; ++ticks) {
        pre_sale = sim_investment_cash();
        work(state, true);
    }
    assert(state->sold == sold + SIM_CART_CAPACITY);
    assert(state->revenue == gross + SIM_CART_CAPACITY * sim_ore_price(grade));
    return pre_sale;
}

static void sink_to(const SimState *state, uint8_t y) {
    while (world_shaft_bottom() < y) order(state, SHAFT_X, world_shaft_bottom(), B_SINK);
}

static void open_site_order(uint8_t x, uint8_t y, uint8_t kind) {
    ui_init();
    while (ui.x != x) ui_input(ui.x > x ? UI_LEFT : UI_RIGHT);
    while (ui.y != y) ui_input(ui.y > y ? UI_UP : UI_DOWN);
    ui_input(UI_A);
    assert(ui_build_kind() == kind);
}

static void first_sale_buys_fast_cart(const SimState *state) {
    sim_init(SEED);
    assert(sim_ore_price(0) == 0 && sim_ore_price(4) == 0);
    assert(sim_ore_price(1) == 5 && sim_ore_price(2) == 8 && sim_ore_price(3) == 12);
    assert(sim_investment_cash() == 20u && sim_research_reason(SIM_EXTRACTION) == P_FUNDS);
    study(state, SIM_HAULAGE);
    unsigned price = sim_build_price(8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART);
    assert(price == 10u && sim_build(8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART) == P_FUNDS);
    for (unsigned i = 0; i < 100u && !state->lift.load; ++i) work(state, true);
    assert(state->lift.load == SIM_CART_CAPACITY && state->lift.tier == 1u);
    uint8_t held_at = state->lift.y;
    for (unsigned i = 0; i < 36u; ++i) {
        work(state, false);
        assert(state->lift.y == held_at && state->lift.load == SIM_CART_CAPACITY);
        assert(!state->sold && !state->revenue);
    }
    assert(sim_build(8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART) == P_FUNDS);
    checkpoint("held-pilot-freight-cannot-fund-fast-cart", state);
    open_site_order(8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART);
    unsigned cash = state->cash, spent = state->spent, tick = state->tick;
    char budget[UI_MENU_WIDTH + 1u];
    snprintf(budget, sizeof budget, "TILL %u KEEP 24 USE %u NEED %u",
             cash, sim_investment_cash(), price + SIM_CASH_RESERVE - cash);
    ui_input(UI_A);
    assert(ui.last_reason == P_FUNDS && ui.interaction == MINE_INTERACTION_CONTEXT);
    assert(!strcmp(ui_menu_line(ui_menu_rows() - 1u), budget));
    assert(state->cash == cash && state->spent == spent && state->tick == tick);
    assert(state->lift.load == SIM_CART_CAPACITY && state->lift.y == held_at);
    ui_input(UI_B);

    unsigned before = next_sale(state, 80u, 1u);
    assert(before < price && sim_investment_cash() >= price);
    printf("fast cart quote=%u investable before=%u after=%u\n",
           price, before, sim_investment_cash());
    open_site_order(8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART);
    cash = state->cash;
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    char till[12];
    snprintf(till, sizeof till, "TILL $%u", cash);
    snprintf(budget, sizeof budget, "%-14sSPENDABLE $%u", till, sim_investment_cash());
    assert(!strcmp(ui_menu_line(2u), budget));
    assert(state->cash == cash && state->spent == spent);
    ui_input(UI_A);
    assert(!ui_paused() && state->cash == cash - price && state->spent == spent + price);
    check_material_and_accounts(state);
    assert(world_rail_connected(8u, WORLD_FIRST_LEVEL_Y));
    checkpoint("first-pilot-receipt-bought-fast-cart", state);
    next_sale(state, 100u, 1u);
    checkpoint("fast-cart-shipped-again", state);
}

static void grade_two_sale_buys_lift(const SimState *state) {
    const uint8_t east = SHAFT_X + 1u, seam = east + 1u;
    sim_init(SEED);
    assert(sim_research(SIM_EXTRACTION) == P_FUNDS);
    next_sale(state, 150u, 1u);
    study(state, SIM_EXTRACTION);
    while (state->sold < PILOT_ORE) next_sale(state, 100u, 1u);
    assert(state->sold == PILOT_ORE && state->tech == TECH_HEAVY_DRILL);

    sink_to(state, DEPTH);
    order(state, east, DEPTH, B_TUNNEL);
    order(state, seam, DEPTH, B_TUNNEL);
    order(state, east, DEPTH, B_LAMP);
    order(state, east, DEPTH, B_RAIL);
    assert(sim_build(seam, DEPTH, B_DRILL) == P_TIER);
    order(state, seam, DEPTH, B_HEAVY_DRILL);
    assert(world_ore_tier(seam, DEPTH) == 2u);
    sink_to(state, NEXT_DEPTH);
    checkpoint("grade-two-route-and-next-shaft-stage-paid", state);

    unsigned haulage = sim_research_cost(SIM_HAULAGE);
    unsigned armour = sim_research_cost(SIM_ARMOUR);
    unsigned lift = sim_build_price(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT);
    unsigned package = haulage + armour + lift;
    assert(package == 68u && sim_research(SIM_ARMOUR) == P_LOCKED);
    unsigned before = next_sale(state, 270u, 2u);
    assert(before < package && sim_investment_cash() >= package);
    printf("armoured lift package=%u investable before=%u after=%u\n",
           package, before, sim_investment_cash());
    study(state, SIM_HAULAGE);
    study(state, SIM_ARMOUR);
    order(state, SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT);
    assert(state->lift.hp == 32u && state->lift.max_hp == 32u);
    checkpoint("grade-two-receipt-financed-full-armoured-lift-package", state);

    const SimMachine *heavy = sim_machine_at(seam, DEPTH);
    for (unsigned i = 0; i < 450u && heavy->hp == heavy->max_hp; ++i) work(state, true);
    assert(heavy->hp < heavy->max_hp);
    unsigned cost = sim_repair_cost(seam, DEPTH);
    unsigned spent = state->spent;
    assert(sim_repair(seam, DEPTH) == P_OK && heavy->hp == heavy->max_hp);
    assert(state->spent == spent + cost);
    next_sale(state, 240u, 2u);
    checkpoint("repaired-heavy-plant-resumed-grade-two-shipments", state);
}

static void lower_recovery_works_under_reserve(const SimState *state, uint8_t y) {
    const uint8_t east = SHAFT_X + 1u, seam = WORLD_BACKUP_DRILL_X;
    sim_init(SEED);
    sink_to(state, y);
    order(state, east, y, B_TUNNEL);
    assert(world_recovery_y() == y);
    assert(sim_build(east, WORLD_FIRST_LEVEL_Y, B_TUNNEL) != P_OK);
    assert(world_ore_tier(seam, y) == 1u);
    next_sale(state, 140u, 1u);
    while (state->sold < PILOT_ORE) next_sale(state, 100u, 1u);
    assert(!world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));

    study(state, SIM_HAULAGE);
    study(state, SIM_EXTRACTION);
    study(state, SIM_ARMOUR);
    study(state, SIM_GUNNERY);
    for (uint8_t x = 1u; x <= 4u; ++x) order(state, x, WORLD_SURFACE_Y, B_BOILER);
    order(state, 8u, WORLD_FIRST_LEVEL_Y, B_FAST_CART);
    order(state, 9u, WORLD_FIRST_LEVEL_Y, B_LAMP);
    assert(sim_investment_cash() == 1u && state->cash == SIM_CASH_RESERVE + 1u);
    assert(sim_build(6u, WORLD_SURFACE_Y, B_TURRET) == P_FUNDS);
    unsigned spent = state->spent;
    open_site_order(seam, y, B_TUNNEL);
    assert(!strcmp(ui_menu_line(ui_menu_rows() - 1u), "A REVIEW B BACK REOPEN $25"));
    ui_input(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_SITE);
    assert(!strcmp(ui_menu_line(2u), "REOPENING / TILL $25"));
    assert(state->cash == 25u && state->spent == spent);
    ui_input(UI_A);
    assert(!ui_paused() && state->cash == 23u && state->spent == spent + 2u);
    check_material_and_accounts(state);
    order(state, east, y, B_LAMP);
    order(state, east, y, B_RAIL);
    order(state, seam, y, B_DRILL);
    assert(state->spent == spent + 21u && !sim_investment_cash());
    printf("recovery landing=%u\n", y);
    checkpoint("lower-east-recovery-commissioned-below-reserve", state);
    next_sale(state, 230u, 1u);
    checkpoint("lower-east-recovery-restored-sales", state);
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    const SimState *state = sim_state();
    first_sale_buys_fast_cart(state);
    grade_two_sale_buys_lift(state);
    lower_recovery_works_under_reserve(state, WORLD_FIRST_LEVEL_Y + 1u);
    lower_recovery_works_under_reserve(state, WORLD_FIRST_LEVEL_Y + 2u);
    return 0;
}
