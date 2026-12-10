#include <assert.h>
#include <stdio.h>
#include "fsm.h"
#include "sim.h"

typedef struct {
    unsigned long hash;
    unsigned first_spawn;
    unsigned drill_shutdown;
    unsigned lift_shutdown;
    unsigned maximum_active;
    unsigned species;
    unsigned phases;
} Run;

static void sink_to(uint8_t depth)
{
    while (world_shaft_bottom() < depth) {
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    }
}

static void starter_invasion(void)
{
    const SimState *state = sim_state();
    sim_init(427);
    while (state->tick < 449) {
        sim_tick();
        assert(!state->wave);
    }
    assert(state->sold >= 7u * SIM_CART_CAPACITY);
    sim_tick();
    assert(state->wave == 1 && state->enemies[0].phase == MINE_THREAT_ENTERING);
    assert(state->enemies[0].x == SHAFT_X && state->enemies[0].y == world_shaft_bottom());
}

static Run undefended(uint16_t seed)
{
    Run run = {0};
    unsigned tick;
    sim_init(seed);
    for (tick = 1; tick <= 1800; ++tick) {
        unsigned active = 0;
        unsigned i;
        const SimMachine *drill;
        const SimState *state;

        sim_tick();
        state = sim_state();
        if (tick == 435) sink_to(56);
        drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
        if (!run.first_spawn && state->wave)
            run.first_spawn = tick;
        if (!run.drill_shutdown && !drill->hp)
            run.drill_shutdown = tick;
        if (!run.lift_shutdown && !state->lift.hp)
            run.lift_shutdown = tick;
        run.hash = run.hash * 33 + state->wave + drill->hp + state->lift.hp;

        for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
            const SimEnemy *enemy = &state->enemies[i];
            Terrain terrain;
            if (enemy->phase == MINE_THREAT_IDLE) {
                assert(enemy->kind == SIM_THREAT_NONE && enemy->hp == 0);
                continue;
            }
            assert(enemy->kind >= SIM_THREAT_FUNGUS && enemy->kind <= SIM_THREAT_OOZE);
            assert(enemy->x < WORLD_W && enemy->y < WORLD_H);
            terrain = world_terrain(enemy->x, enemy->y);
            assert(terrain == TERRAIN_SHAFT || terrain == TERRAIN_AIR);
            if (enemy->hp) ++active;
            run.hash = run.hash * 33 + enemy->x + 20 * enemy->y + 1280 * enemy->hp;
            run.hash = run.hash * 33 + enemy->kind + 4 * enemy->phase;
            run.species |= 1u << enemy->kind;
            run.phases |= 1u << enemy->phase;
        }
        if (active > run.maximum_active) run.maximum_active = active;
    }
    return run;
}

static unsigned defend(uint8_t arc, unsigned *approach_distance,
                       unsigned *damage)
{
    const uint8_t x = SHAFT_X + 3, y = 24;
    unsigned tick;
    uint8_t tunnel;

    sim_init(427);
    for (tick = 1; tick <= 435; ++tick) sim_tick();
    sink_to(28);
    for (tunnel = SHAFT_X + 1u; tunnel <= x + arc; ++tunnel) {
        assert(sim_build(tunnel, y, B_TUNNEL) == P_OK);
    }
    assert(sim_build(x - 1u, y, B_LAMP) == P_OK);
    assert(sim_build(x, y, B_TURRET) == P_OK);
    if (arc) {
        assert(sim_research(SIM_EXTRACTION) == P_OK);
        assert(sim_research(SIM_GUNNERY) == P_OK);
        assert(sim_build(x, y, B_ARC) == P_OK);
    }
    *approach_distance = 0;
    *damage = 0;

    for (; tick < 660; ++tick) {
        const SimState *state;
        const SimEnemy *first;
        sim_tick();
        state = sim_state();
        first = &state->enemies[0];
        if (!*damage && first->kind == SIM_THREAT_FUNGUS && first->hp < 6) {
            assert(state->powered & SIM_POWER_DEFENCE);
            *approach_distance = (first->x < x ? x - first->x : first->x - x)
                               + (first->y < y ? y - first->y : first->y - y);
            *damage = 6 - first->hp;
        }
        if (first->phase == MINE_THREAT_DESTROYED) {
            unsigned age;

            assert(first->hp == 0);
            for (age = 1; age < 6; ++age) {
                sim_tick();
                assert(first->phase == MINE_THREAT_DESTROYED);
            }
            sim_tick();
            assert(first->phase == MINE_THREAT_IDLE);
            for (age = 6; age < 12; ++age) sim_tick();
            return tick;
        }
        if (!state->wave) assert(!(state->powered & SIM_POWER_DEFENCE));
    }
    return 0;
}

static void repair(void)
{
    unsigned tick;

    sim_init(427);
    for (tick = 1; tick < 1100; ++tick) {
        const SimMachine *drill;
        uint8_t ore, cargo;
        uint16_t cash_before;
        sim_tick();
        drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
        if (drill->hp) continue;
        ore = drill->ore;
        cargo = sim_state()->lift.load;
        cash_before = sim_state()->cash;
        assert(sim_repair(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) == P_OK);
        assert(drill->hp == drill->max_hp);
        assert(drill->ore == ore && sim_state()->lift.load == cargo);
        assert(sim_state()->cash < cash_before);
        return;
    }
    assert(0 && "undefended drill must shut down");
}

static void armour(void)
{
    unsigned tick;
    uint8_t armoured_drill_hit = 0;
    const SimMachine *drill;

    sim_init(427);
    drill = sim_machine_at(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    assert(sim_research(SIM_HAULAGE) == P_OK);

    for (tick = 1; tick <= 1500; ++tick) {
        const SimState *state = sim_state();
        uint8_t lift_hp = state->lift.hp;
        unsigned strikes = 0;
        unsigned ooze_strikes = 0;
        unsigned i;

        for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
            const SimEnemy *enemy = &state->enemies[i];
            if (enemy->phase == MINE_THREAT_ATTACKING && enemy->timer == 1 &&
                enemy->x == SHAFT_X && enemy->y == WORLD_SURFACE_Y + 1) {
                ++strikes;
                if (enemy->kind == SIM_THREAT_OOZE) ++ooze_strikes;
            }
        }
        sim_tick();
        if (sim_research_reason(SIM_ARMOUR) == P_OK)
            assert(sim_research(SIM_ARMOUR) == P_OK);
        if (sim_build_reason(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT) == P_OK) {
            assert(sim_build(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT) == P_OK);
            assert(state->lift.hp == 32);
        }
        if (!armoured_drill_hit && drill->hp < drill->max_hp) {
            assert(drill->hp == drill->max_hp - 1);
            armoured_drill_hit = 1;
        }
        if (strikes == 1 && ooze_strikes == 1 && lift_hp > 2) {
            assert(armoured_drill_hit);
            assert(world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT);
            assert(state->lift.hp == lift_hp - 2);
            return;
        }
    }
    assert(0 && "ooze should strike the armoured lift");
}

static void wave_counter(void)
{
    unsigned tick;
    int continued = 0;

    sim_init(0);
    for (tick = 1; tick <= 22000; ++tick) {
        const SimState *state = sim_state();
        uint8_t wave = state->wave;
        unsigned i;

        sim_tick();
        assert(state->wave >= wave);
        if (wave != UINT8_MAX) continue;
        for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
            if (state->enemies[i].phase == MINE_THREAT_ENTERING) continued = 1;
        }
    }
    assert(sim_state()->wave == UINT8_MAX && continued);
}

int main(void)
{
    Run first = undefended(427), repeat = undefended(427), alternate = undefended(428);
    unsigned range_normal, range_arc, damage_normal, damage_arc;
    unsigned kill_normal, kill_arc;

    starter_invasion();
    printf("Undefended first spawn %u, drill shutdown %u, lift shutdown %u, max threats %u, species %02x, phases %02x\n",
           first.first_spawn, first.drill_shutdown, first.lift_shutdown, first.maximum_active, first.species, first.phases);
    assert(first.hash == repeat.hash && first.hash != alternate.hash);
    assert(first.first_spawn == 436);
    assert(first.drill_shutdown && first.lift_shutdown > first.drill_shutdown);
    assert(first.maximum_active == SIM_ENEMY_CAPACITY);
    assert(first.species == (1 << SIM_THREAT_FUNGUS) + (1 << SIM_THREAT_VINE) + (1 << SIM_THREAT_OOZE));
    assert(first.phases & (1u << MINE_THREAT_RETREATING));

    repair();
    armour();
    wave_counter();

    kill_normal = defend(0, &range_normal, &damage_normal);
    kill_arc = defend(1, &range_arc, &damage_arc);
    printf("Turret first hit at range %u for %u, kill tick %u. Arc at range %u for %u, kill tick %u.\n",
           range_normal, damage_normal, kill_normal, range_arc, damage_arc, kill_arc);
    assert(kill_normal && kill_arc && kill_arc < kill_normal);
    assert(range_arc > range_normal && damage_arc > damage_normal);
    return 0;
}
