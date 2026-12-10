#include <assert.h>
#include <stdio.h>
#include "sim.h"

static void advance(unsigned count)
{
    while (count--) sim_tick();
}

static void buy_research(uint8_t item)
{
    unsigned i;
    for (i = 0; i < 1500 && sim_research_reason(item) == P_FUNDS; ++i) {
        const SimMachine *drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
        if (drill && !drill->hp) (void)sim_repair(drill->x, drill->y);
        if (!sim_state()->lift.hp) (void)sim_repair(SHAFT_X, WORLD_SURFACE_Y);
        sim_tick();
    }
    assert(sim_research_reason(item) == P_OK);
    {
        uint16_t cash = sim_state()->cash, spent = sim_state()->spent;
        uint8_t cost = sim_research_cost(item);
        assert(sim_research(item) == P_OK);
        assert(sim_state()->cash == cash - cost);
        assert(sim_state()->spent == spent + cost);
        assert(sim_research(item) == P_OCCUPIED);
        assert(sim_state()->cash == cash - cost);
    }
}

static void branches(void)
{
    sim_init(427);
    assert(sim_research_cost(SIM_HAULAGE) == 18);
    assert(sim_research_cost(SIM_EXTRACTION) == 24);
    assert(sim_research_cost(SIM_ARMOUR) == 28);
    assert(sim_research_cost(SIM_GUNNERY) == 28);
    assert(sim_research_cost(255) == 0);
    assert(sim_research(255) == P_KIND);
    assert(sim_research(SIM_ARMOUR) == P_LOCKED);
    assert(sim_research(SIM_GUNNERY) == P_LOCKED);
    assert(sim_research(SIM_EXTRACTION) == P_FUNDS);
    buy_research(SIM_HAULAGE);
    assert(sim_state()->tech == TECH_FAST_CART);
    assert(sim_research(SIM_ARMOUR) == P_FUNDS);
    assert(sim_research(SIM_GUNNERY) == P_LOCKED);
    buy_research(SIM_EXTRACTION);
    buy_research(SIM_ARMOUR);
    buy_research(SIM_GUNNERY);
    assert(sim_state()->tech == (TECH_FAST_CART | TECH_HEAVY_DRILL |
                                 TECH_ARMOURED_LIFT | TECH_ARC));
}

static void research_state_roundtrip(void)
{
    static const uint8_t bits[] = {TECH_FAST_CART, TECH_HEAVY_DRILL, TECH_ARMOURED_LIFT, TECH_ARC};
    static const uint8_t prerequisites[] = {0, 0, TECH_FAST_CART, TECH_HEAVY_DRILL};
    static const uint8_t masks[] = {
        0, TECH_FAST_CART, TECH_FAST_CART | TECH_ARMOURED_LIFT,
        TECH_HEAVY_DRILL, TECH_HEAVY_DRILL | TECH_ARC, TECH_FAST_CART | TECH_HEAVY_DRILL,
        TECH_FAST_CART | TECH_ARMOURED_LIFT | TECH_HEAVY_DRILL,
        TECH_FAST_CART | TECH_HEAVY_DRILL | TECH_ARC,
        TECH_FAST_CART | TECH_ARMOURED_LIFT | TECH_HEAVY_DRILL | TECH_ARC
    };
    unsigned row, candidate, purchased, accepted = 0;
    const SimState *state = sim_state();

    for (row = 0; row < sizeof masks / sizeof masks[0]; ++row) {
        uint8_t mask = masks[row];
        for (candidate = 0; candidate < SIM_RESEARCH_COUNT; ++candidate) {
            uint8_t reason;
            uint16_t cash;
            sim_init(427);
            advance(280);
            for (purchased = 0; purchased < SIM_RESEARCH_COUNT; ++purchased) {
                if (mask & bits[purchased]) assert(sim_research(purchased) == P_OK);
            }
            assert(state->tech == mask);
            cash = state->cash;
            if (mask & bits[candidate]) {
                reason = P_OCCUPIED;
            } else if ((mask & prerequisites[candidate]) != prerequisites[candidate]) {
                reason = P_LOCKED;
            } else {
                reason = P_OK;
            }
            assert(mine_fsm_can(MINE_FSM_RESEARCH, mask, candidate) == (reason == P_OK));
            assert(sim_research(candidate) == reason);
            if (reason == P_OK) {
                assert(state->tech == (mask | bits[candidate]));
                assert(state->cash == cash - sim_research_cost(candidate));
                ++accepted;
            } else {
                assert(state->tech == mask && state->cash == cash);
            }
        }
    }
    assert(accepted == 12);
    puts("Research FSM roundtrip: nine reachable masks and twelve paid transitions");
}

static unsigned cart_trip(uint8_t upgrade)
{
    unsigned i, start = 0;
    sim_init(427);
    advance(280);
    if (upgrade) {
        assert(sim_research(SIM_HAULAGE) == P_OK);
        if (upgrade == 2) assert(sim_build(8, WORLD_FIRST_LEVEL_Y, B_FAST_CART) == P_OK);
    }
    for (i = 0; i < 400; ++i) {
        const SimCart *cart = &sim_state()->carts[0];
        if (!start && cart->phase == SIM_OUTBOUND) start = i + 1;
        if (start && cart->phase == SIM_UNLOADING) return i + 1 - start;
        sim_tick();
    }
    assert(0 && "cart trip did not complete");
    return 0;
}

static unsigned extraction(uint8_t upgrade)
{
    uint16_t before;
    sim_init(427);
    advance(280);
    if (upgrade) {
        assert(sim_research(SIM_EXTRACTION) == P_OK);
        if (upgrade == 2) assert(sim_build(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, B_HEAVY_DRILL) == P_OK);
    }
    before = sim_state()->extracted;
    advance(80);
    return sim_state()->extracted - before;
}

static void tier_two(void)
{
    unsigned i;
    uint8_t ore;
    sim_init(427);
    advance(330);
    assert(world_ore_tier(7, 24) == 2);
    while (world_shaft_bottom() < 24) {
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    }
    assert(sim_build(9, 24, B_TUNNEL) == P_OK);
    assert(sim_build(8, 24, B_TUNNEL) == P_OK);
    assert(sim_build(7, 24, B_TUNNEL) == P_OK);
    assert(sim_build(8, 24, B_LAMP) == P_OK);
    assert(sim_build(9, 24, B_RAIL) == P_OK);
    assert(sim_build(8, 24, B_RAIL) == P_OK);
    assert(sim_build(7, 24, B_DRILL) == P_TIER);
    assert(sim_build(7, 24, B_HEAVY_DRILL) == P_LOCKED);
    buy_research(SIM_EXTRACTION);
    assert(sim_build(7, 24, B_HEAVY_DRILL) == P_OK);
    ore = world_ore_remaining(7, 24);
    for (i = 0; i < 150 && world_ore_remaining(7, 24) == ore; ++i) sim_tick();
    assert(world_ore_remaining(7, 24) < ore);
}

static void replace_working_drill(void)
{
    const SimState *state = sim_state();
    const SimMachine *drill;
    unsigned i;
    uint16_t cash, spent;
    uint8_t ore, buffered, count;

    sim_init(427);
    advance(280);
    buy_research(SIM_EXTRACTION);
    drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    for (i = 0; i < 100u && !drill->ore; ++i) sim_tick();
    assert(drill->ore && drill->connected && drill->kind == B_DRILL);
    assert(sim_build_price(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_HEAVY_DRILL) == 24u);
    assert(sim_build_price(drill->x, drill->y, B_HEAVY_DRILL) == 14u);
    buffered = drill->ore;
    ore = world_ore_remaining(drill->x, drill->y);
    cash = state->cash;
    spent = state->spent;
    count = state->machine_count;
    assert(sim_build(drill->x, drill->y, B_HEAVY_DRILL) == P_OK);
    assert(state->cash == cash - 14u && state->spent == spent + 14u);
    assert(drill == sim_machine_at(drill->x, drill->y) && state->machine_count == count);
    assert(drill->kind == B_HEAVY_DRILL && drill->ore == buffered && drill->connected);
    assert(world_ore_remaining(drill->x, drill->y) == ore);
    assert(sim_build(drill->x, drill->y, B_HEAVY_DRILL) == P_OCCUPIED);
    assert(state->cash == cash - 14u && state->spent == spent + 14u);
    puts("Heavy Drill replacement: $10 reuse credit, ore and freight registration retained");
}

static void arc_footprint(uint8_t blocked)
{
    uint8_t revision;
    uint16_t cash, spent;
    unsigned i;
    sim_init(427);
    advance(280);
    for (i = 11; i <= 14; ++i) {
        assert(sim_build((uint8_t)i, 8, B_TUNNEL) == P_OK);
    }
    assert(sim_build(12, 8, B_LAMP) == P_OK);
    assert(sim_build(13, 8, B_TURRET) == P_OK);
    if (blocked) assert(sim_build(14, 8, B_TURRET) == P_OK);
    buy_research(SIM_EXTRACTION);
    buy_research(SIM_GUNNERY);
    for (i = 0; i < 1500 && sim_build_reason(13, 8, B_ARC) == P_FUNDS; ++i) sim_tick();
    revision = world_render_revision();
    cash = sim_state()->cash;
    spent = sim_state()->spent;
    if (blocked) {
        assert(sim_build(13, 8, B_ARC) == P_OCCUPIED);
        assert(world_building(13, 8) == B_TURRET);
        assert(world_building(14, 8) == B_TURRET);
        assert(world_render_revision() == revision);
        assert(sim_state()->cash == cash && sim_state()->spent == spent);
    } else {
        assert(sim_build(13, 8, B_ARC) == P_OK);
        assert(world_building(13, 8) == B_ARC);
        assert(world_building(14, 8) == B_ARC_CAPACITOR);
        assert(world_render_revision() == (uint8_t)(revision + 1));
        assert(sim_state()->cash == cash - sim_build_price(13, 8, B_ARC));
        assert(sim_state()->spent == spent + sim_build_price(13, 8, B_ARC));
        assert(sim_build(13, 8, B_ARC) != P_OK);
    }
}

int main(void)
{
    unsigned cart0, cart1, cart2, drill0, drill1, drill2;
    branches();
    research_state_roundtrip();
    cart0 = cart_trip(0); cart1 = cart_trip(1); cart2 = cart_trip(2);
    printf("cart trip: baseline %u, research %u, machine %u\n", cart0, cart1, cart2);
    assert(cart2 < cart1 && cart1 < cart0);
    drill0 = extraction(0); drill1 = extraction(1); drill2 = extraction(2);
    printf("extraction: baseline %u, research %u, machine %u\n", drill0, drill1, drill2);
    assert(drill1 > drill0 && drill2 > drill1);
    tier_two();
    tier_two(); /* The same seed reaches and extracts the same stratum again. */
    replace_working_drill();
    arc_footprint(0);
    arc_footprint(1);
    return 0;
}
