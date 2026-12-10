#include "fsm.h"
#include "scenario_checks.h"

enum { SHIFT_TICKS = 1800 };

typedef struct {
    unsigned cash, sold, revenue, extracted, costs, wave, peak_threats;
    unsigned overlaps, paid_orders, repairs, paused_loaded_lift;
} Outcome;

static void manage_mine(const SimState *state, Outcome *outcome) {
    if (!(state->tech & TECH_FAST_CART) && sim_research_reason(SIM_HAULAGE) == P_OK) {
        assert(sim_research(SIM_HAULAGE) == P_OK);
        ++outcome->paid_orders;
    }
    if (sim_build_reason(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y, B_FAST_CART) == P_OK) {
        assert(sim_build(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y, B_FAST_CART) == P_OK);
        ++outcome->paid_orders;
    }
    const SimMachine *original = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    const SimMachine *backup = sim_machine_at(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y);
    const SimMachine *drill = original->hp < backup->hp ? original : backup;
    if (drill->hp <= drill->max_hp / 2u && sim_repair_reason(drill->x, drill->y) == P_OK) {
        assert(sim_repair(drill->x, drill->y) == P_OK);
        ++outcome->repairs;
    }
    if (state->lift.hp <= state->lift.max_hp / 2u && sim_repair_reason(SHAFT_X, WORLD_SURFACE_Y) == P_OK) {
        assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_OK);
        ++outcome->repairs;
    }
}

static Outcome run_shift(uint16_t seed, bool trace) {
    Outcome outcome = {0};
    sim_init(seed);
    const SimState *state = sim_state();
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL) == P_OK);
    assert(sim_build(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y, B_DRILL) == P_OK);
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
        for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) live += state->enemies[i].hp != 0;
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
    assert(outcome.paid_orders == 2u && outcome.repairs && outcome.sold >= 4u * SIM_CART_CAPACITY);
    if (trace) {
        printf("stress seed=%u overlaps=%u loaded_lift_pauses=%u peak_threats=%u orders=%u repairs=%u\n",
               seed, outcome.overlaps, outcome.paused_loaded_lift, outcome.peak_threats,
               outcome.paid_orders, outcome.repairs);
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
        assert(first.paused_loaded_lift == replay.paused_loaded_lift);
    }
    puts("stress replay matched all five seeds");
    return 0;
}
