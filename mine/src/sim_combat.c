#include <stddef.h>

#include "fsm.h"
#include "sim_internal.h"
#ifdef MINE_HOURS
#include "hours/beasts.h"
#include "hours/engineering.h"
#include "hours/response.h"
#ifdef MINE_BANKED_ROM
#include "campaign.h"
#include "hours/machinery.h"
#include <gb/gb.h>
#endif
#include "hours/state.h"
#include "hours/workers.h"
#endif

enum {
    TARGET_NONE = 254,
    TARGET_LIFT = 255,
    SHOT_FLIGHT_TICKS = 2,
    SHOT_APPROACH_TICKS = SHOT_FLIGHT_TICKS + 1,
    THREAT_ENTRY_TICKS = 6,
    THREAT_RETIRE_TICKS = 6,
    FIRST_WAVE_TICKS = 240,
    STARTER_WAVE_TICKS = 450,
    FIRST_WAVE_GAP = 164,
    MIN_WAVE_GAP = 64,
    WAVE_GAP_REDUCTION = 12
};

#define BOILER_ATTRACTION_RANGE 6u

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
    {12, 6, 16, 4}, /* Ooze */
#ifdef MINE_HOURS
    {4, 2, 5, 1},   /* Bell mite */
    {9, 5, 11, 3},  /* Flintback */
    {13, 5, 15, 3}, /* Giant fungus */
    {19, 7, 18, 5}, /* Giant ooze */
#endif
};

static const DefenceProfile normal_defence = {5, 12, 2};
static const DefenceProfile arc_defence = {8, 8, 4};

SIM_LOCAL uint16_t wave_rng;
SIM_LOCAL uint8_t wave_countdown;
SIM_LOCAL uint8_t wave_gap;
SIM_LOCAL uint8_t wave_member;
SIM_LOCAL uint8_t wave_order;

static uint8_t distance(uint8_t from, uint8_t to)
{
    return from > to ? from - to : to - from;
}

static uint8_t enemy_distance(const SimEnemy *enemy, uint8_t x, uint8_t y)
{
    return distance(enemy->x, x) + distance(enemy->y, y);
}

#ifndef MINE_HOURS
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
#endif

static void set_enemy_state(SimEnemy *enemy, uint8_t event, uint8_t ticks)
{
    enemy->phase = mine_fsm_next(MINE_FSM_THREAT, enemy->phase, event);
    enemy->timer = ticks;
}

#ifdef MINE_HOURS
static void response_remove(uint8_t slot);
#endif

void sim_combat_remove_machine(uint8_t slot) MINE_BANKED
{
    uint8_t i;
#ifdef MINE_HOURS
    response_remove(slot);
#endif
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    hours_plant_remove(slot);
#endif
    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];

        if (enemy->target == slot) {
            enemy->target = TARGET_NONE;
            if (enemy->phase == MINE_THREAT_ATTACKING)
                set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, 0);
        } else if (enemy->target > slot && enemy->target < mine_sim.machine_count) {
            --enemy->target;
        }
    }
}

static uint8_t timer_elapsed(uint8_t *timer)
{
    if (*timer) --*timer;
    return *timer == 0;
}

static void set_defence_state(SimMachine *machine, uint8_t event)
{
    machine->phase = mine_fsm_next(MINE_FSM_DEFENCE, machine->phase, event);
}

static void abort_defence(SimMachine *machine)
{
    if (machine->kind != B_TURRET && machine->kind != B_ARC) return;
    if (machine->phase != MINE_DEFENCE_RISING &&
        machine->phase != MINE_DEFENCE_FIRING) return;

    set_defence_state(machine, MINE_DEFENCE_ABORT);
    machine->connected = machine->timer = 0;
}

static void release_defence_targets(uint8_t lock)
{
    uint8_t i;
    SimMachine *machine = mine_sim.machines;

    for (i = 0; i < mine_sim.machine_count; ++i, ++machine) {
        if (machine->connected == lock) abort_defence(machine);
    }
}

static void kill_enemy(SimEnemy *enemy)
{
    enemy->hp = 0;
    enemy->target = TARGET_NONE;
    /* The threat stage also consumes a timer tick on the killing frame. */
    set_enemy_state(enemy, MINE_THREAT_KILLED, THREAT_RETIRE_TICKS + 1);
    release_defence_targets((uint8_t)(enemy - mine_sim.enemies) + 1u);
}

#ifdef MINE_HOURS
enum {
    RESPONSE_RANGE = 3,
    RESPONSE_MOVE = 2,
    RESPONSE_AGE_MASK = 15,
    RESPONSE_SHIFT = 4,
    RESPONSE_CLOCK_MASK = 0x7f,
    RESPONSE_RETURN_LAST = 4,
    RESPONSE_DUE
};

/* One live field byte per post: phase, facing and ticks to act. Journals and
 * dormant pits retain the actual drill progress and enemy HP, not these poses. */
#ifdef MINE_BANKED_ROM
__at (0xdc50) static uint8_t response[SIM_MACHINE_CAPACITY];
__at (0xdc68) static uint8_t response_due;
__at (0xdc69) uint8_t response_hits;
typedef char ResponseFits[sizeof response <= 0x18u ? 1 : -1];
#else
static uint8_t response[SIM_MACHINE_CAPACITY];
static uint8_t response_due;
static uint8_t response_hits;
#endif

static uint8_t response_in_field(void)
{
#ifdef MINE_BANKED_ROM
    return (SVBK_REG & 6u) == 0u; /* CGB banks zero and one both map the field. */
#else
    return 1u;
#endif
}

static void response_reset(void)
{
    uint8_t i;
#ifdef MINE_BANKED_ROM
    /* Restoring a saved pit calls sim_init with its dormant bank mapped. */
    uint8_t old = campaign_bank(FIELD_BANK, 0);
#endif
    for (i = 0; i < SIM_MACHINE_CAPACITY; ++i) response[i] = 0;
    response_due = response_hits = 0;
#ifdef MINE_BANKED_ROM
    campaign_bank(old, 0);
#endif
}

static uint8_t response_phase(uint8_t state)
{
    return (state & RESPONSE_CLOCK_MASK) >> RESPONSE_SHIFT;
}

static uint8_t response_state(uint8_t facing, uint8_t phase, uint8_t age)
{
    return facing | (phase << RESPONSE_SHIFT) | age;
}

static uint8_t response_path(const SimMachine *m, uint8_t target_x)
{
    uint8_t x = m->x;
    while (x != target_x) {
        if (x < target_x) ++x;
        else --x;
        if (x == SHAFT_X) {
            if (world_terrain(x, m->y) != TERRAIN_SHAFT) return 0;
        } else if (!world_is_gallery_pad(x, m->y)) {
            return 0;
        }
    }
    return 1;
}

static SimEnemy *response_target(const SimMachine *m)
{
    uint8_t i, closest = RESPONSE_RANGE + 1u;
    SimEnemy *target = NULL;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];
        uint8_t gap;
        if (!enemy->hp || enemy->y != m->y ||
            (enemy->phase != MINE_THREAT_ADVANCING &&
             enemy->phase != MINE_THREAT_ATTACKING)) continue;
        gap = distance(enemy->x, m->x);
        if (gap >= closest || !response_path(m, enemy->x)) continue;
        closest = gap;
        target = enemy;
    }
    return target;
}

uint8_t hours_response_pose(uint8_t station) MINE_BANKED
{
    uint8_t state, phase;
    if (station >= mine_sim.machine_count || !response_in_field()) return HOURS_RESPONSE_WORK;
    state = response[station];
    if (!state || !mine_sim.labour_service || !mine_sim.machines[station].hp ||
        !hours_worker(station)) return HOURS_RESPONSE_WORK;
    phase = response_phase(state);
    if (phase == HOURS_RESPONSE_WORK) return HOURS_RESPONSE_WORK;
    if (phase == RESPONSE_DUE) phase = HOURS_RESPONSE_READY;
    if (phase == RESPONSE_RETURN_LAST) phase = HOURS_RESPONSE_RETURN;
    return (state & HOURS_RESPONSE_LEFT) | phase;
}

uint8_t hours_response_hit(uint8_t enemy) MINE_BANKED
{
    return enemy < SIM_ENEMY_CAPACITY && response_in_field() &&
           (response_hits & (1u << enemy));
}

uint8_t hours_response_work(uint8_t station) MINE_BANKED
{
    SimMachine *m = &mine_sim.machines[station];
    SimEnemy *enemy;
    uint8_t state, phase, age, facing;
    uint8_t posted = hours_worker(station);
    /* Unstaffed drills use the normal blocked state. Broken drills still
     * reach the drill stage so it can set their disabled state. */
    uint8_t can_work = posted || !m->hp;

    if (!response_in_field()) return can_work;
    state = response[station];
    phase = response_phase(state);
    age = state & RESPONSE_AGE_MASK;
    if (age) --age;
    if (!posted || !m->hp || !mine_sim.labour_service) {
        response[station] = age;
        return can_work;
    }

    facing = state & HOURS_RESPONSE_LEFT;
    enemy = response_target(m);
    if (!enemy) {
        if (phase == HOURS_RESPONSE_WORK || phase == RESPONSE_RETURN_LAST) {
            response[station] = age;
            return 1;
        }
        phase = phase == HOURS_RESPONSE_RETURN ? RESPONSE_RETURN_LAST : HOURS_RESPONSE_RETURN;
        response[station] = response_state(facing, phase, age);
        return 0;
    }

    if (enemy->x != m->x) facing = enemy->x < m->x ? HOURS_RESPONSE_LEFT : 0;
    if (phase == HOURS_RESPONSE_WORK || phase == HOURS_RESPONSE_RETURN ||
        phase == RESPONSE_RETURN_LAST) {
        if (age < RESPONSE_MOVE) age = RESPONSE_MOVE;
    }
    phase = age ? HOURS_RESPONSE_READY : RESPONSE_DUE;
    if (!age) response_due = 1;
    response[station] = response_state(facing, phase, age);
    return 0;
}

static void response_fire(void)
{
    uint8_t i;
    if (!response_in_field()) return;
    response_hits = 0;
    if (!response_due) return;
    response_due = 0;
    for (i = 0; i < mine_sim.machine_count; ++i) {
        SimMachine *m;
        SimEnemy *enemy;
        uint8_t facing, interval;
        if (response_phase(response[i]) != RESPONSE_DUE) continue;
        m = &mine_sim.machines[i];
        if (!m->hp) {
            response[i] = 0;
            continue;
        }
        facing = response[i] & HOURS_RESPONSE_LEFT;
        enemy = response_target(m);
        if (!enemy) {
            response[i] = response_state(facing, HOURS_RESPONSE_RETURN, 0u);
            continue;
        }
        if (enemy->x != m->x) facing = enemy->x < m->x ? HOURS_RESPONSE_LEFT : 0;
        response_hits |= 1u << (enemy - mine_sim.enemies);
        /* A hand's hit leaves the creature's target and windup intact. */
        if (enemy->hp > 1u) --enemy->hp;
        else {
            kill_enemy(enemy);
            --enemy->timer; /* The threat stage has already aged other kills. */
        }
        interval = HOURS_CREW_STRIKE_TICKS(hours_field_level(HX_DISCIPLINE));
        response[i] = response_state(facing, HOURS_RESPONSE_FLASH, interval);
    }
}

static void response_remove(uint8_t slot)
{
    if (!response_in_field()) return;
    for (; slot + 1u < mine_sim.machine_count; ++slot) response[slot] = response[slot + 1u];
    response[slot] = 0;
}
#endif

static uint8_t nearby_firing_boiler(const SimEnemy *enemy)
{
    uint8_t best = TARGET_NONE;
    uint8_t closest = BOILER_ATTRACTION_RANGE + 1u;
    uint8_t i;

    if (!mine_sim.steam_service || enemy->y <= WORLD_SURFACE_Y) return TARGET_NONE;
    for (i = 0; i < mine_sim.machine_count; ++i) {
        const SimMachine *machine = &mine_sim.machines[i];
        uint8_t offset;

        if (machine->kind != B_BOILER || machine->y != enemy->y ||
            !machine->hp || !machine->powered) continue;
        /* Installed boilers share a continuous gallery row with the shaft. */
        offset = distance(machine->x, enemy->x);
        if (offset < closest) {
            best = i;
            closest = offset;
        }
    }
    return best;
}

static uint8_t choose_threat_target(const SimEnemy *enemy)
{
    uint8_t best = nearby_firing_boiler(enemy);
    uint8_t deepest_y = 0;
    uint8_t shaft_distance = WORLD_W;
    uint8_t i;

#ifdef MINE_HOURS
    if (enemy->kind == SIM_THREAT_BELL_MITE) {
        uint8_t cart = hours_mite_cart(enemy, TARGET_NONE);
        if (cart != TARGET_NONE) return cart;
    }
    if (enemy->kind == SIM_THREAT_FLINTBACK) {
        uint8_t closest = UINT8_MAX;
        uint8_t defence = TARGET_NONE;
        for (i = 0; i < mine_sim.machine_count; ++i) {
            const SimMachine *machine = &mine_sim.machines[i];
            uint8_t offset;
            if (!machine->hp || (machine->kind != B_TURRET && machine->kind != B_ARC)) continue;
            offset = enemy_distance(enemy, machine->x, machine->y);
            if (offset >= closest) continue;
            defence = i;
            closest = offset;
        }
        if (defence != TARGET_NONE) return defence;
    }
#endif
    if (best != TARGET_NONE) return best;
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

#ifdef MINE_HOURS
static uint8_t targets_cart(uint8_t target)
{
    return target >= BEAST_CART_TARGET && target < BEAST_PUSH_TARGET;
}

static uint8_t target_position(uint8_t target, uint8_t *x, uint8_t *y)
{
    if (targets_cart(target)) return hours_cart_target(target, x, y);
    return live_target(target, x, y) != NULL;
}

uint8_t hours_beast_facing(const SimEnemy *enemy) MINE_BANKED
{
    uint8_t x, y;
    if (enemy->phase == MINE_THREAT_RETREATING) {
        return hours_beast_direction(enemy, SHAFT_X, world_shaft_bottom());
    }
    if (enemy->phase == MINE_THREAT_ATTACKING) {
        uint8_t direction = hours_beast_windup(enemy);
        if (direction) return direction;
    } else if (enemy->phase != MINE_THREAT_ADVANCING) {
        return 0;
    }
    if (!target_position(enemy->target, &x, &y)) return 0;
    return hours_beast_direction(enemy, x, y);
}

static uint8_t attack_interval(const SimEnemy *enemy, const ThreatProfile *profile)
{
    if (targets_cart(enemy->target)) return profile->attack_ticks;
    return profile->attack_ticks + 2u * hours_field_level(HX_ARMOUR);
}
#endif

static void advance_enemy(SimEnemy *enemy, const ThreatProfile *profile)
{
    uint8_t x, y;

#ifdef MINE_HOURS
    if (enemy->kind == SIM_THREAT_BELL_MITE) enemy->target = hours_mite_cart(enemy, enemy->target);
    if (!target_position(enemy->target, &x, &y)) {
        enemy->target = choose_threat_target(enemy);
        if (!target_position(enemy->target, &x, &y)) {
#else
    if (!live_target(enemy->target, &x, &y)) {
        enemy->target = choose_threat_target(enemy);
        if (!live_target(enemy->target, &x, &y)) {
#endif
            set_enemy_state(enemy, MINE_THREAT_NO_TARGET, profile->step_ticks);
            return;
        }
    }

    if (enemy_distance(enemy, x, y) > 1 && timer_elapsed(&enemy->timer)) {
        uint8_t previous_y = enemy->y;
#ifdef MINE_HOURS
        uint8_t direction = hours_beast_direction(enemy, x, y);
        if (hours_beast_step(enemy, direction) == BEAST_BRACING) {
            enemy->target = BEAST_PUSH_TARGET + direction - BEAST_UP;
            set_enemy_state(enemy, MINE_THREAT_REACHED_TARGET, BEAST_WINDUP_TICKS);
            return;
        }
#else
        move_enemy(enemy, x, y);
#endif
        enemy->timer = profile->step_ticks;
        if (enemy->y != previous_y && world_gallery_open(enemy->y)) {
            uint8_t boiler = nearby_firing_boiler(enemy);
            if (boiler != TARGET_NONE) {
                enemy->target = boiler;
                x = mine_sim.machines[boiler].x;
                y = enemy->y;
            }
        }
    }

    if (enemy_distance(enemy, x, y) <= 1) {
#ifdef MINE_HOURS
        set_enemy_state(enemy, MINE_THREAT_REACHED_TARGET, attack_interval(enemy, profile));
#else
        set_enemy_state(enemy, MINE_THREAT_REACHED_TARGET, profile->attack_ticks);
#endif
    }
}

static void attack_enemy(SimEnemy *enemy, const ThreatProfile *profile)
{
    uint8_t x, y;
    uint8_t damage = profile->damage;
    uint8_t *hp;

#ifdef MINE_HOURS
    uint8_t direction = hours_beast_windup(enemy);
    if (direction) {
        if (!timer_elapsed(&enemy->timer)) return;
        hours_beast_push(enemy, direction);
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, profile->step_ticks);
        return;
    }
    if (targets_cart(enemy->target)) {
        if (!hours_cart_target(enemy->target, &x, &y) || enemy_distance(enemy, x, y) > 1) {
            enemy->target = TARGET_NONE;
            set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, profile->step_ticks);
        } else if (timer_elapsed(&enemy->timer)) {
            hours_cart_brake(enemy->target);
#ifdef MINE_BANKED_ROM
            hours_plant_strike(enemy - mine_sim.enemies, HOURS_PLANT_CART + enemy->target - BEAST_CART_TARGET);
#endif
            enemy->target = TARGET_NONE;
            set_enemy_state(enemy, MINE_THREAT_DISABLED_TARGET, profile->step_ticks);
        }
        return;
    }
#endif
    hp = live_target(enemy->target, &x, &y);
    if (!hp || enemy_distance(enemy, x, y) > 1) {
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, 0);
        return;
    }
    if (!timer_elapsed(&enemy->timer)) return;

#ifndef MINE_HOURS
    if (damage > 1 && (mine_sim.tech & TECH_ARMOURED_LIFT)) --damage;
#endif
    if (damage > 1 && enemy->target == TARGET_LIFT &&
        world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT) {
        --damage;
    }

#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    hours_plant_strike(enemy - mine_sim.enemies,
                      enemy->target == TARGET_LIFT ? HOURS_PLANT_LIFT : enemy->target);
#endif
    if (*hp > damage) {
        *hp -= damage;
#ifdef MINE_HOURS
        enemy->timer = attack_interval(enemy, profile);
#else
        enemy->timer = profile->attack_ticks;
#endif
    } else {
        *hp = 0;
        if (enemy->target != TARGET_LIFT) abort_defence(&mine_sim.machines[enemy->target]);
        enemy->target = TARGET_NONE;
        set_enemy_state(enemy, MINE_THREAT_DISABLED_TARGET, profile->step_ticks);
    }
}

static void retire_enemy(SimEnemy *enemy, uint8_t event)
{
    /* Release pending shots before the wave stage can reuse this slot. */
    if (event == MINE_THREAT_EXITED) {
        release_defence_targets((uint8_t)(enemy - mine_sim.enemies) + 1u);
    }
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
            enemy->target = choose_threat_target(enemy);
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
#ifdef MINE_HOURS
            uint8_t direction = hours_beast_direction(enemy, SHAFT_X, world_shaft_bottom());
            (void)hours_beast_step(enemy, direction);
#else
            move_enemy(enemy, SHAFT_X, world_shaft_bottom());
#endif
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
#ifdef MINE_HOURS
    static const uint8_t mixed_wave[] = {
        SIM_THREAT_GIANT_FUNGUS, SIM_THREAT_BELL_MITE, SIM_THREAT_GIANT_OOZE,
        SIM_THREAT_FLINTBACK, SIM_THREAT_FUNGUS, SIM_THREAT_VINE, SIM_THREAT_OOZE
    };

    if (mine_sim.wave >= 3u) {
        uint8_t index = mine_sim.wave == UINT8_MAX ? (uint8_t)next_wave_random() : mine_sim.wave - 3u;
        return mixed_wave[index % sizeof mixed_wave];
    }
#endif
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

#ifdef MINE_HOURS
    if (!hours_beast_entrance_clear()) return;
#endif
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

static uint8_t nearest_enemy(const SimMachine *machine, uint8_t range)
{
    uint8_t nearest = 0;
    uint8_t closest = range + 1;
    uint8_t i;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];
        uint8_t offset;

        if (!enemy->hp) continue;
        offset = enemy_distance(enemy, machine->x, machine->y);
        if (offset < closest) {
            nearest = i + 1u;
            closest = offset;
        }
    }
    return nearest;
}

void sim_combat_init(uint16_t seed) MINE_BANKED
{
    uint8_t i;

#ifdef MINE_HOURS
    response_reset();
#endif
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    hours_plant_reset();
#endif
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

void sim_threat_tick(void) MINE_BANKED
{
    uint8_t i;

#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    hours_plant_age();
#endif
    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) update_enemy(&mine_sim.enemies[i]);
#ifdef MINE_HOURS
    /* A working turret or a creature can settle the encounter before a hand
     * acts. Recheck the post and local target against that new state. */
    response_fire();
#endif
    if (!timer_elapsed(&wave_countdown)) return;
    /* Give the starter route time to pay out while the mine stays shallow. */
    if (!mine_sim.wave && mine_sim.tick < STARTER_WAVE_TICKS &&
        world_shaft_bottom() < WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE) return;
    spawn_threat();
}

uint8_t sim_defence_wants_power(const SimMachine *machine) MINE_BANKED
{
    const DefenceProfile *profile = defence_profile(machine);

    if (!profile || !machine->hp) return 0;
    return machine->timer || machine->connected || nearest_enemy(machine, profile->range);
}

static void settle_defence(SimMachine *machine)
{
    set_defence_state(machine, MINE_DEFENCE_SETTLE);
    machine->connected = machine->tier = 0;
}

void sim_defence_reset(SimMachine *machine) MINE_BANKED
{
    if (machine->phase == MINE_DEFENCE_IMPACT) settle_defence(machine);
    else abort_defence(machine);
}

static void hit_enemy(SimMachine *machine, SimEnemy *enemy, const DefenceProfile *profile)
{
    uint8_t damage = profile->damage;

    /* Save the point of contact before the threat can move or retire. */
    machine->connected |= enemy->x << SIM_DEFENCE_CONTACT_SHIFT;
    machine->tier = enemy->y;
    machine->timer = profile->shot_ticks - SHOT_APPROACH_TICKS;
    set_defence_state(machine, MINE_DEFENCE_HIT);
#ifdef MINE_HOURS
    damage += hours_field_level(HX_GUNNERY);
#else
    if (mine_sim.tech & TECH_ARC) ++damage;
#endif
    if (enemy->hp > damage) {
        enemy->hp -= damage;
#ifdef MINE_HOURS
        if (hours_beast_windup(enemy)) {
            enemy->target = TARGET_NONE;
            set_enemy_state(enemy, MINE_THREAT_LOST_TARGET, BEAST_WINDUP_TICKS);
        }
#endif
    } else {
        kill_enemy(enemy);
    }
}

void sim_defence_tick(SimMachine *machine) MINE_BANKED
{
    const DefenceProfile *profile = defence_profile(machine);
    SimEnemy *enemy;

    if (machine->phase == MINE_DEFENCE_IMPACT) {
        settle_defence(machine);
        if (machine->powered) --machine->timer;
        return;
    }
    /* Allocation clears powered whenever machine HP is zero. */
#ifdef MINE_HOURS
    if (!machine->powered || !mine_sim.labour_service || !hours_worker(machine - mine_sim.machines)) {
#else
    if (!machine->powered) {
#endif
        abort_defence(machine);
        return;
    }
    if (machine->phase == MINE_DEFENCE_DOWN) {
        if (!timer_elapsed(&machine->timer)) return;
        machine->connected = nearest_enemy(machine, profile->range);
        if (machine->connected) set_defence_state(machine, MINE_DEFENCE_ACQUIRE);
        return;
    }

    enemy = &mine_sim.enemies[machine->connected - 1u];
    /* Threat death and retirement cancel every pending lock at the source. */
    if (machine->phase == MINE_DEFENCE_RISING) {
        machine->timer = SHOT_FLIGHT_TICKS;
        set_defence_state(machine, MINE_DEFENCE_FIRE);
    } else if (timer_elapsed(&machine->timer)) {
        hit_enemy(machine, enemy, profile);
    }
}
