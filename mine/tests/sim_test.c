#include <assert.h>
#include <stdio.h>
#include "sim.h"

#define FIXTURE_SEED 0x51a7u

static uint16_t unsold_ore(const SimState *state)
{
    uint16_t quantity = state->lift.load + state->crane_load + state->truck_load;
    uint8_t i;

    assert(state->lift.load <= SIM_LIFT_CAPACITY);
    assert(state->crane_load <= 8);
    assert(state->truck_load <= SIM_TRUCK_CAPACITY);
    assert(state->machine_count <= SIM_MACHINE_CAPACITY);
    for (i = 0; i < SIM_CART_COUNT; ++i) {
        assert(state->carts[i].load <= SIM_CART_CAPACITY);
        quantity += state->carts[i].load;
    }
    for (i = 0; i < state->machine_count; ++i) {
        assert(state->machines[i].ore <= 8);
        quantity += state->machines[i].ore;
    }
    return quantity;
}

static void check_ledger(const SimState *state)
{
    assert(state->sold + unsold_ore(state) == state->extracted);
    assert(SIM_START_CASH + state->revenue ==
           state->cash + state->fuel_paid + state->wages_paid + state->spent);
}

static void paid_build(uint8_t x, uint8_t y, uint8_t kind)
{
    const SimState *state = sim_state();
    uint16_t cash = state->cash, spent = state->spent;
    uint8_t price = sim_build_price(x, y, kind);
    uint8_t revision = world_render_revision();
    assert(price && sim_build_reason(x, y, kind) == P_OK);
    assert(state->cash == cash && state->spent == spent && world_render_revision() == revision);
    assert(sim_build(x, y, kind) == P_OK);
    assert(state->cash == cash - price && state->spent == spent + price);
    assert(world_render_revision() == (uint8_t)(revision + 1u));
    check_ledger(state);
}

static void open_backup(void)
{
    paid_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_TUNNEL);
    paid_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_TUNNEL);
    paid_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_LAMP);
    paid_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL);
    paid_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_DRILL);
}

static void test_priced_terrain(void)
{
    const SimState *state = sim_state();
    uint8_t y, revision;
    uint16_t cash;
    sim_init(FIXTURE_SEED);

    assert(sim_build_price(SHAFT_X, WORLD_FIRST_LEVEL_Y, B_SINK) == 8u);
    assert(sim_build_price(SHAFT_X, WORLD_FIRST_LEVEL_Y + 1u, B_SINK) == 8u);
    assert(sim_build_price(SHAFT_X, 12, B_SINK) == 9u);
    assert(sim_build_price(9, 20, B_TUNNEL) > sim_build_price(9, 8, B_TUNNEL));
    assert(sim_build_price(9, 24, B_LAMP) > sim_build_price(9, 20, B_LAMP));
    assert(sim_build_price(6, 24, B_TUNNEL) > sim_build_price(9, 24, B_TUNNEL));
    assert(sim_build_price(9, 56, B_RAIL) > sim_build_price(9, 40, B_RAIL));
    assert(sim_build_price(WORLD_W, 8, B_RAIL) == 0);

    assert(world_shaft_bottom() == WORLD_FIRST_LEVEL_Y);
    paid_build(SHAFT_X, 8, B_SINK);
    paid_build(SHAFT_X, 13, B_SINK);
    assert(world_shaft_bottom() == 16 && world_terrain(SHAFT_X, 17) == TERRAIN_ROCK);
    revision = world_render_revision();
    cash = state->cash;
    assert(sim_build_reason(SHAFT_X, 16, B_SINK) == P_FUNDS);
    assert(sim_build(SHAFT_X, 16, B_SINK) == P_FUNDS);
    assert(state->cash == cash && state->spent == 17 && world_render_revision() == revision);
    assert(world_shaft_bottom() == 16 && state->carts[1].y == 24);
    while (!state->sold && state->tick < 120) sim_tick();
    assert(state->sold == SIM_CART_CAPACITY);

    paid_build(SHAFT_X, 16, B_SINK);
    assert(world_shaft_bottom() == 20 && state->carts[1].y == 24);
    assert(!world_level_chosen(1));
    assert(sim_build(8, 20, B_TUNNEL) != P_OK);
    paid_build(9, 20, B_TUNNEL);
    assert(world_level_chosen(1) && world_level_y(1) == 20 && state->carts[1].y == 20);
    assert(state->carts[1].phase == SIM_IDLE && !state->carts[1].load);
    assert(sim_build(9, 20, B_RAIL) == P_DARK);
    paid_build(9, 20, B_LAMP);
    while (state->sold == SIM_CART_CAPACITY && state->tick < 180) sim_tick();
    assert(state->sold == 2u * SIM_CART_CAPACITY);
    paid_build(9, 20, B_RAIL);
    for (y = 20; y < 24; y += WORLD_SINK_STEP) paid_build(SHAFT_X, y, B_SINK);
    assert(sim_build(9, 24, B_TUNNEL) != P_OK);
    assert(world_terrain(9, 24) == TERRAIN_ROCK && state->carts[1].y == 20);
    puts("Paid shaft and continuous excavation choose a single cart landing; quotes remain atomic");
}

static void test_starter_sales(void)
{
    static const uint16_t sales_ticks[] = {109, 165, 219, 273, 327, 381, 435, 489};
    const SimState *state = sim_state();
    uint8_t visited = 0;
    uint8_t sales = 0;
    uint16_t prev_sold = 0;
    uint16_t previous_revenue = 0;
    const SimMachine *drill;

    sim_init(FIXTURE_SEED);
    assert(state->seed == FIXTURE_SEED);
    assert(state->cash == SIM_START_CASH && !state->revenue);
    assert(sim_machine_at(0, 0) == NULL);
    drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    assert(drill && drill->tier == 1);
    assert(sim_repair_reason(drill->x, drill->y) == P_OCCUPIED);
    assert(sim_repair(0, 0) == P_KIND);
    assert(sim_build_cost(B_NONE) == 0 && sim_build_cost(B_COUNT) == 0);
    while (state->tick < 489) {
        sim_tick();
        check_ledger(state);
        assert(state->debt == 0);
        if (drill->ore) visited |= 1;
        if (state->carts[0].load && state->carts[0].x != SHAFT_X) visited |= 2;
        if (state->lift.load && state->lift.y > WORLD_SURFACE_Y) visited |= 4;
        if (state->crane_load) visited |= 8;
        if (state->truck_load) visited |= 16;
        if (state->sold != prev_sold) {
            assert(sales < sizeof sales_ticks / sizeof sales_ticks[0]);
            assert(state->tick == sales_ticks[sales++]);
            assert(visited == 31);
            assert(state->sold - prev_sold == 6);
            assert(state->revenue - previous_revenue == 30);
            assert(state->truck_away == MINE_TRUCK_AWAY);
            prev_sold = state->sold;
            previous_revenue = state->revenue;
        } else {
            assert(state->revenue == previous_revenue);
        }
    }
    assert(sales == 8 && state->sold == 48);
    assert(!world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    assert(state->cash == 234 && state->fuel_paid == 30 && state->wages_paid == 20);
    puts("Starter seed 51A7: eight physical shipments of six units, ticks 109 to 489");
    puts("Starter shift: sale 240, fuel 30, wages 20, cash 234, debt 0");
}

static void test_stalled_load_and_labour(void)
{
    const SimState *state = sim_state();
    const SimMachine *drill;
    uint16_t stop_tick, cost_before;
    uint8_t i, held_y, held_load;

    sim_init(FIXTURE_SEED);
    drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    for (i = 0; i != 25; ++i) {
        sim_tick_with_services(1, 1, 0);
        assert(!state->crew && !state->labour_service);
        assert(!state->extracted && !state->fuel_paid && !state->wages_paid);
        assert(drill->phase == MINE_DRILL_BLOCKED);
    }
    for (i = 0; i != 120 && !state->lift.load; ++i) sim_tick();
    assert(state->lift.load == 6);
    held_y = state->lift.y;
    held_load = state->lift.load;
    stop_tick = state->tick;
    cost_before = state->fuel_paid;
    for (i = 0; i != 37; ++i) {
        sim_tick_with_utilities(0, 1);
        assert(!state->steam_service && !state->power);
        assert(state->lift.y == held_y && state->lift.load == held_load);
        assert(!state->sold && !state->revenue);
        check_ledger(state);
    }
    assert(state->fuel_paid > cost_before);
    for (i = 0; i != 35; ++i) {
        sim_tick_with_utilities(1, 0);
        assert(state->steam_service && !state->freight_service);
        assert(state->lift.y == held_y && state->lift.load == held_load);
        assert(!state->sold && !state->revenue);
        check_ledger(state);
    }
    for (i = 0; i != 60 && !state->sold; ++i) {
        sim_tick();
        check_ledger(state);
    }
    assert(state->sold == held_load && state->revenue == held_load * 5);
    printf("Lift stopped at tick %u with %u cargo, first resumed sale tick %u\n",
           stop_tick, held_load, state->tick);
}

static void test_credit_and_paid_build(void)
{
    const SimState *state = sim_state();
    uint16_t charged, balance;
    unsigned i;

    sim_init(FIXTURE_SEED);
    assert(sim_build(0, 4, B_TURRET) == P_OK);
    charged = sim_build_price(0, 4, B_TURRET);
    assert(state->cash == SIM_START_CASH - charged);
    assert(state->spent == charged && state->machine_count == 4);
    assert(sim_build(0, 4, B_TURRET) == P_OCCUPIED);
    assert(sim_build(6, 4, B_TURRET) == P_FUNDS);
    assert(world_building(6, 4) == B_NONE);
    assert(state->spent == charged && state->machine_count == 4);
    for (i = 0; i != 120 && !state->lift.load; ++i) sim_tick();
    assert(state->lift.load == 6);
    balance = state->cash;
    for (i = 0; i != 320 && !state->debt; ++i) {
        sim_tick_with_utilities(1, 0);
        check_ledger(state);
        assert(state->cash <= balance);
    }
    assert(state->cash == 0 && state->debt != 0);
    assert(state->lift.load == 6 && !state->revenue);
    assert(sim_build(6, 4, B_TURRET) == P_FUNDS);
    printf("Freight hold accrues $%u in paid-on-sale invoices by tick %u\n", state->debt, state->tick);
    for (i = 0; i != 80 && !state->sold; ++i) {
        sim_tick();
        check_ledger(state);
    }
    assert(state->sold == 6 && state->revenue == 30);
    assert(state->debt == 0 && state->cash > 0);
}


static void test_emergency_seam(void)
{
    const SimState *state = sim_state();
    unsigned i;
    uint16_t sold;

    sim_init(FIXTURE_SEED);
    for (i = 0; i != 489; ++i) sim_tick();
    assert(sim_research(SIM_HAULAGE) == P_OK);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_research(SIM_ARMOUR) == P_OK);
    assert(sim_research(SIM_GUNNERY) == P_OK);
    assert(sim_build(1, 4, B_BOILER) == P_OK);
    assert(sim_build(2, 4, B_BOILER) == P_OK);
    assert(sim_build(3, 4, B_BOILER) == P_OK);
    assert(sim_build(4, 4, B_BOILER) == P_OK);
    assert(sim_build(8, 8, B_FAST_CART) == P_OK);
    assert(state->cash == SIM_CASH_RESERVE);
    assert(sim_build(6, 4, B_TURRET) == P_FUNDS);
    assert(sim_build(SHAFT_X, 8, B_SINK) == P_FUNDS);
    paid_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_TUNNEL);
    paid_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_TUNNEL);
    paid_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_LAMP);
    assert(sim_build_reason(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_LAMP) == P_FUNDS);
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_LAMP) == P_FUNDS);
    assert(!world_has_lamp(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y));
    paid_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL);
    paid_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_DRILL);
    assert(state->cash == SIM_CASH_RESERVE - 23);
    sold = state->sold;
    for (i = 0; i != 200 && state->sold == sold; ++i) {
        sim_tick();
        check_ledger(state);
    }
    assert(state->sold > sold);
    assert(state->cash > SIM_CASH_RESERVE - 23);
    printf("Cash reserve funds backup seam; next sale tick %u\n", state->tick);
}

static void test_deep_congestion(void)
{
    const SimState *state = sim_state();
    uint8_t deep_sold = 0, generator_max = 0;
    uint16_t prev_sold, prev_revenue;
    unsigned i;

    sim_init(427);
    for (i = 0; i != 435; ++i) sim_tick();
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    while (world_shaft_bottom() < 24) paid_build(SHAFT_X, world_shaft_bottom(), B_SINK);
    for (i = 9; i >= 7; --i) paid_build((uint8_t)i, 24, B_TUNNEL);
    paid_build(8, 24, B_LAMP);
    paid_build(9, 24, B_RAIL);
    paid_build(8, 24, B_RAIL);
    paid_build(7, 24, B_HEAVY_DRILL);
    open_backup();
    assert(sim_build(9, 4, B_CRANE) == P_OK);
    assert(sim_build(6, 4, B_BOILER) == P_OK);
    prev_sold = state->sold;
    prev_revenue = state->revenue;
    for (i = 0; i != 1000; ++i) {
        const SimMachine *deep = sim_machine_at(7, 24);
        uint16_t sold_in_shipment, value;
        if (deep->hp < deep->max_hp / 2u && world_ore_remaining(7, 24)) {
            assert(sim_repair(7, 24) == P_OK);
        }
        sim_tick();
        check_ledger(state);
        if (state->power > generator_max) generator_max = state->power;
        if (state->sold == prev_sold) continue;
        sold_in_shipment = state->sold - prev_sold;
        value = state->revenue - prev_revenue;
        assert(value == sold_in_shipment * 5 || value == sold_in_shipment * 8);
        if (value == sold_in_shipment * 8) ++deep_sold;
        prev_sold = state->sold;
        prev_revenue = state->revenue;
    }
    assert(deep_sold > 1);
    assert(generator_max == 16);
    printf("Mixed tiers: %u deep shipments, peak generation %u, all cargo reconciles\n",
           deep_sold, generator_max);
}

static void test_credit_limit(void)
{
    const SimState *state = sim_state();
    unsigned i;

    sim_init(FIXTURE_SEED);
    assert(sim_build(0, 4, B_TURRET) == P_OK);
    for (i = 0; i < 120 && !state->lift.load; ++i) sim_tick();
    assert(state->lift.load == 6);
    for (i = 0; i < 1500; ++i) {
        sim_tick_with_utilities(1, 0);
        check_ledger(state);
    }
    assert(state->debt == 48 && state->cash == 0);
    assert(!state->labour_service && state->lift.load == 6);
    assert(state->sold == 0 && state->revenue == 0);
    assert(sim_repair_reason(SHAFT_X, WORLD_SURFACE_Y) == P_FUNDS);
}

static void test_runaway_waves_preserve_accounts(void)
{
    const SimState *state = sim_state();
    uint16_t cash, fuel, wages;
    unsigned i;

    sim_init(0);
    for (i = 0; i < 600; ++i) sim_tick();
    cash = state->cash;
    fuel = state->fuel_paid;
    wages = state->wages_paid;
    for (i = 0; i < 66000; ++i) {
        sim_tick();
        check_ledger(state);
    }
    assert(state->tick == (uint16_t)66600ul);
    assert(state->cash == cash && state->fuel_paid == fuel && state->wages_paid == wages);
    assert(state->sold == 48 && state->revenue == 240 && !state->debt);
    assert(state->wave != 0);
}

int main(void)
{
    test_priced_terrain();
    test_starter_sales();
    test_stalled_load_and_labour();
    test_credit_and_paid_build();
    test_emergency_seam();
    test_deep_congestion();
    test_credit_limit();
    test_runaway_waves_preserve_accounts();
    return 0;
}
