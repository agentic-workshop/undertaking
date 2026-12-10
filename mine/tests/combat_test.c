#include <assert.h>
#include <stdio.h>
#include "fsm.h"
#include "sim_internal.h"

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

static SimMachine *fixture_machine(uint8_t x, uint8_t y)
{
    const SimMachine *machine = sim_machine_at(x, y);

    assert(machine);
    return &mine_sim.machines[machine - mine_sim.machines];
}

static uint8_t machine_slot(const SimMachine *machine)
{
    return (uint8_t)(machine - mine_sim.machines);
}

static SimMachine *build_boiler(uint8_t x, uint8_t y)
{
    if (y != WORLD_SURFACE_Y) {
        uint8_t side = x < SHAFT_X;
        uint8_t cell = side ? SHAFT_X - 1u : SHAFT_X + 1u;

        sink_to(y);
        for (;;) {
            if (world_tunnel_frontier(cell, y)) assert(sim_build(cell, y, B_TUNNEL) == P_OK);
            if (cell == x) break;
            cell = side ? cell - 1u : cell + 1u;
        }
        if (!world_is_lit(x, y)) assert(sim_build(x, y, B_LAMP) == P_OK);
    }
    assert(sim_build(x, y, B_BOILER) == P_OK);
    return fixture_machine(x, y);
}

static void compare_boiler_dispatch(uint8_t surface, uint8_t demand)
{
    SimMachine *starter, *added;
    uint16_t paid;

    sim_init(427);
    mine_sim.cash = 1000;
    starter = fixture_machine(WORLD_START_BOILER_X, WORLD_SURFACE_Y);
    added = surface ? build_boiler(6u, WORLD_SURFACE_Y) : build_boiler(13u, WORLD_FIRST_LEVEL_Y);
    if (surface) {
        assert(sim_build(11u, WORLD_FIRST_LEVEL_Y, B_TUNNEL) == P_OK);
        assert(sim_build(12u, WORLD_FIRST_LEVEL_Y, B_TUNNEL) == P_OK);
        assert(sim_build(11u, WORLD_FIRST_LEVEL_Y, B_LAMP) == P_OK);
    }
    assert(sim_build(11u, WORLD_FIRST_LEVEL_Y, B_RAIL) == P_OK);
    assert(sim_build(12u, WORLD_FIRST_LEVEL_Y, B_DRILL) == P_OK);
    if (demand == 10u) {
        assert(sim_build(SHAFT_X - 1u, WORLD_SURFACE_Y, B_CRANE) == P_OK);
    } else {
        assert(sim_research(SIM_EXTRACTION) == P_OK);
        assert(sim_build(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, B_HEAVY_DRILL) == P_OK);
    }
    sim_tick_with_utilities(1, 0);
    assert(mine_sim.demand == (demand == 10u ? 4u : 5u) && mine_sim.power == 8u);
    assert(starter->powered && !added->powered && mine_sim.fuel_paid == 2u);

    /* Hold an unloading lift to compare the same composition of demands. */
    mine_sim.lift.phase = MINE_FREIGHT_UNLOADING;
    mine_sim.lift.load = SIM_CART_CAPACITY;
    mine_sim.lift.tier = 1u;
    starter->timer = 0;
    paid = mine_sim.fuel_paid;
    sim_tick_with_utilities(1, 0);
    assert(mine_sim.demand == demand && mine_sim.power == (surface ? 16u : 10u));
    assert(added->powered && added->timer == 31u && starter->powered == surface);
    assert(mine_sim.fuel_paid - paid == (surface ? 4 : 2));
    assert(mine_sim.lift.load == SIM_CART_CAPACITY);
    printf("Boiler peak location=%s demand=%u supply=%u fuel_charge=%u\n",
           surface ? "surface" : "gallery", demand, mine_sim.power, mine_sim.fuel_paid - paid);

    if (surface) {
        /* A second boiler cannot spend the reserve on a new coal charge. */
        mine_sim.cash = SIM_CASH_RESERVE;
        added->timer = 0;
    } else {
        /* Losing the efficient boiler switches back to the essential surface plant. */
        mine_sim.cash = 0;
        added->hp = 0;
    }
    sim_tick_with_utilities(1, 0);
    assert(mine_sim.demand == demand && mine_sim.power == 8u);
    assert(starter->powered && !added->powered && mine_sim.lift.load == SIM_CART_CAPACITY);
    assert((mine_sim.powered & (SIM_POWER_LIFT | SIM_POWER_CRANE | SIM_POWER_DRILL)) ==
           (SIM_POWER_LIFT | SIM_POWER_CRANE | SIM_POWER_DRILL));
    assert(mine_sim.cash == (surface ? SIM_CASH_RESERVE : 0u));
    assert(mine_sim.debt == (surface ? 0u : 2u));
}

static void boiler_dispatch(void)
{
    compare_boiler_dispatch(0, 9);
    compare_boiler_dispatch(1, 9);
    compare_boiler_dispatch(0, 10);
    compare_boiler_dispatch(1, 10);
}

static SimEnemy *fixture_enemy(uint8_t x, uint8_t y, uint8_t phase, uint8_t target)
{
    SimEnemy *enemy = &mine_sim.enemies[0];

    *enemy = (SimEnemy){
        .x = x, .y = y, .kind = SIM_THREAT_FUNGUS, .hp = 6u, .timer = 1u,
        .phase = phase, .target = target
    };
    return enemy;
}

static void boiler_preference(void)
{
    const uint8_t y = 24u;
    SimMachine *first, *second, *far, *pilot;
    SimEnemy *enemy;

    sim_init(427);
    mine_sim.cash = 1000;
    first = build_boiler(13u, y);
    second = build_boiler(7u, y);
    far = build_boiler(17u, y);
    sink_to(y + WORLD_SINK_STEP);
    pilot = fixture_machine(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
    first->powered = second->powered = far->powered = 1u;

    enemy = fixture_enemy(SHAFT_X, y, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(first));

    enemy = fixture_enemy(SHAFT_X - 1u, y, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(second));

    first->powered = 0;
    second->hp = 0;
    enemy = fixture_enemy(SHAFT_X, y, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(pilot));

    enemy = fixture_enemy(SHAFT_X + 1u, y, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(far));

    first->powered = 1u;
    mine_sim.steam_service = 0;
    enemy = fixture_enemy(SHAFT_X, y, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(pilot));

    mine_sim.steam_service = 1u;
    enemy = fixture_enemy(SHAFT_X, y + 1u, MINE_THREAT_ENTERING, 0);
    sim_threat_tick();
    assert(enemy->target == machine_slot(pilot));

    enemy = fixture_enemy(SHAFT_X, y + 1u, MINE_THREAT_ADVANCING, machine_slot(pilot));
    sim_threat_tick();
    assert(enemy->y == y && enemy->target == machine_slot(first));
    mine_sim.steam_service = 0;
    sim_threat_tick();
    assert(enemy->target == machine_slot(first));
    first->hp = 0;
    sim_threat_tick();
    assert(enemy->target == machine_slot(pilot));
    puts("Boiler preference: row-specific diversion, nearest and ties, six-tile boundary, cut and retarget");
}

static void boiler_junctions(void)
{
    const uint8_t upper = 18u;
    const uint8_t lower = 22u;
    SimMachine *reachable, *setback;
    SimEnemy *enemy;
    uint8_t pilot;
    unsigned ticks;

    sim_init(427);
    mine_sim.cash = 1000;
    reachable = build_boiler(SHAFT_X + 1u, upper);
    setback = build_boiler(SHAFT_X + 7u, lower);
    reachable->powered = setback->powered = 1u;
    sink_to(lower + WORLD_SINK_STEP);
    pilot = machine_slot(fixture_machine(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    enemy = fixture_enemy(SHAFT_X, lower + 1u, MINE_THREAT_ADVANCING, pilot);

    sim_threat_tick();
    assert(enemy->y == lower && enemy->target == pilot);
    for (ticks = 0; ticks < 30u && enemy->y > upper; ++ticks) sim_threat_tick();
    assert(enemy->y == upper && enemy->x == SHAFT_X);
    assert(enemy->target == machine_slot(reachable) && enemy->phase == MINE_THREAT_ATTACKING);
    puts("Hostile passed the out-of-range boiler at row 22 and diverted at row 18");
}

static void protect_boiler(void)
{
    const uint8_t y = 24u;
    const uint8_t x = SHAFT_X + 3u;
    SimMachine *boiler;
    SimEnemy *enemy;
    unsigned ticks;

    sim_init(427);
    mine_sim.cash = 1000;
    boiler = build_boiler(x, y);
    assert(sim_build(x - 1u, y, B_TURRET) == P_OK);
    fixture_machine(WORLD_START_BOILER_X, WORLD_SURFACE_Y)->hp = 0u;
    enemy = fixture_enemy(SHAFT_X, y, MINE_THREAT_ENTERING, 0);
    sim_tick();
    assert(enemy->target == machine_slot(boiler));
    assert(boiler->powered && (mine_sim.powered & SIM_POWER_DEFENCE));
    for (ticks = 0; ticks < 100u && enemy->hp; ++ticks) sim_tick();
    assert(!enemy->hp && boiler->hp && boiler->powered);
    printf("Powered turret preserved exposed boiler at %u/%u HP\n", boiler->hp, boiler->max_hp);
}

static void boiler_repair(void)
{
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    const uint8_t x = SHAFT_X + 3u;
    SimMachine *boiler;
    SimEnemy *enemy;
    SimLift held;
    unsigned ticks;

    sim_init(427);
    mine_sim.cash = 1000;
    boiler = build_boiler(x, y);
    /* Controlled upstream fault: remove the starter plant before the first load. */
    fixture_machine(WORLD_START_BOILER_X, WORLD_SURFACE_Y)->hp = 0;
    for (ticks = 0; ticks < 140u && !mine_sim.lift.load; ++ticks) sim_tick();
    assert(mine_sim.lift.load == SIM_CART_CAPACITY && mine_sim.lift.tier == 1u);
    assert(boiler->powered && mine_sim.power == 10u);

    held = mine_sim.lift;
    enemy = fixture_enemy(x - 1u, y, MINE_THREAT_ENTERING, 0);
    /* Hold the carrier while the unopposed hostile disables its live plant. */
    for (ticks = 0; ticks < 120u && boiler->hp; ++ticks) sim_tick_with_utilities(1, 0);
    assert(!boiler->hp && enemy->phase == MINE_THREAT_RETREATING);
    assert(sim_repair_cost(x, y) == 10u);
    sim_tick();
    assert(!mine_sim.power && !(mine_sim.powered & SIM_POWER_LIFT));
    assert(mine_sim.lift.load == held.load && mine_sim.lift.y == held.y);
    assert(mine_sim.lift.timer == held.timer && mine_sim.lift.phase == held.phase);
    assert(!mine_sim.sold && !mine_sim.revenue);

    mine_sim.cash = 0;
    assert(sim_repair(x, y) == P_OK && mine_sim.debt == 10u);
    assert(boiler->hp == boiler->max_hp);
    for (ticks = 0; ticks < 100u && !mine_sim.sold; ++ticks) sim_tick();
    assert(mine_sim.sold == held.load && mine_sim.revenue == held.load * sim_ore_price(held.tier));
    assert(!mine_sim.debt && mine_sim.power == 10u);
    printf("Boiler disabled: %u held ore sold for %u after a 10-credit repair\n",
           mine_sim.sold, mine_sim.revenue);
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
    boiler_dispatch();
    boiler_preference();
    boiler_junctions();
    protect_boiler();
    boiler_repair();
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
