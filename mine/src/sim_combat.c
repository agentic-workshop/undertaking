#include <stddef.h>

#include "fsm.h"
#include "sim_internal.h"

enum {
    TARGET_NONE = 254,
    TARGET_LIFT = 255,
    THREAT_ENTRY_TICKS = 6,
    THREAT_RETIRE_TICKS = 6,
    FIRST_WAVE_TICKS = 240,
    STARTER_WAVE_TICKS = 450,
    FIRST_WAVE_GAP = 164,
    MIN_WAVE_GAP = 64,
    WAVE_GAP_REDUCTION = 12
};

typedef struct {
    uint8_t hp;
    uint8_t step_ticks;
    uint8_t attack_ticks;
    uint8_t damage;
} ThreatProfile;

typedef struct {
    uint8_t range;
    uint8_t shot_ticks;
    uint8_t damage;
} DefenceProfile;

static const ThreatProfile threat_profiles[] = {
    {6, 4, 12, 2},  /* Fungus */
    {5, 3, 8, 1},   /* Vine */
    {12, 6, 16, 4}  /* Ooze */
};

static const DefenceProfile normal_defence = {5, 12, 2};
static const DefenceProfile arc_defence = {8, 8, 4};

static uint16_t wave_rng;
static uint8_t wave_countdown;
static uint8_t wave_gap;
static uint8_t wave_member;
static uint8_t wave_order;

static uint8_t distance(uint8_t from, uint8_t to)
{
    return from > to ? from - to : to - from;
}

static uint8_t enemy_distance(const SimEnemy *enemy, uint8_t x, uint8_t y)
{
    return distance(enemy->x, x) + distance(enemy->y, y);
}

static uint8_t step_towards(uint8_t from, uint8_t to)
{
    if (from < to) return from + 1;
    if (from > to) return from - 1;
    return from;
}

static void move_enemy(SimEnemy *enemy, uint8_t x, uint8_t y)
{
    /* Galleries connect through the shaft. Return there before changing depth. */
    if (enemy->y == y) {
        enemy->x = step_towards(enemy->x, x);
    } else if (enemy->x != SHAFT_X) {
        enemy->x = step_towards(enemy->x, SHAFT_X);
    } else {
        enemy->y = step_towards(enemy->y, y);
    }
}

static void set_enemy_state(SimEnemy *enemy, uint8_t event, uint8_t ticks)
{
    enemy->phase = mine_fsm_next(MINE_FSM_THREAT, enemy->phase, event);
    enemy->timer = ticks;
}

static uint8_t timer_elapsed(uint8_t *timer)
{
    if (*timer) --*timer;
    return *timer == 0;
}

static uint8_t choose_threat_target(void)
{
    uint8_t best = TARGET_NONE;
    uint8_t deepest_y = 0;
    uint8_t shaft_distance = WORLD_W;
    uint8_t i;

    for (i = 0; i < mine_sim.machine_count; ++i) {
        const SimMachine *machine = &mine_sim.machines[i];
        uint8_t offset;

        if (!machine->hp) continue;
        switch (machine->kind) {
        case B_DRILL:
        case B_HEAVY_DRILL:
        case B_TURRET:
        case B_ARC:
            break;
        default:
            continue;
        }
        offset = distance(machine->x, SHAFT_X);
        if (machine->y > deepest_y ||
            (machine->y == deepest_y && offset < shaft_distance)) {
            best = i;
            deepest_y = machine->y;
            shaft_distance = offset;
        }
    }

    if (best == TARGET_NONE && mine_sim.lift.hp) return TARGET_LIFT;
    return best;
}

static uint8_t *live_target(uint8_t target, uint8_t *x, uint8_t *y)
{
    SimMachine *machine;

    if (target == TARGET_LIFT && mine_sim.lift.hp) {
        *x = SHAFT_X;
        *y = WORLD_SURFACE_Y;
        return &mine_sim.lift.hp;
    }
    if (target >= mine_sim.machine_count) return NULL;
    machine = &mine_sim.machines[target];
    if (!machine->hp) return NULL;

    *x = machine->x;
    *y = machine->y;
    return &machine->hp;
}

static void advance_enemy(SimEnemy *enemy, const ThreatProfile *profile)
{
    uint8_t x, y;

    if (!live_target(enemy->target, &x, &y)) {
        enemy->target = choose_threat_target();
        if (!live_target(enemy->target, &x, &y)) {
            set_enemy_state(enemy, MINE_THREAT_NO_TARGET, profile->step_ticks);
            return;
        }
    }

    if (enemy_distance(enemy, x, y) > 1 && timer_elapsed(&enemy->timer)) {
        move_enemy(enemy, x, y);
        enemy->timer = profile->step_ticks;
    }

    if (enemy_distance(enemy, x, y) <= 1) {
        set_enemy_state(enemy, MINE_THREAT_REACHED_TARGET, profile->attack_ticks);
    }
}

static void attack_enemy(SimEnemy *enemy, const ThreatProfile *profile)
{
    uint8_t x, y;
    uint8_t damage = profile->damage;
    uint8_t *hp = live_target(enemy->target, &x, &y);

    if (!hp || enemy_distance(enemy, x, y) > 1) {
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, 0);
        return;
    }
    if (!timer_elapsed(&enemy->timer)) return;

    if (damage > 1 && (mine_sim.tech & TECH_ARMOURED_LIFT)) --damage;
    if (damage > 1 && enemy->target == TARGET_LIFT &&
        world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT) {
        --damage;
    }

    if (*hp > damage) {
        *hp -= damage;
        enemy->timer = profile->attack_ticks;
    } else {
        *hp = 0;
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_DISABLED_TARGET, profile->step_ticks);
    }
}

static void retire_enemy(SimEnemy *enemy, uint8_t event)
{
    set_enemy_state(enemy, event, 0);
    enemy->kind = SIM_THREAT_NONE;
    enemy->target = TARGET_NONE;
    enemy->hp = 0;
}

static void update_enemy(SimEnemy *enemy)
{
    const ThreatProfile *profile;

    if (enemy->phase == MINE_THREAT_IDLE) return;
    if (enemy->phase == MINE_THREAT_DESTROYED) {
        if (timer_elapsed(&enemy->timer)) retire_enemy(enemy, MINE_THREAT_RETIRE);
        return;
    }

    profile = &threat_profiles[enemy->kind - SIM_THREAT_FUNGUS];
    switch (enemy->phase) {
    case MINE_THREAT_ENTERING:
        if (timer_elapsed(&enemy->timer)) {
            enemy->target = choose_threat_target();
            set_enemy_state(enemy, MINE_THREAT_ACTIVATE, profile->step_ticks);
        }
        break;
    case MINE_THREAT_ADVANCING:
        advance_enemy(enemy, profile);
        break;
    case MINE_THREAT_ATTACKING:
        attack_enemy(enemy, profile);
        break;
    case MINE_THREAT_RETREATING:
        if (timer_elapsed(&enemy->timer)) {
            move_enemy(enemy, SHAFT_X, world_shaft_bottom());
            enemy->timer = profile->step_ticks;
        }
        if (enemy->x == SHAFT_X && enemy->y == world_shaft_bottom()) {
            retire_enemy(enemy, MINE_THREAT_EXITED);
        }
        break;
    default:
        break;
    }
}

static uint16_t next_wave_random(void)
{
    wave_rng ^= (uint16_t)(wave_rng << 7);
    wave_rng ^= wave_rng >> 9;
    wave_rng ^= (uint16_t)(wave_rng << 8);
    return wave_rng;
}

static uint8_t next_threat_kind(void)
{
    if (wave_member == 0) {
        wave_order = next_wave_random() & 1;
        wave_member = 1;
        return SIM_THREAT_FUNGUS;
    }
    if (wave_member == 1) {
        wave_member = 2;
        return SIM_THREAT_VINE + wave_order;
    }
    wave_member = 0;
    return SIM_THREAT_OOZE - wave_order;
}

static void spawn_threat(void)
{
    uint8_t i;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];

        if (enemy->phase != MINE_THREAT_IDLE) continue;
        enemy->kind = next_threat_kind();
        enemy->x = SHAFT_X;
        enemy->y = world_shaft_bottom();
        enemy->hp = threat_profiles[enemy->kind - SIM_THREAT_FUNGUS].hp;
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_SPAWN, THREAT_ENTRY_TICKS);
        if (mine_sim.wave < UINT8_MAX) ++mine_sim.wave;
        wave_countdown = wave_gap + (next_wave_random() & 15);
        if (wave_gap > MIN_WAVE_GAP + WAVE_GAP_REDUCTION) {
            wave_gap -= WAVE_GAP_REDUCTION;
        } else {
            wave_gap = MIN_WAVE_GAP;
        }
        return;
    }
}

static const DefenceProfile *defence_profile(const SimMachine *machine)
{
    if (machine->kind == B_TURRET) return &normal_defence;
    if (machine->kind == B_ARC) return &arc_defence;
    return NULL;
}

static SimEnemy *nearest_enemy(const SimMachine *machine, uint8_t range)
{
    SimEnemy *nearest = NULL;
    uint8_t closest = range + 1;
    uint8_t i;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];
        uint8_t offset;

        if (!enemy->hp) continue;
        offset = enemy_distance(enemy, machine->x, machine->y);
        if (offset < closest) {
            nearest = enemy;
            closest = offset;
        }
    }
    return nearest;
}

void sim_combat_init(uint16_t seed)
{
    uint8_t i;

    wave_rng = seed ? seed : 1;
    wave_countdown = FIRST_WAVE_TICKS;
    wave_gap = FIRST_WAVE_GAP;
    wave_member = 0;
    wave_order = 0;
    mine_sim.wave = 0;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];

        enemy->phase = MINE_THREAT_IDLE;
        enemy->kind = SIM_THREAT_NONE;
        enemy->hp = 0;
        enemy->timer = 0;
        enemy->target = TARGET_NONE;
    }
}

void sim_threat_tick(void)
{
    uint8_t i;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) update_enemy(&mine_sim.enemies[i]);
    if (!timer_elapsed(&wave_countdown)) return;
    /* Give the starter route time to pay out while the mine stays shallow. */
    if (!mine_sim.wave && mine_sim.tick < STARTER_WAVE_TICKS &&
        world_shaft_bottom() < WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE) return;
    spawn_threat();
}

uint8_t sim_defence_wants_power(const SimMachine *machine)
{
    const DefenceProfile *profile = defence_profile(machine);

    if (!profile || !machine->hp) return 0;
    return machine->timer || nearest_enemy(machine, profile->range);
}

void sim_defence_tick(SimMachine *machine)
{
    const DefenceProfile *profile = defence_profile(machine);
    SimEnemy *enemy;
    uint8_t damage;

    if (!profile || !machine->hp || !machine->powered ||
        !timer_elapsed(&machine->timer)) return;

    enemy = nearest_enemy(machine, profile->range);
    if (!enemy) return;

    damage = profile->damage;
    if (mine_sim.tech & TECH_ARC) ++damage;
    if (enemy->hp > damage) {
        enemy->hp -= damage;
    } else {
        enemy->hp = 0;
        enemy->target = TARGET_NONE;
        /* The threat stage also consumes a timer tick on the killing frame. */
        set_enemy_state(enemy, MINE_THREAT_KILLED, THREAT_RETIRE_TICKS + 1);
    }
    machine->timer = profile->shot_ticks;
}
