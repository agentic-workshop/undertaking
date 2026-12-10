#include "fsm.h"
#include "scenario_checks.h"

enum { SEED = 2, DEEP_X = 12, DEEP_Y = 56, DEFENCE_X = 9 };

static void step(const SimState *state) {
    sim_tick();
    check_material_and_accounts(state);
    unsigned live = 0;
    for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *enemy = &state->enemies[i];
        if (enemy->hp) {
            ++live;
            assert(enemy->x < WORLD_W && enemy->y < WORLD_H);
            assert(enemy->kind >= SIM_THREAT_FUNGUS && enemy->kind <= SIM_THREAT_OOZE);
        }
    }
    assert(live <= SIM_ENEMY_CAPACITY && live <= state->wave);
}

static unsigned active_threats(const SimState *state) {
    unsigned count = 0;
    for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) count += state->enemies[i].hp != 0;
    return count;
}

static void require_deep_sale(const SimState *state, unsigned limit) {
    for (unsigned i = 0; i < limit; ++i) {
        unsigned sold = state->sold;
        unsigned revenue = state->revenue;
        step(state);
        unsigned units = state->sold - sold;
        if (!units) {
            assert(state->revenue == revenue);
        } else if (state->revenue - revenue == units * 12u) {
            assert(units == SIM_CART_CAPACITY);
            assert(state->truck_away == MINE_TRUCK_AWAY && state->truck_load == 0);
            return;
        } else {
            assert(state->revenue - revenue == units * 5u);
        }
    }
    assert(!"the seeded grade-three load must reach the exchange");
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    sim_init(SEED);
    const SimState *state = sim_state();
    printf("scenario=deep-exchange seed=%u footprint=(%u,%u) defence=(%u,%u)\n",
           SEED, DEEP_X, DEEP_Y, DEFENCE_X, DEEP_Y);
    unsigned deposit = world_ore_remaining(DEEP_X, DEEP_Y);
    assert(deposit > SIM_CART_CAPACITY && world_ore_tier(DEEP_X, DEEP_Y) == 3);
    assert(sim_build(DEEP_X, DEEP_Y, B_HEAVY_DRILL) == P_LOCKED);
    assert(sim_research(SIM_GUNNERY) == P_LOCKED);
    assert(state->tech == 0 && state->cash == SIM_START_CASH && state->spent == 0);
    checkpoint("deep-order-refused", state);

    while (sim_research_reason(SIM_EXTRACTION) != P_OK && state->tick < 150u) step(state);
    assert(state->sold && sim_research(SIM_EXTRACTION) == P_OK);
    assert(state->tech == TECH_HEAVY_DRILL);
    unsigned after_research = state->spent;
    assert(sim_research(SIM_EXTRACTION) == P_OCCUPIED && state->spent == after_research);
    assert(sim_build(DEEP_X, DEEP_Y, B_DRILL) == P_TIER);
    assert(sim_build(DEEP_X, DEEP_Y, B_HEAVY_DRILL) == P_ROUTE);
    checkpoint("surface-sale-funded-extraction", state);

    unsigned build_cost = sim_build_cost(B_RAIL) + sim_build_cost(B_HEAVY_DRILL);
    while (state->cash < build_cost + SIM_CASH_RESERVE && state->tick < 220u) step(state);
    assert(sim_build(DEEP_X - 1u, DEEP_Y, B_RAIL) == P_OK);
    assert(sim_build(DEEP_X, DEEP_Y, B_HEAVY_DRILL) == P_OK);
    const SimMachine *deep = sim_machine_at(DEEP_X, DEEP_Y);
    assert(deep && deep->tier == 3 && deep->connected);
    assert(state->spent == after_research + build_cost);
    assert(world_building(DEEP_X, DEEP_Y) == B_HEAVY_DRILL);
    checkpoint("deep-rail-and-drill-installed", state);

    while (deep->hp == deep->max_hp && state->tick < 320u) step(state);
    assert(deep->hp && deep->hp < deep->max_hp);
    assert(world_ore_remaining(DEEP_X, DEEP_Y) < deposit);
    assert(state->wave && active_threats(state));
    printf("wave-damaged-drill hp=%u/%u live=%u ore_remaining=%u\n", deep->hp, deep->max_hp,
           active_threats(state), world_ore_remaining(DEEP_X, DEEP_Y));
    checkpoint("wave-reached-deep-route", state);
    unsigned repair_cost = sim_repair_cost(DEEP_X, DEEP_Y);
    unsigned spent = state->spent;
    assert(sim_repair(DEEP_X, DEEP_Y) == P_OK);
    assert(deep->hp == deep->max_hp && state->spent == spent + repair_cost);

    while (deep->hp && state->tick < 420u) step(state);
    assert(deep->hp == 0 && active_threats(state));
    assert(deep->ore || state->carts[WORLD_LEVEL_COUNT - 1].load || state->lift.load);
    checkpoint("deep-drill-disabled-with-cargo-in-route", state);
    assert(sim_repair(DEEP_X, DEEP_Y) == P_OK);
    assert(deep->hp == deep->max_hp);
    require_deep_sale(state, 180);
    checkpoint("repaired-route-delivered-grade-three", state);

    while (state->wave < 3 && state->tick < 600u) step(state);
    assert(state->wave >= 3 && active_threats(state) >= 2 && deep->hp < deep->max_hp);
    spent = state->spent;
    assert(sim_research(SIM_GUNNERY) == P_OK);
    assert(sim_build(DEFENCE_X, DEEP_Y, B_TURRET) == P_OK);
    unsigned machines = state->machine_count;
    assert(sim_build(DEFENCE_X, DEEP_Y, B_ARC) == P_OK);
    assert(state->spent == spent + sim_research_cost(SIM_GUNNERY) +
           sim_build_cost(B_TURRET) + sim_build_cost(B_ARC));
    assert((state->tech & TECH_ARC) && world_building(DEFENCE_X, DEEP_Y) == B_ARC);
    assert(world_building(DEFENCE_X - 1u, DEEP_Y) == B_ARC_CAPACITOR);
    assert(state->machine_count == machines && sim_machine_at(DEFENCE_X - 1u, DEEP_Y) == NULL);
    const SimMachine *defence = sim_machine_at(DEFENCE_X, DEEP_Y);
    assert(defence && defence->kind == B_ARC && defence->hp == defence->max_hp);
    checkpoint("deep-sale-funded-gunnery-and-arc", state);

    unsigned live = active_threats(state);
    unsigned protected_health = deep->hp;
    for (unsigned i = 0; i < 32u && active_threats(state); ++i) step(state);
    assert(live >= 2 && active_threats(state) == 0);
    assert(deep->hp == protected_health && protected_health != 0);
    assert(sim_repair(DEEP_X, DEEP_Y) == P_OK && deep->hp == deep->max_hp);
    checkpoint("arc-cleared-route-and-drill-restored", state);
    require_deep_sale(state, 180);
    assert(deep->hp == deep->max_hp);
    checkpoint("defended-route-sustained-grade-three-sales", state);
    return 0;
}
