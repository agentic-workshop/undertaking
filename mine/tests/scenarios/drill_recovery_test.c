#include "fsm.h"
#include "scenario_checks.h"

enum { SEED = 2 };

static const SimMachine *starter(void) {
    const SimMachine *drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    assert(drill && drill->kind == B_DRILL);
    return drill;
}

static void services(const SimState *state, bool steam, bool labour) {
    sim_tick_with_services(steam, true, labour);
    check_material_and_accounts(state);
}

static void repair_under_service_constraints(uint8_t expected, bool steam, bool labour) {
    sim_init(SEED);
    const SimState *state = sim_state();
    const SimMachine *drill = starter();
    assert(drill->phase == MINE_DRILL_IDLE);
    services(state, false, true);
    assert(drill->phase == MINE_DRILL_NO_POWER);
    services(state, false, false);
    assert(drill->phase == MINE_DRILL_BLOCKED);
    services(state, false, true);
    assert(drill->phase == MINE_DRILL_NO_POWER);
    assert(sim_build(SHAFT_X, WORLD_FIRST_LEVEL_Y, B_SINK) == P_OK);
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_TUNNEL) == P_OK);
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL) == P_DARK);
    assert(sim_build(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_LAMP) == P_OK);
    check_material_and_accounts(state);

    while (drill->hp && state->tick < 650u) services(state, false, true);
    assert(state->wave && !drill->hp && drill->phase == MINE_DRILL_NO_POWER);
    services(state, false, true);
    assert(drill->phase == MINE_DRILL_DISABLED);
    assert(!state->cash && state->debt);
    unsigned debt = state->debt;
    assert(sim_repair(drill->x, drill->y) == P_OK);
    assert(drill->hp == drill->max_hp && state->debt > debt);
    services(state, steam, labour);
    assert(drill->phase == expected);
    printf("repaired drill steam=%u labour=%u hp=%u phase=%u ore=%u\n", steam, labour, drill->hp,
           drill->phase, world_ore_remaining(drill->x, drill->y));
    checkpoint("financed-repair-respected-restored-services", state);
}

static void repair_over_exhausted_site(void) {
    sim_init(SEED);
    const SimState *state = sim_state();
    const SimMachine *drill = starter();
    while (world_ore_remaining(drill->x, drill->y) && state->tick < 500u) services(state, true, true);
    assert(!world_ore_remaining(drill->x, drill->y) && drill->phase == MINE_DRILL_RUNNING);
    services(state, true, false);
    assert(drill->phase == MINE_DRILL_BLOCKED);
    services(state, true, true);
    assert(drill->phase == MINE_DRILL_IDLE);
    while (drill->hp && state->tick < 650u) services(state, true, true);
    assert(!drill->hp && state->lift.hp);
    services(state, true, true);
    assert(drill->phase == MINE_DRILL_DISABLED);
    unsigned paid = state->spent;
    assert(sim_repair(drill->x, drill->y) == P_OK);
    assert(state->spent > paid);
    services(state, true, true);
    assert(drill->phase == MINE_DRILL_IDLE && drill->hp == drill->max_hp);
    assert(!world_ore_remaining(drill->x, drill->y));
    checkpoint("repaired-drill-idled-over-exhausted-ore", state);
}

int main(void) {
    printf("scenario=drill-recovery seed=%u\n", SEED);
    repair_under_service_constraints(MINE_DRILL_NO_POWER, false, true);
    repair_under_service_constraints(MINE_DRILL_BLOCKED, false, false);
    repair_under_service_constraints(MINE_DRILL_RUNNING, true, true);
    repair_over_exhausted_site();
    return 0;
}
