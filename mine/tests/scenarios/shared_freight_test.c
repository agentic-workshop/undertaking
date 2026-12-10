#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "sim_internal.h"

enum { SEED = 0x51a7u, WORKING_CASH = 1200u, SITE_COUNT = 6u, TRIPS = 2u, FIFTH_ROW = 22u };

typedef struct {
    uint8_t slot, dispatched, loaded, handed_off;
} Site;

static uint8_t machine_slot(uint8_t x, uint8_t y)
{
    const SimMachine *machine = sim_machine_at(x, y);
    assert(machine);
    return machine - mine_sim.machines;
}

static void build_face(uint8_t y, int step, Site *site)
{
    const uint8_t first = SHAFT_X + step;
    const uint8_t edge = step < 0 ? WORLD_GALLERY_LEFT : WORLD_GALLERY_RIGHT;
    uint8_t drill_x, x;
    for (drill_x = first + step; drill_x != edge && !world_ore_tier(drill_x, y);) {
        drill_x += step;
    }
    const uint8_t tier = world_ore_tier(drill_x, y);
    assert(tier);
    for (x = first; x != drill_x + step; x += step) {
        assert(sim_build(x, y, B_TUNNEL) == P_OK);
        if (!world_is_lit(x, y)) assert(sim_build(x, y, B_LAMP) == P_OK);
        if (x != drill_x) assert(sim_build(x, y, B_RAIL) == P_OK);
    }
    assert(sim_build(drill_x, y, tier == 1 ? B_DRILL : B_HEAVY_DRILL) == P_OK);
    site->slot = machine_slot(drill_x, y);
    assert(mine_sim.machines[site->slot].connected);
}

static void fill(Site *site)
{
    SimMachine *drill = &mine_sim.machines[site->slot];
    assert(!drill->ore);
    drill->ore = world_ore_take(drill->x, drill->y, SIM_CART_CAPACITY);
    assert(drill->ore == SIM_CART_CAPACITY);
    mine_sim.extracted += drill->ore;
}

static Site *site_for(Site *sites, uint8_t slot)
{
    for (unsigned i = 0; i != SITE_COUNT; ++i) {
        if (sites[i].slot == slot) return &sites[i];
    }
    assert(!"cart dispatched to an unexpected drill");
    return NULL;
}

int main(void)
{
    Site sites[SITE_COUNT] = {0};
    const SimState *state = sim_state();
    unsigned drains = 0, peak = 0, yielded_rows = 0;
    unsigned sales_value = 0;
    unsigned dispatches = 0;
    bool served[WORLD_H] = {false};
    static const uint8_t prices[] = {0u, 5u, 8u, 12u};

    sim_init(SEED);
    /* Fund all five paid routes before running the isolated freight service. */
    mine_sim.cash = WORKING_CASH;
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    while (world_shaft_bottom() < FIFTH_ROW) {
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    }
    sites[0].slot = machine_slot(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    build_face(11u, -1, &sites[1]);
    build_face(11u, 1, &sites[2]);
    build_face(14u, -1, &sites[3]);
    build_face(17u, 1, &sites[4]);
    build_face(FIFTH_ROW, 1, &sites[5]);
    assert(state->machines[sites[5].slot].tier == 2u);
    for (unsigned i = 0; i != SITE_COUNT; ++i) {
        fill(&sites[i]);
        sales_value += TRIPS * SIM_CART_CAPACITY * prices[state->machines[sites[i].slot].tier];
    }
    mine_sim.powered = SIM_POWER_LIFT | SIM_POWER_CRANE;
    mine_sim.machines[machine_slot(WORLD_START_CRANE_X, WORLD_SURFACE_Y)].powered = 1;

    while (state->sold < state->extracted && state->tick < 1200u) {
        SimCart before[SIM_CART_COUNT];
        bool occupied[WORLD_H] = {false};
        unsigned running = 0;
        memcpy(before, state->carts, sizeof before);
        ++mine_sim.tick;
        sim_freight_tick();
        unsigned custody = state->sold + state->lift.load + state->crane_load + state->truck_load;
        for (unsigned i = 0; i != state->machine_count; ++i) custody += state->machines[i].ore;
        for (unsigned i = 0; i != SIM_CART_COUNT; ++i) custody += state->carts[i].load;
        assert(custody == state->extracted);
        assert(WORKING_CASH + state->revenue == state->cash + state->spent);

        for (unsigned i = 0; i != SIM_CART_COUNT; ++i) {
            const SimCart *cart = &state->carts[i];
            const SimCart *prior = &before[i];
            if (cart->phase == SIM_IDLE) {
                assert(cart->y == SIM_CART_UNASSIGNED_Y && cart->x == SHAFT_X && !cart->load);
                if (prior->phase != SIM_IDLE) {
                    const SimLift *lift = &state->lift;
                    assert(prior->phase == SIM_UNLOADING && prior->load);
                    assert(lift->phase == SIM_RETURNING && lift->y == prior->y);
                    assert(lift->load == prior->load && lift->tier == prior->tier);
                    ++site_for(sites, prior->target)->handed_off;
                    ++drains;
                }
                continue;
            }
            Site *site = site_for(sites, cart->target);
            const SimMachine *drill = &state->machines[cart->target];
            assert(cart->y < WORLD_H && cart->y == drill->y && !occupied[cart->y]);
            occupied[cart->y] = true;
            if (!served[cart->y]) ++yielded_rows;
            served[cart->y] = true;
            ++running;
            if (prior->phase == SIM_IDLE) {
                assert(cart->phase == SIM_OUTBOUND && cart->x == SHAFT_X);
                if (++dispatches <= SITE_COUNT) assert(!site->dispatched);
                ++site->dispatched;
            } else {
                assert(cart->y == prior->y && cart->target == prior->target);
            }
            if (prior->phase == SIM_LOADING && cart->phase == SIM_RETURNING) {
                assert(cart->load == SIM_CART_CAPACITY && cart->tier == drill->tier);
                assert(cart->x == (drill->x < SHAFT_X ? drill->x + 1u : drill->x - 1u));
                if (++site->loaded < TRIPS) fill(site);
            }
        }
        if (running > peak) peak = running;
        if (state->tick == 1u) {
            assert(peak == SIM_CART_COUNT && yielded_rows == SIM_CART_COUNT);
            assert(state->carts[0].target == sites[0].slot);
        }
    }
    assert(state->sold == SITE_COUNT * TRIPS * SIM_CART_CAPACITY && state->revenue == sales_value);
    assert(drains == SITE_COUNT * TRIPS);
    assert(peak == SIM_CART_COUNT && yielded_rows == 5u);
    for (unsigned i = 0; i != SITE_COUNT; ++i) {
        assert(sites[i].dispatched == TRIPS && sites[i].loaded == TRIPS && sites[i].handed_off == TRIPS);
    }
    printf("shared-freight seed=%u tick=%u sites=%u rows=%u peak-carts=%u "
           "lift-transfers=%u sold=%u revenue=%u spent=%u\n",
           SEED, state->tick, SITE_COUNT, yielded_rows, peak, drains,
           state->sold, state->revenue, state->spent);
    return 0;
}
