#ifndef MINE_SCENARIO_CHECKS_H
#define MINE_SCENARIO_CHECKS_H

#include <assert.h>
#include <stdio.h>

#include "sim.h"

static void check_material_and_accounts(const SimState *state) {
    unsigned buffered = state->lift.load + state->crane_load + state->truck_load;
    for (unsigned i = 0; i < state->machine_count; ++i) buffered += state->machines[i].ore;
    for (unsigned i = 0; i < SIM_CART_COUNT; ++i) buffered += state->carts[i].load;
    assert(state->extracted == state->sold + buffered);
    assert(SIM_START_CASH + state->revenue + state->salvage ==
           (unsigned)state->cash + state->fuel_paid + state->wages_paid + state->spent);
}

static void checkpoint(const char *name, const SimState *state) {
    printf("%s tick=%u cash=%u extracted=%u sold=%u revenue=%u fuel=%u wages=%u "
           "spent=%u load(lift/crane/truck)=%u/%u/%u lift_y=%u lift_phase=%u "
           "power=%u demand=%u tech=%u wave=%u debt=%u\n",
           name, state->tick, state->cash, state->extracted, state->sold, state->revenue,
           state->fuel_paid, state->wages_paid, state->spent, state->lift.load,
           state->crane_load, state->truck_load, state->lift.y, state->lift.phase,
           state->power, state->demand, state->tech, state->wave, state->debt);
    check_material_and_accounts(state);
}

#endif
