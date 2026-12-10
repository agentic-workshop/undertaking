#include "fsm.h"
#include "scenario_checks.h"

enum { SHIFT_TICKS = 1800 };

typedef struct {
    unsigned cash, sold, revenue, extracted, costs, wave, peak_threats;
    unsigned overlaps, paid_orders, repairs, paused_loaded_lift, blocked_orders;
} Outcome;

typedef struct {
    uint8_t x, y, kind;
} Order;

static const Order orders[] = {
    {11, 8, B_TUNNEL}, {12, 8, B_TUNNEL}, {11, 8, B_LAMP},
    {11, 8, B_RAIL}, {12, 8, B_DRILL},
    {10, 8, B_SINK}, {10, 12, B_SINK}, {10, 16, B_SINK}, {10, 20, B_SINK},
    {10, 24, B_SINK}, {10, 28, B_SINK}, {10, 32, B_SINK}, {10, 36, B_SINK},
    {10, 40, B_SINK}, {10, 44, B_SINK}, {10, 48, B_SINK}, {10, 52, B_SINK},
    {9, 52, B_TUNNEL}, {9, 52, B_LAMP}, {9, 52, B_RAIL}, {9, 8, B_FAST_CART}
};

static void manage_mine(const SimState *state, Outcome *outcome) {
    const unsigned count = sizeof orders / sizeof *orders;
    const SimMachine *original = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    const SimMachine *backup = sim_machine_at(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y);
    const SimMachine *drill = backup && backup->hp < original->hp ? backup : original;
    if (drill->hp <= drill->max_hp / 2u && sim_repair_reason(drill->x, drill->y) == P_OK) {
        assert(sim_repair(drill->x, drill->y) == P_OK);
        ++outcome->repairs;
    }
    if (state->lift.hp <= state->lift.max_hp / 2u && sim_repair_reason(SHAFT_X, WORLD_SURFACE_Y) == P_OK) {
        assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
        ++outcome->repairs;
    }
    if (outcome->paid_orders == count) return;

    const Order *order = &orders[outcome->paid_orders];
    unsigned before = state->spent;
    if (order->kind == B_FAST_CART && !(state->tech & TECH_FAST_CART)) {
        uint8_t reason = sim_research_reason(SIM_HAULAGE);
        if (reason == P_OK) {
            assert(sim_research(SIM_HAULAGE) == P_OK);
            assert(state->spent == before + sim_research_cost(SIM_HAULAGE));
        } else {
            assert(reason == P_FUNDS && state->spent == before);
        }
        return;
    }
    uint8_t reason = sim_build_reason(order->x, order->y, order->kind);
    assert(state->spent == before);
    if (reason == P_FUNDS) {
        ++outcome->blocked_orders;
        return;
    }
    assert(reason == P_OK);
    assert(sim_build(order->x, order->y, order->kind) == P_OK);
    assert(state->spent == before + sim_build_price(order->x, order->y, order->kind));
    ++outcome->paid_orders;
}

static Outcome run_shift(uint16_t seed, bool trace) {
    Outcome outcome = {0};
    sim_init(seed);
    const SimState *state = sim_state();
    for (unsigned tick = 1; tick <= SHIFT_TICKS; ++tick) {
        manage_mine(state, &outcome);
        bool steam = tick % 77u < 62u;
        bool freight = tick % 113u < 88u;
        if (!steam && !freight) ++outcome.overlaps;
        const SimLift old_lift = state->lift;
        unsigned previous_sold = state->sold;
        unsigned previous_revenue = state->revenue;
        sim_tick_with_utilities(steam, freight);
        assert(state->tick == tick);
        check_material_and_accounts(state);
        if (!steam || !freight) {
            assert(state->lift.load == old_lift.load && state->lift.y == old_lift.y);
            if (old_lift.load) ++outcome.paused_loaded_lift;
        }
        if (!freight) assert(state->sold == previous_sold);
        assert(state->revenue - previous_revenue == (state->sold - previous_sold) * 5u);
        unsigned live = 0;
        assert(state->lift.y <= world_shaft_bottom());
        for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
            const SimEnemy *enemy = &state->enemies[i];
            if (!enemy->hp) continue;
            Terrain terrain = world_terrain(enemy->x, enemy->y);
            assert(terrain == TERRAIN_AIR || terrain == TERRAIN_SHAFT);
            ++live;
        }
        assert(live <= SIM_ENEMY_CAPACITY && live <= state->wave);
        if (live > outcome.peak_threats) outcome.peak_threats = live;
    }
    outcome.cash = state->cash;
    outcome.sold = state->sold;
    outcome.revenue = state->revenue;
    outcome.extracted = state->extracted;
    outcome.costs = state->fuel_paid + state->wages_paid + state->spent;
    outcome.wave = state->wave;
    assert(outcome.overlaps && outcome.paused_loaded_lift && outcome.peak_threats == SIM_ENEMY_CAPACITY);
    assert(outcome.paid_orders == sizeof orders / sizeof *orders && outcome.blocked_orders);
    assert(outcome.repairs && outcome.sold >= 4u * SIM_CART_CAPACITY);
    assert(world_level_y(WORLD_LEVEL_COUNT - 1u) == 52);
    assert(state->carts[WORLD_LEVEL_COUNT - 1u].y == 52 && world_rail_connected(9, 52));
    if (trace) {
        printf("stress seed=%u overlaps=%u loaded_lift_pauses=%u peak_threats=%u orders=%u unaffordable_ticks=%u repairs=%u\n",
               seed, outcome.overlaps, outcome.paused_loaded_lift, outcome.peak_threats,
               outcome.paid_orders, outcome.blocked_orders, outcome.repairs);
        checkpoint("stress-shift-completed", state);
    }
    return outcome;
}

int main(void) {
    static const uint16_t seeds[] = {0, 1, 2, 0x51a7u, UINT16_MAX};
    for (unsigned i = 0; i < sizeof seeds / sizeof *seeds; ++i) {
        Outcome first = run_shift(seeds[i], true);
        Outcome replay = run_shift(seeds[i], false);
        assert(first.cash == replay.cash && first.sold == replay.sold && first.revenue == replay.revenue);
        assert(first.extracted == replay.extracted && first.costs == replay.costs && first.wave == replay.wave);
        assert(first.peak_threats == replay.peak_threats && first.repairs == replay.repairs);
        assert(first.overlaps == replay.overlaps && first.paid_orders == replay.paid_orders);
        assert(first.blocked_orders == replay.blocked_orders);
        assert(first.paused_loaded_lift == replay.paused_loaded_lift);
    }
    puts("stress replay matched all five seeds");
    return 0;
}
