#include <inttypes.h>
#include <string.h>

#include "scenario_checks.h"

enum { SEED = 3, OTHER_SEED = 4, PILOT_UNITS = 48 };

typedef struct {
    const char *name;
    uint8_t y, drill_x, lamp_x, kind, tier, unit_value;
    uint8_t tunnel_prices[5], lamp_price, rail_price, drill_price;
    unsigned construction_total;
} Plan;

static const Plan west = {
    .name = "west", .y = 20, .drill_x = 5, .lamp_x = 7, .kind = B_DRILL, .tier = 1,
    .unit_value = 5, .tunnel_prices = {3, 3, 4, 4, 5}, .lamp_price = 4, .rail_price = 5,
    .drill_price = 13, .construction_total = 83
};
static const Plan east = {
    .name = "east", .y = 24, .drill_x = 12, .lamp_x = 11, .kind = B_HEAVY_DRILL, .tier = 2,
    .unit_value = 8, .tunnel_prices = {4, 4}, .lamp_price = 5, .rail_price = 6,
    .drill_price = 26, .construction_total = 83
};

typedef enum { CART, LIFT, CRANE, TRUCK, SALE, STAGE_COUNT } FreightStage;

typedef struct {
    uint32_t initial_geology, initial_site, final_site;
    unsigned tick[STAGE_COUNT];
    unsigned cash, spent, fuel, wages, revenue, sold, extracted;
} Outcome;

static uint32_t digest_byte(uint32_t digest, uint8_t field) {
    return (digest ^ field) * UINT32_C(16777619);
}

static uint32_t site_digest(bool geology_only) {
    uint32_t digest = UINT32_C(2166136261);
    for (uint8_t y = 0; y < WORLD_H; ++y) {
        for (uint8_t x = 0; x < WORLD_W; ++x) {
            digest = digest_byte(digest, world_terrain(x, y));
            digest = digest_byte(digest, world_ore_remaining(x, y));
            if (!geology_only) {
                digest = digest_byte(digest, world_building(x, y));
                digest = digest_byte(digest, world_has_lamp(x, y));
                digest = digest_byte(digest, world_is_lit(x, y));
            }
        }
    }
    if (!geology_only) {
        digest = digest_byte(digest, world_shaft_bottom());
        for (uint8_t y = 0; y < WORLD_H; ++y) {
            digest = digest_byte(digest, world_gallery_open(y));
        }
    }
    return digest;
}

static void refuse(uint8_t x, uint8_t y, uint8_t kind, PlacementReason reason) {
    const SimState *state = sim_state();
    unsigned char before[sizeof *state];
    memcpy(before, state, sizeof before);
    uint32_t site = site_digest(false);
    uint8_t revision = world_render_revision();
    assert(sim_build_reason(x, y, kind) == reason);
    assert(sim_build(x, y, kind) == reason);
    assert(memcmp(before, state, sizeof before) == 0);
    assert(site_digest(false) == site && world_render_revision() == revision);
    printf("refused kind=%u x=%u y=%u reason=%s cash=%u spent=%u\n",
           kind, x, y, world_reason_text(reason), state->cash, state->spent);
}

static void build(uint8_t x, uint8_t y, uint8_t kind, unsigned price) {
    const SimState *state = sim_state();
    unsigned cash = state->cash;
    unsigned spent = state->spent;
    uint8_t revision = world_render_revision();
    assert(sim_build_price(x, y, kind) == price);
    assert(sim_build_reason(x, y, kind) == P_OK);
    assert(state->cash == cash && state->spent == spent && world_render_revision() == revision);
    assert(sim_build(x, y, kind) == P_OK);
    assert(state->cash == cash - price && state->spent == spent + price);
    assert(world_render_revision() != revision);
    printf("paid kind=%u x=%u y=%u amount=%u cash=%u spent=%u\n",
           kind, x, y, price, state->cash, state->spent);
    check_material_and_accounts(state);
}

static void step(const SimState *state) {
    sim_tick();
    check_material_and_accounts(state);
    assert(!state->debt);
}

static void pilot_shift(const SimState *state) {
    assert(world_shaft_bottom() == WORLD_FIRST_LEVEL_Y);
    assert(world_building(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == B_DRILL);
    assert(world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == PILOT_UNITS);
    assert(world_ore_remaining(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) >= SIM_CART_CAPACITY);
    assert(world_terrain(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) == TERRAIN_ROCK);
    assert(!world_gallery_open(20) && !world_gallery_open(24));
    assert(world_terrain(SHAFT_X, 20) == TERRAIN_ROCK);
    assert(world_terrain(SHAFT_X, 24) == TERRAIN_ROCK);
    refuse(SHAFT_X, WORLD_FIRST_LEVEL_Y + WORLD_SINK_STEP, B_SINK, P_FRONTIER);
    refuse(SHAFT_X - 1u, 20, B_TUNNEL, P_FRONTIER);
    assert(sim_build_price(WORLD_START_BOILER_X - 1u, WORLD_SURFACE_Y, B_BOILER) == 22);
    refuse(WORLD_START_BOILER_X - 1u, WORLD_SURFACE_Y, B_BOILER, P_FUNDS);

    while (state->sold < PILOT_UNITS && state->tick < 600u) step(state);
    assert(state->sold == PILOT_UNITS && state->extracted == PILOT_UNITS);
    assert(state->revenue == PILOT_UNITS * 5u && state->cash > SIM_START_CASH);
    assert(state->fuel_paid && state->wages_paid && !state->spent);
    assert(!world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    checkpoint("pilot-exhausted-and-settled", state);
}

static void develop(const SimState *state, const Plan *plan, const Plan *other) {
    const unsigned sink_prices[] = {8, 9, 10, 11};
    const int direction = plan->drill_x < SHAFT_X ? -1 : 1;
    const uint8_t apron = SHAFT_X + direction;
    const uint8_t dock = plan->drill_x - direction;
    const unsigned deposit = world_ore_remaining(plan->drill_x, plan->y);
    const unsigned research_price = plan->kind == B_HEAVY_DRILL ? 24u : 0u;
    unsigned sink = 0;
    assert(deposit > SIM_CART_CAPACITY);
    assert(world_ore_tier(plan->drill_x, plan->y) == plan->tier);
    assert(world_building(plan->drill_x, plan->y) == B_NONE);
    assert(state->cash >= SIM_CASH_RESERVE + plan->construction_total + research_price);
    while (world_shaft_bottom() < plan->y) {
        uint8_t bottom = world_shaft_bottom();
        assert(world_terrain(SHAFT_X, bottom + 1u) == TERRAIN_ROCK);
        assert(sink < sizeof sink_prices / sizeof *sink_prices);
        build(SHAFT_X, bottom, B_SINK, sink_prices[sink++]);
        assert(world_shaft_bottom() == bottom + WORLD_SINK_STEP);
        for (uint8_t y = bottom + 1u; y <= world_shaft_bottom(); ++y) {
            assert(world_terrain(SHAFT_X, y) == TERRAIN_SHAFT);
            assert(world_building(SHAFT_X, y) == B_NONE);
        }
        refuse(SHAFT_X, bottom, B_SINK, P_FRONTIER);
    }
    assert(world_terrain(SHAFT_X, plan->y + 1u) == TERRAIN_ROCK);
    refuse(apron + direction, plan->y, B_TUNNEL, P_FRONTIER);
    unsigned cut = 0;
    for (int x = apron; x != plan->drill_x + direction; x += direction) {
        assert(world_terrain(x, plan->y) == TERRAIN_ROCK);
        assert(world_terrain(x, plan->y - 1u) != TERRAIN_AIR);
        assert(cut < sizeof plan->tunnel_prices / sizeof *plan->tunnel_prices);
        build(x, plan->y, B_TUNNEL, plan->tunnel_prices[cut++]);
        assert(world_terrain(x, plan->y) == TERRAIN_AIR);
        assert(world_terrain(x, plan->y - 1u) == TERRAIN_AIR);
        assert(world_building(x, plan->y) == B_NONE);
        assert(!world_is_lit(x, plan->y));
        assert(world_gallery_open(plan->y) && world_is_gallery_pad(x, plan->y));
    }
    refuse(apron, plan->y, B_TUNNEL, P_OCCUPIED);
    refuse(apron, plan->y - 2u, B_TUNNEL, P_TUNNEL_FLOOR);
    assert(world_ore_remaining(plan->drill_x, plan->y) == deposit);
    refuse(apron, plan->y, B_RAIL, P_DARK);
    build(plan->lamp_x, plan->y, B_LAMP, plan->lamp_price);
    assert(world_has_lamp(plan->lamp_x, plan->y));
    assert(world_is_lit(apron, plan->y) && world_is_lit(plan->drill_x, plan->y));
    refuse(plan->lamp_x, plan->y, B_LAMP, P_OCCUPIED);
    if (research_price) {
        refuse(plan->drill_x, plan->y, B_HEAVY_DRILL, P_LOCKED);
        refuse(plan->drill_x, plan->y, B_DRILL, P_TIER);
        unsigned cash = state->cash;
        unsigned spent = state->spent;
        assert(sim_research(SIM_EXTRACTION) == P_OK);
        assert(state->tech & TECH_HEAVY_DRILL);
        assert(sim_research_cost(SIM_EXTRACTION) == research_price);
        assert(state->cash == cash - research_price && state->spent == spent + research_price);
        printf("paid research=extraction amount=%u cash=%u spent=%u\n",
               research_price, state->cash, state->spent);
    }
    refuse(plan->drill_x, plan->y, plan->kind, P_ROUTE);
    for (int x = apron; x != plan->drill_x; x += direction) {
        assert(!world_rail_connected(x, plan->y));
        build(x, plan->y, B_RAIL, plan->rail_price);
        assert(world_building(x, plan->y) == B_RAIL && world_rail_connected(x, plan->y));
    }
    assert(world_has_lamp(plan->lamp_x, plan->y));
    refuse(dock, plan->y, B_RAIL, P_OCCUPIED);
    build(plan->drill_x, plan->y, plan->kind, plan->drill_price);
    refuse(plan->drill_x, plan->y, plan->kind, P_OCCUPIED);
    assert(world_building(plan->drill_x, plan->y) == plan->kind);
    const SimMachine *drill = sim_machine_at(plan->drill_x, plan->y);
    assert(drill && drill->hp && drill->tier == plan->tier && drill->connected);
    assert(world_terrain(other->drill_x, other->y) == TERRAIN_ROCK);
    assert(world_building(other->drill_x, other->y) == B_NONE);
    assert(!world_is_lit(other->drill_x, other->y));
    assert(!world_rail_connected(other->drill_x, other->y));
    assert(state->spent == plan->construction_total + research_price);
    checkpoint("new-route-ready", state);
}

static void first_shipment(const SimState *state, const Plan *plan, Outcome *result) {
    const uint8_t dock = plan->drill_x < SHAFT_X ? plan->drill_x + 1u : plan->drill_x - 1u;
    const SimCart *cart = NULL;
    const SimLift *lift = &state->lift;
    const unsigned deposit = world_ore_remaining(plan->drill_x, plan->y);
    const unsigned funded = state->cash;
    const unsigned fuel = state->fuel_paid;
    const unsigned wages = state->wages_paid;
    const unsigned spent = state->spent;

    while (state->sold == PILOT_UNITS && state->tick < 800u) {
        step(state);
        assert(lift->y <= world_shaft_bottom());
        if (!result->tick[CART]) {
            for (unsigned i = 0; i < SIM_CART_COUNT; ++i) {
                if (state->carts[i].load && state->carts[i].y == plan->y) {
                    cart = &state->carts[i];
                    break;
                }
            }
        }
        if (!result->tick[CART] && cart) {
            const SimMachine *drill = sim_machine_at(plan->drill_x, plan->y);
            assert(cart->x == dock && cart->load == SIM_CART_CAPACITY && cart->tier == plan->tier);
            assert(&state->machines[cart->target] == drill);
            assert(world_ore_remaining(plan->drill_x, plan->y) < deposit);
            result->tick[CART] = state->tick;
        }
        if (!result->tick[LIFT] && lift->load) {
            assert(lift->y == plan->y && lift->target == WORLD_SURFACE_Y);
            assert(lift->load == SIM_CART_CAPACITY && lift->tier == plan->tier && cart && !cart->load);
            result->tick[LIFT] = state->tick;
        }
        if (!result->tick[CRANE] && state->crane_load) {
            assert(lift->y == WORLD_SURFACE_Y && !lift->load && state->crane_tier == plan->tier);
            result->tick[CRANE] = state->tick;
        }
        if (!result->tick[TRUCK] && state->truck_load) {
            assert(state->truck_tier == plan->tier);
            result->tick[TRUCK] = state->tick;
        }
    }
    assert(state->sold == PILOT_UNITS + SIM_CART_CAPACITY);
    assert(state->revenue == PILOT_UNITS * 5u + SIM_CART_CAPACITY * plan->unit_value);
    assert(state->truck_away == MINE_TRUCK_AWAY && !state->truck_load);
    assert(!world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    assert(deposit - world_ore_remaining(plan->drill_x, plan->y) == state->extracted - PILOT_UNITS);
    assert(state->fuel_paid > fuel && state->wages_paid > wages && state->spent == spent);
    assert(state->cash + (state->fuel_paid - fuel) + (state->wages_paid - wages) ==
           funded + SIM_CART_CAPACITY * plan->unit_value);
    result->tick[SALE] = state->tick;
    assert(result->tick[CART]);
    for (unsigned stage = LIFT; stage < STAGE_COUNT; ++stage) {
        assert(result->tick[stage] > result->tick[stage - 1u]);
    }
    printf("freight dock=(%u,%u) grade=%u cart=%u lift=%u crane=%u truck=%u sale=%u sale_receipt=%u\n",
           dock, plan->y, plan->tier, result->tick[CART], result->tick[LIFT], result->tick[CRANE],
           result->tick[TRUCK], result->tick[SALE], SIM_CART_CAPACITY * plan->unit_value);
    checkpoint("developed-route-paid-out", state);
}

static Outcome run(const Plan *plan, const Plan *other) {
    sim_init(SEED);
    const SimState *state = sim_state();
    Outcome result = {0};
    result.initial_geology = site_digest(true);
    result.initial_site = site_digest(false);
    printf("plan=%s seed=%u drill=(%u,%u) geology=%08" PRIx32 " site=%08" PRIx32 "\n",
           plan->name, SEED, plan->drill_x, plan->y, result.initial_geology, result.initial_site);
    pilot_shift(state);
    develop(state, plan, other);
    first_shipment(state, plan, &result);
    result.final_site = site_digest(false);
    result.cash = state->cash;
    result.spent = state->spent;
    result.fuel = state->fuel_paid;
    result.wages = state->wages_paid;
    result.revenue = state->revenue;
    result.sold = state->sold;
    result.extracted = state->extracted;
    printf("plan=%s final_site=%08" PRIx32 "\n", plan->name, result.final_site);
    return result;
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    const Outcome west_result = run(&west, &east);
    const Outcome east_result = run(&east, &west);
    const Outcome repeated = run(&west, &east);

    assert(west_result.initial_geology == east_result.initial_geology);
    assert(west_result.initial_site == east_result.initial_site);
    assert(west_result.final_site != east_result.final_site);
    assert(west_result.revenue != east_result.revenue);
    assert(west_result.initial_site == repeated.initial_site && west_result.final_site == repeated.final_site);
    assert(memcmp(west_result.tick, repeated.tick, sizeof repeated.tick) == 0);
    assert(west_result.cash == repeated.cash && west_result.spent == repeated.spent);
    assert(west_result.fuel == repeated.fuel && west_result.wages == repeated.wages);
    assert(west_result.revenue == repeated.revenue && west_result.sold == repeated.sold);
    assert(west_result.extracted == repeated.extracted);

    sim_init(OTHER_SEED);
    uint32_t changed_geology = site_digest(true);
    assert(changed_geology != west_result.initial_geology);
    printf("repeat=west identical changed_seed=%u geology=%08" PRIx32 "\n", OTHER_SEED, changed_geology);
    return 0;
}
