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

static void paid_order(const SimState *state, uint8_t x, uint8_t y, uint8_t kind) {
    unsigned quoted = sim_build_price(x, y, kind);
    unsigned before = state->spent;
    assert(quoted && sim_build_reason(x, y, kind) == P_OK);
    assert(sim_build(x, y, kind) == P_OK && state->spent == before + quoted);
    check_material_and_accounts(state);
}

static void maintain_freight(const SimState *state) {
    for (unsigned i = 0; i < state->machine_count; ++i) {
        const SimMachine *machine = &state->machines[i];
        if ((machine->kind == B_DRILL || machine->kind == B_HEAVY_DRILL) &&
            machine->hp < machine->max_hp / 3u && world_ore_remaining(machine->x, machine->y)) {
            assert(sim_repair(machine->x, machine->y) == P_OK);
        }
    }
    if (state->lift.hp < state->lift.max_hp / 3u) {
        assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
    }
}

static void fund(const SimState *state, unsigned price) {
    unsigned limit = state->tick + 1500u;
    while ((state->cash < price + SIM_CASH_RESERVE || state->debt) &&
           state->tick < limit) {
        maintain_freight(state);
        step(state);
    }
    assert(state->cash >= price + SIM_CASH_RESERVE && !state->debt);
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
    assert(sim_build(DEEP_X - 1u, DEEP_Y, B_TUNNEL) == P_FRONTIER);
    assert(sim_research(SIM_GUNNERY) == P_LOCKED);
    assert(!state->tech && state->cash == SIM_START_CASH && !state->spent);
    checkpoint("deep-order-refused", state);

    fund(state, sim_research_cost(SIM_EXTRACTION));
    assert(state->sold && sim_research(SIM_EXTRACTION) == P_OK);
    assert(state->tech == TECH_HEAVY_DRILL);
    unsigned after_research = state->spent;
    assert(sim_research(SIM_EXTRACTION) == P_OCCUPIED && state->spent == after_research);
    checkpoint("surface-sale-funded-extraction", state);

    uint8_t y = WORLD_FIRST_LEVEL_Y, east = SHAFT_X + 1u;
    fund(state, sim_build_price(east, y, B_TUNNEL) +
         sim_build_price(WORLD_BACKUP_DRILL_X, y, B_TUNNEL) +
         sim_build_price(east, y, B_LAMP) + sim_build_price(east, y, B_RAIL) +
         sim_build_price(WORLD_BACKUP_DRILL_X, y, B_DRILL));
    paid_order(state, east, y, B_TUNNEL);
    paid_order(state, WORLD_BACKUP_DRILL_X, y, B_TUNNEL);
    paid_order(state, east, y, B_LAMP);
    paid_order(state, east, y, B_RAIL);
    paid_order(state, WORLD_BACKUP_DRILL_X, y, B_DRILL);
    checkpoint("first-surface-route-financed-east-seam", state);

    unsigned depth_price = 0;
    for (y = world_shaft_bottom(); y < DEEP_Y; y += WORLD_SINK_STEP) {
        depth_price += sim_build_price(SHAFT_X, y, B_SINK);
    }
    unsigned drill_price = sim_build_price(DEEP_X, DEEP_Y, B_HEAVY_DRILL);
    unsigned route_price = sim_build_price(east, DEEP_Y, B_TUNNEL) +
        sim_build_price(DEEP_X, DEEP_Y, B_TUNNEL) +
        sim_build_price(east, DEEP_Y, B_LAMP) + sim_build_price(east, DEEP_Y, B_RAIL);
    fund(state, depth_price + route_price + drill_price);
    unsigned spent = state->spent;
    while (world_shaft_bottom() < DEEP_Y) {
        paid_order(state, SHAFT_X, world_shaft_bottom(), B_SINK);
    }
    assert(state->spent == spent + depth_price && world_shaft_bottom() == DEEP_Y);
    assert(world_terrain(DEEP_X, DEEP_Y) == TERRAIN_ROCK);
    for (unsigned i = 0; i < SIM_CART_COUNT; ++i) {
        assert(state->carts[i].y != DEEP_Y);
    }
    paid_order(state, east, DEEP_Y, B_TUNNEL);
    paid_order(state, DEEP_X, DEEP_Y, B_TUNNEL);
    assert(sim_build(DEEP_X, DEEP_Y, B_HEAVY_DRILL) == P_DARK);
    paid_order(state, east, DEEP_Y, B_LAMP);
    assert(sim_build(DEEP_X, DEEP_Y, B_DRILL) == P_TIER);
    assert(sim_build(DEEP_X, DEEP_Y, B_HEAVY_DRILL) == P_ROUTE);
    paid_order(state, east, DEEP_Y, B_RAIL);
    paid_order(state, DEEP_X, DEEP_Y, B_HEAVY_DRILL);
    const SimMachine *deep = sim_machine_at(DEEP_X, DEEP_Y);
    assert(deep && deep->tier == 3 && deep->connected);
    assert(state->spent == spent + depth_price + route_price + drill_price);
    assert(world_building(DEEP_X, DEEP_Y) == B_HEAVY_DRILL);
    checkpoint("deep-rail-light-and-drill-installed", state);

    unsigned limit = state->tick + 300u;
    while (deep->hp == deep->max_hp && state->tick < limit) step(state);
    assert(deep->hp && deep->hp < deep->max_hp);
    assert(state->wave && active_threats(state));
    checkpoint("wave-reached-deep-route", state);
    unsigned repair_cost = sim_repair_cost(DEEP_X, DEEP_Y);
    spent = state->spent;
    assert(sim_repair(DEEP_X, DEEP_Y) == P_OK);
    assert(deep->hp == deep->max_hp && state->spent == spent + repair_cost);

    while (deep->hp && state->tick < limit + 200u) step(state);
    assert(deep->hp == 0 && active_threats(state));
    assert(world_ore_remaining(DEEP_X, DEEP_Y) < deposit);
    checkpoint("deep-drill-disabled-after-extracting-grade-three", state);
    assert(sim_repair(DEEP_X, DEEP_Y) == P_OK);
    assert(deep->hp == deep->max_hp);
    require_deep_sale(state, 300);
    checkpoint("repaired-route-delivered-grade-three", state);

    unsigned defence_price = sim_research_cost(SIM_GUNNERY) +
        sim_build_price(DEFENCE_X, DEEP_Y, B_TUNNEL) +
        sim_build_price(DEFENCE_X - 1u, DEEP_Y, B_TUNNEL) +
        sim_build_price(DEFENCE_X, DEEP_Y, B_LAMP) +
        sim_build_price(DEFENCE_X, DEEP_Y, B_TURRET) +
        sim_build_price(DEFENCE_X, DEEP_Y, B_ARC);
    fund(state, defence_price);
    spent = state->spent;
    assert(sim_research(SIM_GUNNERY) == P_OK);
    paid_order(state, DEFENCE_X, DEEP_Y, B_TUNNEL);
    paid_order(state, DEFENCE_X - 1u, DEEP_Y, B_TUNNEL);
    paid_order(state, DEFENCE_X, DEEP_Y, B_LAMP);
    paid_order(state, DEFENCE_X, DEEP_Y, B_TURRET);
    unsigned machines = state->machine_count;
    paid_order(state, DEFENCE_X, DEEP_Y, B_ARC);
    assert(state->spent == spent + defence_price);
    assert((state->tech & TECH_ARC) && world_building(DEFENCE_X, DEEP_Y) == B_ARC);
    assert(world_building(DEFENCE_X - 1u, DEEP_Y) == B_ARC_CAPACITOR);
    assert(state->machine_count == machines && sim_machine_at(DEFENCE_X - 1u, DEEP_Y) == NULL);
    const SimMachine *defence = sim_machine_at(DEFENCE_X, DEEP_Y);
    assert(defence && defence->kind == B_ARC && defence->hp == defence->max_hp);
    checkpoint("deep-sale-funded-gunnery-and-arc", state);

    if (deep->hp < deep->max_hp) assert(sim_repair(DEEP_X, DEEP_Y) == P_OK);
    unsigned destroyed = 0;
    for (unsigned i = 0; i < 240u && !destroyed; ++i) {
        step(state);
        for (unsigned slot = 0; slot < SIM_ENEMY_CAPACITY; ++slot) {
            if (state->enemies[slot].phase == MINE_THREAT_DESTROYED) ++destroyed;
        }
    }
    assert(destroyed && defence->powered && deep->hp == deep->max_hp);
    checkpoint("powered-arc-cleared-the-route", state);
    require_deep_sale(state, 300);
    assert(deep->hp == deep->max_hp);
    checkpoint("defended-route-sustained-grade-three-sales", state);
    return 0;
}
