#include <string.h>
#ifdef MINE_BANKED_ROM
#include <gb/gb.h>
#endif
#include "voices.h"
#include "voices_gen.h"
#include "cash.h"
#include "hours/beasts.h"
#include "hours/field.h"
#include "hours/fuel.h"
#include "hours/response.h"
#include "ui.h"
#include "zoom_controls.h"

enum {
    NO_VOICE = 0xffu,
    VOICE_STEADY = 1u,
    VOICE_RECENT,
    VOICE_CONTACT,
    VOICE_COMBAT,
    VOICE_IMMINENT,
    VOICE_ATTACK,
    VOICE_TICKS = 6u,
    VOICE_BREATH = 9u,
    VOICE_WELCOME = 3u,
    VOICE_AFTER_CONTACT = 4u, /* A history marker with an unused slot code. */
    VOICE_CURSOR_MASK = 31u,
    VOICE_PIT_SHIFT = 5u
};

typedef struct {
    VoiceAnswer answer;
    uint16_t tick, sold;
    uint8_t sale, session, cursor, ttl, rest, priority, last_line;
    uint8_t posts[3], contact[HOURS_CREW_SLOTS], turns[HOURS_CREW_SLOTS / 4u];
} VoiceState;
typedef char VoiceStateFits[sizeof(VoiceState) <= 0x30u ? 1 : -1];

#ifdef MINE_BANKED_ROM
#define V (*(VoiceState *)0xdc70u)
#else
VoiceAnswer voice_answer;
static VoiceState voice_state;
#define V voice_state
#endif

extern uint8_t payroll_timer, wages_owed;

static uint8_t field_mapped(void)
{
#ifdef MINE_BANKED_ROM
    return (SVBK_REG & 6u) == 0u;
#else
    return 1u;
#endif
}

void voices_clear(void) MINE_BANKED
{
    if (!field_mapped()) return;
    memset(&V, 0, sizeof V);
    VOICE.line = 0u;
}

static uint8_t is_posted(uint8_t i)
{
    return (hours_field_posts[i >> 3] & (1u << (i & 7u))) != 0u;
}

static uint8_t is_drill(const SimMachine *m)
{
    return m->kind == B_DRILL || m->kind == B_HEAVY_DRILL;
}

static uint8_t in_view(const SimMachine *m)
{
    if (mine_zoom_request.scale == MINE_ZOOM_1X)
        return (uint8_t)(m->y - ui.scroll) < UI_VIEW_ROWS;
    if (mine_zoom_request.scale != MINE_ZOOM_3X) return 0u;
    /* The renderer needs a full cell vertically to join paper to the hand. */
    uint8_t x = m->x * 3u + 1u - mine_zoom_request.x_tiles;
    uint8_t y = m->y * 3u - mine_zoom_request.y_tiles;
    return x < 20u && y < UI_VIEW_ROWS - 2u;
}

static uint8_t intact_answer(void)
{
    uint8_t post = VOICE.station;
    if (post >= mine_sim.machine_count || !is_posted(post)) return 0u;
    const SimMachine *m = &mine_sim.machines[post];
    return m->x == VOICE.x && m->y == VOICE.y && in_view(m);
}

void voices_resume(void) MINE_BANKED
{
    if (!field_mapped()) return;
    if (V.session != ui.session || V.tick != mine_sim.tick ||
        (V.cursor >> VOICE_PIT_SHIFT) != hours_field_active() ||
        memcmp(V.posts, hours_field_posts, sizeof V.posts))
        voices_clear();
}

static uint8_t current_contact(const SimMachine *m)
{
    uint8_t nearest = 5u, selected = NO_VOICE;
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *enemy = &mine_sim.enemies[i];
        if (!enemy->hp || enemy->y != m->y) continue;
        uint8_t gap = enemy->x > m->x ? enemy->x - m->x : m->x - enemy->x;
        if (gap >= nearest) continue;
        nearest = gap;
        selected = i;
    }
    return selected;
}

/* Per-station contact history stores slot + 1, species, then duration. */
static uint8_t contact_key(uint8_t slot)
{
    return (mine_sim.enemies[slot].kind << 2) | (slot + 1u);
}

static uint8_t fallen(uint8_t history)
{
    if (!(history & 3u)) return 0u;
    uint8_t slot = (history & 3u) - 1u;
    const SimEnemy *enemy = &mine_sim.enemies[slot];
    return (history & 31u) == contact_key(slot) && enemy->phase == MINE_THREAT_DESTROYED;
}

static uint8_t threat_group(uint8_t kind)
{
    static const uint8_t groups[] = {
        VOICE_FUNGUS, VOICE_VINE, VOICE_OOZE, VOICE_BELL_MITE,
        VOICE_FLINTBACK, VOICE_GIANT_FUNGUS, VOICE_GIANT_OOZE
    };
    if (kind >= SIM_THREAT_FUNGUS && kind <= SIM_THREAT_GIANT_OOZE)
        return groups[kind - SIM_THREAT_FUNGUS];
    return VOICE_THREAT_NEAR;
}

static uint8_t station_line(uint8_t post, uint8_t pressure, uint8_t *group)
{
    const SimMachine *m = &mine_sim.machines[post];
    uint8_t drill = is_drill(m);
    uint8_t previous = V.contact[post];
    uint8_t slot = current_contact(m);
    uint8_t pose = drill && (slot != NO_VOICE || previous)
        ? hours_response_pose(post) & HOURS_RESPONSE_PHASE : 0u;
    uint8_t defence = !drill && m->hp ? m->phase : MINE_DEFENCE_DOWN;

    if (slot != NO_VOICE) {
        const SimEnemy *enemy = &mine_sim.enemies[slot];
        uint8_t key = contact_key(slot);
        uint8_t age = (previous & 31u) == key ? previous >> 5 : 0u;
        V.contact[post] = key | ((age < 7u ? age + 1u : age) << 5);

        if (hours_beast_windup(enemy)) {
            *group = VOICE_GIANT_WINDUP;
            return VOICE_IMMINENT;
        }
        if (pose == HOURS_RESPONSE_FLASH) {
            *group = VOICE_STRIKE;
            return VOICE_ATTACK;
        }
        if (defence == MINE_DEFENCE_IMPACT) {
            *group = VOICE_FIRE;
            return VOICE_ATTACK;
        }
        if (!age) {
            *group = threat_group(enemy->kind);
            return VOICE_CONTACT;
        }
        if (age >= 6u && (pose == HOURS_RESPONSE_READY || defence != MINE_DEFENCE_DOWN ||
                          enemy->phase == MINE_THREAT_ATTACKING)) {
            *group = VOICE_PANIC;
            return VOICE_COMBAT;
        }
        if (pose == HOURS_RESPONSE_READY || defence != MINE_DEFENCE_DOWN)
            *group = VOICE_BRACE;
        else
            *group = age < 4u ? threat_group(enemy->kind) : VOICE_THREAT_NEAR;
        return VOICE_CONTACT;
    }

    uint8_t relief = 0u;
    if ((previous & 31u) == VOICE_AFTER_CONTACT) relief = previous >> 5;
    else if (fallen(previous)) relief = VOICE_TICKS + 1u;
    if (relief) {
        V.contact[post] = VOICE_AFTER_CONTACT | ((relief - 1u) << 5);
        *group = VOICE_AFTER_FIGHT;
        return VOICE_COMBAT;
    }
    V.contact[post] = 0u;
    if (pose == HOURS_RESPONSE_RETURN) {
        *group = VOICE_RETURNING;
        return VOICE_CONTACT;
    }
    if (pressure == VOICE_SALE) {
        *group = pressure;
        return VOICE_RECENT;
    }
    if (m->hp < m->max_hp) *group = VOICE_DAMAGE;
    else if (pressure != NO_VOICE) *group = pressure;
    else if (drill && m->ore >= SIM_DRILL_BUFFER) *group = VOICE_HAUL_STALLED;
    else if (drill && m->phase == MINE_DRILL_NO_POWER) *group = VOICE_STOPPED;
    else if (drill && m->phase == MINE_DRILL_IDLE &&
             !world_ore_remaining(m->x, m->y)) *group = VOICE_DRY;
    else if (drill && m->phase == MINE_DRILL_BLOCKED) *group = VOICE_STOPPED;
    else if (m->y > WORLD_SURFACE_Y && !world_is_lit(m->x, m->y)) *group = VOICE_LIGHT_LOW;
    else {
        *group = VOICE_IDLE;
        if (m->hp && mine_sim.labour_service) {
            if (drill && m->phase == MINE_DRILL_RUNNING) *group = VOICE_ROUTINE_CUT;
            if (!drill && mine_sim.steam_service) *group = VOICE_ROUTINE_WATCH;
        }
    }
    return VOICE_STEADY;
}

static uint8_t line_choice(uint8_t post, uint8_t group)
{
    uint8_t shift = (post & 3u) * 2u;
    uint8_t packed = V.turns[post >> 2];
    uint8_t previous = (packed >> shift) & 3u;
    uint8_t turn = (previous + 1u) & 3u;
    V.turns[post >> 2] = (packed & ~(3u << shift)) | (turn << shift);

    /* Station and work history affect phrasing without sampling mine RNG. */
    const SimMachine *m = &mine_sim.machines[post];
    const uint8_t *range = voice_lines[group];
    uint8_t variant = (uint8_t)(post * 3u + m->x + m->y + previous) % range[1];
    uint8_t id = range[0] + variant;
    if (id == V.last_line) {
        if (++variant == range[1]) variant = 0u;
        id = range[0] + variant;
    }
    return id;
}

static uint8_t pressure_group(void)
{
    if (V.sale) return VOICE_SALE;
    if (wages_owed || (!payroll_timer && mine_sim.cash < hours_field_pay))
        return VOICE_PAY_DUE;
    if (mine_sim.cash < pit_expense()) return VOICE_CASH_LOW;
    if ((mine_sim.power || mine_sim.demand) && hours_fuel_stock() <= HH_BID_TRIGGER)
        return VOICE_FUEL_LOW;
    return NO_VOICE;
}

uint8_t voices_tick(uint8_t active) MINE_BANKED
{
    if (!field_mapped()) return 0u;
    uint8_t old_line = VOICE.line;
    const uint8_t *posts = hours_field_posts;
    if (!(posts[0] | posts[1] | posts[2])) {
        if (old_line || (V.posts[0] | V.posts[1] | V.posts[2])) voices_clear();
        return old_line != 0u;
    }

    uint16_t elapsed = mine_sim.tick - V.tick;
    if (!active) {
        if (elapsed || V.session != ui.session || memcmp(V.posts, posts, sizeof V.posts))
            voices_clear();
        return old_line != VOICE.line;
    }
    if (V.session != ui.session || elapsed > 1u ||
        memcmp(V.posts, posts, sizeof V.posts)) {
        voices_clear();
        memcpy(V.posts, posts, sizeof V.posts);
        V.session = ui.session;
        V.tick = mine_sim.tick;
        V.sold = mine_sim.sold;
        V.cursor = hours_field_active() << VOICE_PIT_SHIFT;
        V.rest = VOICE_WELCOME;
        return old_line != 0u;
    }
    if (old_line && !intact_answer()) {
        VOICE.line = 0u;
        V.ttl = V.priority = 0u;
    }
    if (!elapsed) return old_line != VOICE.line;

    V.tick = mine_sim.tick;
    if (V.ttl && !--V.ttl) VOICE.line = 0u;
    if (V.rest) --V.rest;

    uint8_t best = 0u, candidate = NO_VOICE, group = NO_VOICE;
    if (mine_sim.sold != V.sold) V.sale = VOICE_TICKS + 1u;
    else if (V.sale) --V.sale;
    uint8_t pressure = pressure_group();
    V.sold = mine_sim.sold;
    uint8_t post = V.cursor & VOICE_CURSOR_MASK;
    uint8_t count = mine_sim.machine_count;
    for (uint8_t n = 0u; n < count; ++n) {
        if (post >= count) post = 0u;
        const SimMachine *m = &mine_sim.machines[post];
        if (is_posted(post) && in_view(m) &&
            (is_drill(m) || m->kind == B_TURRET || m->kind == B_ARC)) {
            uint8_t line_group;
            uint8_t rank = station_line(post, pressure, &line_group);
            if (rank > best) {
                best = rank;
                candidate = post;
                group = line_group;
            }
        } else {
            V.contact[post] = 0u;
        }
        ++post;
    }

    if (candidate == NO_VOICE) return old_line != VOICE.line;
    if (VOICE.line) {
        /* Readable hold time. A fresh combat event can cut into work talk. */
        if (V.ttl > 3u || best < VOICE_CONTACT || best <= V.priority)
            return old_line != VOICE.line;
    } else if (V.rest && best < VOICE_RECENT) {
        return old_line != 0u;
    }

    const SimMachine *m = &mine_sim.machines[candidate];
    if (group == VOICE_AFTER_FIGHT) V.contact[candidate] = 0u;
    if (group == VOICE_SALE) V.sale = 0u;
    VOICE.line = line_choice(candidate, group);
    VOICE.x = m->x;
    VOICE.y = m->y;
    VOICE.station = candidate;
    V.last_line = VOICE.line;
    V.cursor = (V.cursor & ~VOICE_CURSOR_MASK) | (candidate + 1u);
    V.priority = best;
    V.ttl = VOICE_TICKS;
    V.rest = VOICE_TICKS + VOICE_BREATH;
    return 1u;
}
