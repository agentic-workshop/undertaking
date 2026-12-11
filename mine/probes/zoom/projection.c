#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>
#include "probe.h"
#include "art_assets.h"
#include "game.h"
#include "sim_internal.h"
#include "world_internal.h"
#include "patterns.inc"

enum {
    FIELD_W = 20, FIELD_H = 16, FIELD_PX_H = 128,
    METATILE = 3, PAN_STEP = 3, PAIR_BUDGET = 96, SPAN_BUDGET = 24,
    PACKET_CAPACITY = PAIR_BUDGET + SPAN_BUDGET * 3 + 1,
    PANEL_X = 4, PANEL_Y = 5, PANEL_W = 12, PANEL_H = 6,
    CELL_ART_COUNT = 24, FIRST_BG0 = 103, FIRST_BG1 = 160, BG0_COUNT = 144,
    PHASE_UPLOAD = 72, PATTERN_BUDGET = 30, FIRST_OBJ = 64, OBJ_LIMIT = 40,
    OBJ_ROW_LIMIT = 10,
    STABLE = 0, STREAM = 1, TRANSITION = 2,
    DRAW = 0, PAN = 1, SWITCH = 2, JUMP = 3, PATCH = 4, FALLBACK = 5, SEED = 6
};

#define BG_MAP 0x9800u

typedef struct { uint8_t scale, x, y, site_x, site_y, panel; } View;
typedef struct { uint16_t offset; uint8_t start, length; } Span;
typedef struct {
    uint8_t roles[WORLD_H][WORLD_W];
    Span spans[SPAN_BUDGET];
    uint8_t ids[PAIR_BUDGET], attrs[PAIR_BUDGET];
    uint8_t packet[2u][PACKET_CAPACITY];
    uint8_t oam_rows[FIELD_PX_H];
} Workspace;

/* This scratch measures D-bank-1 placement alongside the original stack.
 * No SVBK operation is required. The stack remains in the same WRAM bank. */
__at (0xd000) Workspace probe_workspace;
typedef char ProbeWorkspaceFits[(sizeof(Workspace) <= 0x0800u) ? 1 : -1];

volatile uint8_t probe_scale, probe_x, probe_y, probe_cursor_x, probe_cursor_y;
volatile uint8_t probe_panel, probe_state, probe_generation, probe_requested_generation;
volatile uint8_t probe_reason, probe_shed, probe_pairs, probe_spans, probe_patterns;
volatile uint8_t probe_shadow_end, probe_sampled_pad, probe_step, probe_overrun;
volatile uint8_t probe_display_cursor_x, probe_display_cursor_y, probe_cart_x;
volatile uint8_t probe_hot_threats, probe_load, probe_defence, probe_mutation;
volatile uint16_t probe_pending, probe_tick, probe_seed, probe_frame;

static View visible, target;
static uint8_t plan_x, plan_y, pairs, spans, upload, plan_full, plan_dirty, plan_panel;
static uint8_t pending_transition, overview_y, previous_pad, repeat, timer, objects;
static uint8_t shown_light = 0xffu;
static uint8_t seed_pending;

static const uint8_t role_palette[CELL_ART_COUNT] = {
    2, 6, 1, 2, 3, 4, 6, 4, 5, 3, 3, 7, 4, 3, 5, 3, 4, 1, 6, 6, 3, 4, 6, 2
};
static const uint8_t overview_tile[CELL_ART_COUNT] = {
    ART_AIR, ART_SURFACE_SKY, ART_ROCK_A, ART_SLATE_FACE_A, ART_ORE_LOW_A,
    ART_ORE_HIGH_A, ART_ORE_FOXFIRE, ART_RAIL_A, ART_TRACK_DRILL,
    ART_TRACK_TURRET, ART_TRACK_BOILER, ART_GALLERY_LAMP, ART_SHAFT_A,
    ART_SHAFT_HEAD, ART_CABIN_ROOF, ART_CHIMNEY, ART_HEADFRAME_L, ART_AIR_DUST,
    ART_SURFACE_STAR, ART_SURFACE_SKY, ART_GALLERY_LIT, ART_ORE_CLEAVABLE,
    ART_ORE_FOXFIRE_GLINT, ART_ROCK_BEDROCK
};

/* SDCC SM83 calling convention: count in A, destination in DE, source on
 * stack. Every active-mode map or pattern store uses this instruction. The
 * caller admits a bounded packet at VBlank and checks the final scanline. */
void probe_copy(uint8_t count, uint8_t *destination, const uint8_t *source) __naked
{
    count; destination; source;
    __asm
        .globl _probe_store
        ld c, a
        ldhl sp, #2
        ld a, (hl+)
        ld h, (hl)
        ld l, a
    probe_copy_next:
        ldh a, (_STAT_REG)
        bit 1, a
        jr nz, probe_copy_next
        ld a, (hl+)
    _probe_store::
        ld (de), a
        inc de
        dec c
        jr nz, probe_copy_next
        pop hl
        inc sp
        inc sp
        jp (hl)
    __endasm;
}

/* Small overlapping patches use a single VBlank packet per plane. The
 * packet reader avoids a C call chain per row while the LCD is in VBlank. */
void probe_atomic(uint8_t bank, const uint8_t *packet) __naked
{
    bank; packet;
    __asm
        .globl _probe_atomic_store, _probe_atomic_store2
        .globl _probe_atomic_store3, _probe_atomic_store4
        ldh (_VBK_REG), a
        ld h, d
        ld l, e
    probe_atomic_span:
        ld a, (hl+)
        or a
        ret z
        ld c, a
        add a, #3
        srl a
        srl a
        ld b, a
        ld a, (hl+)
        ld e, a
        ld a, (hl+)
        ld d, a
        ld a, c
        and a, #3
        jr z, probe_atomic_put4
        dec a
        jr z, probe_atomic_put1
        dec a
        jr z, probe_atomic_put2
        jr probe_atomic_put3
    probe_atomic_put4:
        ld a, (hl+)
    _probe_atomic_store4::
        ld (de), a
        inc e
    probe_atomic_put3:
        ld a, (hl+)
    _probe_atomic_store3::
        ld (de), a
        inc e
    probe_atomic_put2:
        ld a, (hl+)
    _probe_atomic_store2::
        ld (de), a
        inc e
    probe_atomic_put1:
        ld a, (hl+)
    _probe_atomic_store::
        ld (de), a
        inc e
        dec b
        jr nz, probe_atomic_put4
        jr probe_atomic_span
    __endasm;
}

static uint8_t centred(uint8_t site, uint8_t middle, uint8_t limit)
{
    uint8_t pos = site * METATILE;
    if (pos <= middle) return 0u;
    pos -= middle;
    return pos > limit ? limit : pos;
}

static uint8_t follow(uint8_t origin, uint8_t site, uint8_t size, uint8_t scale)
{
    uint8_t first = site * scale;
    if (first < origin) return first;
    if (first + scale > origin + size) return first + scale - size;
    return origin;
}

static uint8_t difference(uint8_t a, uint8_t b)
{
    return a > b ? a - b : b - a;
}

static void populate_fixture(uint16_t seed)
{
    uint8_t x, y, i;
    sim_init(seed);
    mine_sim.cash = 5000u;
    for (y = 8u; y < 60u; y += 4u) world_place(SHAFT_X, y, B_SINK, 0u);
    for (x = 2u; x != 19u; ++x) {
        if (x == SHAFT_X) continue;
        world_terrain_cells[7u][x] = WORLD_CELL_HEADROOM;
        world_set_pad_flags(x, 8u, world_pad_flags(x, 8u) | WORLD_PAD_RAIL | WORLD_PAD_LAMP);
    }
    sim_build(13u, 8u, B_TURRET);
    if (!sim_machine_at(13u, 8u)) {
        SimMachine *turret = &mine_sim.machines[mine_sim.machine_count++];
        turret->x = 13u;
        turret->y = 8u;
        turret->kind = B_TURRET;
        turret->hp = turret->max_hp = 14u;
        turret->powered = 1u;
        world_install_equipment(13u, 8u, B_TURRET);
    }
    for (x = 0u; x != WORLD_W && mine_sim.machine_count < SIM_MACHINE_CAPACITY; ++x) {
        if (x == SHAFT_X || x == WORLD_TRUCK_X) continue;
        sim_build(x, WORLD_SURFACE_Y, x < 4u ? B_BOILER : B_TURRET);
    }
    mine_sim.carts[0].x = 12u;
    mine_sim.carts[0].y = 8u;
    mine_sim.carts[0].load = 6u;
    mine_sim.carts[0].tier = 2u;
    mine_sim.carts[0].phase = SIM_RETURNING;
    mine_sim.carts[0].timer = 1u;
    mine_sim.lift.y = 8u;
    mine_sim.lift.target = WORLD_SURFACE_Y;
    mine_sim.lift.load = 5u;
    mine_sim.lift.phase = SIM_RETURNING;
    mine_sim.truck_load = 4u;
    mine_sim.crane_load = 3u;
    mine_sim.extracted = 18u;
    for (i = 0u; i != SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];
        enemy->kind = SIM_THREAT_FUNGUS + i;
        enemy->x = 11u + i;
        enemy->y = 7u;
        enemy->hp = 40u;
        enemy->timer = 80u;
        enemy->target = 13u;
    }
    for (i = 0u; i != mine_sim.machine_count; ++i) {
        SimMachine *machine = &mine_sim.machines[i];
        if (machine->kind == B_TURRET && machine->y == 8u) {
            machine->powered = 1u;
            machine->connected = 1u;
        }
    }
    probe_seed = seed;
    probe_tick = mine_sim.tick;
}

static void hold_load(void)
{
    uint8_t i;
    SimCart *cart = &mine_sim.carts[0];
    /* Repeat a loaded return under the unchanged engine scheduler, keeping
     * pressure present for the full replay rather than only its first ticks. */
    if (cart->x <= SHAFT_X || !cart->load) {
        cart->x = 12u;
        cart->y = 8u;
        cart->load = 6u;
        cart->tier = 2u;
        cart->phase = SIM_RETURNING;
        cart->timer = 2u;
    }
    for (i = 0u; i != SIM_ENEMY_CAPACITY; ++i) {
        SimEnemy *enemy = &mine_sim.enemies[i];
        if (!enemy->hp || enemy->y != 7u || enemy->x < 10u || enemy->x > 13u) {
            enemy->x = 11u + i;
            enemy->y = 7u;
            enemy->kind = SIM_THREAT_FUNGUS + i;
            enemy->hp = enemy->timer = 40u;
            enemy->target = 13u;
        }
    }
}

static uint8_t cell_role(uint8_t x, uint8_t y)
{
    uint8_t building, terrain, role;
    if (y == 63u && x != SHAFT_X) return 23u;
    if (y <= WORLD_SURFACE_Y) {
        if (x == SHAFT_X) return y ? 12u : 16u;
        if (y == WORLD_SURFACE_Y && x >= 7u && x <= 9u) return 14u;
        if (y >= 3u && x > 13u) return 15u;
        return y < 2u ? 18u : 1u;
    }
    building = world_building(x, y);
    if (building == B_DRILL || building == B_HEAVY_DRILL) return 8u;
    if (building == B_TURRET || building == B_ARC) return 9u;
    if (building == B_BOILER) return 10u;
    if (world_rail_kind(x, y)) return 7u;
    if (world_has_lamp(x, y)) return 11u;
    terrain = world_terrain(x, y);
    switch (terrain) {
    case TERRAIN_AIR: return 0u;
    case TERRAIN_SHAFT: return 12u;
    case TERRAIN_ORE1: return 4u;
    case TERRAIN_ORE2: return 5u;
    case TERRAIN_ORE_CLEAVABLE: return 21u;
    case TERRAIN_ORE3:
    case TERRAIN_ORE_FOXFIRE: return 22u;
    default:
        role = (uint8_t)(2u + ((x ^ y ^ probe_seed) & 1u));
        return role;
    }
}

static void cache_world(void)
{
    uint8_t x, y;
    uint8_t *role = &probe_workspace.roles[0][0];
    const uint8_t *terrain = &world_terrain_cells[0][0];
    for (y = 0u; y != WORLD_H; ++y) {
        for (x = 0u; x != WORLD_W; ++x, ++terrain) {
            *role++ = y > 5u && y < 63u && !*terrain ?
                2u + ((x ^ y ^ probe_seed) & 1u) : cell_role(x, y);
        }
    }
}

static uint8_t on_panel(uint8_t x, uint8_t y)
{
    return x >= PANEL_X && x < PANEL_X + PANEL_W && y >= PANEL_Y && y < PANEL_Y + PANEL_H;
}

static uint8_t ordinary_tile(uint8_t role, uint8_t px, uint8_t py)
{
    return target.scale == 1u ? overview_tile[role] : (role < 16u ?
        FIRST_BG0 + role * 9u + py * METATILE + px :
        FIRST_BG1 + (role - 16u) * 9u + py * METATILE + px);
}

static void prepare_pair(uint8_t role, uint8_t px, uint8_t py, uint8_t screen_x)
{
    uint8_t tile, attr;
    if (target.panel && on_panel(screen_x, plan_y)) {
        attr = 0x88u;
        if (plan_y == PANEL_Y || plan_y == PANEL_Y + PANEL_H - 1u) {
            tile = screen_x == PANEL_X || screen_x == PANEL_X + PANEL_W - 1u ? 0u : 1u;
        } else if (screen_x == PANEL_X || screen_x == PANEL_X + PANEL_W - 1u) {
            tile = 2u;
        } else if (plan_y == PANEL_Y + 3u) {
            tile = 3u;
        } else {
            uint8_t line = plan_y - PANEL_Y - 1u;
            if (line > 1u) --line;
            tile = 16u + line * 10u + screen_x - PANEL_X - 1u;
        }
    } else {
        attr = role_palette[role];
        if (target.scale == 3u && role >= 16u) attr |= 8u;
        tile = ordinary_tile(role, px, py);
    }
    probe_workspace.ids[pairs] = tile;
    probe_workspace.attrs[pairs] = attr;
}

static void prepare(void)
{
    pairs = spans = 0u;
    while (plan_y < FIELD_H && pairs < PAIR_BUDGET && spans < SPAN_BUDGET) {
        uint8_t wy = target.y + plan_y, end = FIELD_W;
        uint8_t wx, cy, py, column, count, i;
        const uint8_t *roles;
        Span *span;
        if (!plan_full) {
            if (plan_panel) {
                if (plan_y < PANEL_Y || plan_y >= PANEL_Y + PANEL_H) {
                    ++plan_y;
                    continue;
                }
                if (plan_x < PANEL_X) plan_x = PANEL_X;
                end = PANEL_X + PANEL_W;
            } else if (plan_dirty) {
                uint8_t dirty_y = target.site_y * target.scale;
                uint8_t dirty_x = target.site_x * target.scale - target.x;
                if (wy < dirty_y || wy >= dirty_y + target.scale) {
                    ++plan_y;
                    continue;
                }
                if (plan_x < dirty_x) plan_x = dirty_x;
                end = dirty_x + target.scale;
            } else if (wy >= visible.y && wy < visible.y + FIELD_H) {
                if (target.x < visible.x) end = visible.x - target.x;
                else if (plan_x < visible.x + FIELD_W - target.x) plan_x = visible.x + FIELD_W - target.x;
            }
        }
        if (plan_x >= end) {
            plan_x = 0u;
            ++plan_y;
            continue;
        }
        wx = target.x + plan_x;
        column = wx & 31u;
        count = end - plan_x;
        if (count > 32u - column) count = 32u - column;
        if (count > PAIR_BUDGET - pairs) count = PAIR_BUDGET - pairs;
        cy = target.scale == 3u ? tile_cell[wy] : wy;
        py = target.scale == 3u ? tile_phase[wy] : 0u;
        roles = probe_workspace.roles[cy];
        span = &probe_workspace.spans[spans++];
        span->offset = (uint16_t)(wy & 31u) * 32u + column;
        span->start = pairs;
        span->length = count;
        for (i = 0u; i != count; ++i, ++wx) {
            if (target.scale == 3u) prepare_pair(roles[tile_cell[wx]], tile_phase[wx], py, plan_x + i);
            else prepare_pair(roles[wx], 0u, 0u, plan_x + i);
            ++pairs;
        }
        plan_x += count;
        if (plan_x == end) {
            plan_x = 0u;
            ++plan_y;
        }
    }
    probe_pending -= pairs;
}

static void flush(void)
{
    uint8_t i;
    VBK_REG = 1u;
    for (i = 0u; i != spans; ++i) {
        const Span *span = &probe_workspace.spans[i];
        probe_copy(span->length, (uint8_t *)(BG_MAP + span->offset), probe_workspace.attrs + span->start);
    }
    VBK_REG = 0u;
    for (i = 0u; i != spans; ++i) {
        const Span *span = &probe_workspace.spans[i];
        probe_copy(span->length, (uint8_t *)(BG_MAP + span->offset), probe_workspace.ids + span->start);
    }
    probe_pairs = pairs;
    probe_spans = spans;
}

static void stage_atomic(void)
{
    uint8_t plane, i;
    for (plane = 0u; plane != 2u; ++plane) {
        uint8_t *packet = probe_workspace.packet[plane];
        const uint8_t *values = plane ? probe_workspace.attrs : probe_workspace.ids;
        for (i = 0u; i != spans; ++i) {
            const Span *span = &probe_workspace.spans[i];
            uint16_t address = BG_MAP + span->offset;
            *packet++ = span->length;
            *packet++ = (uint8_t)address;
            *packet++ = (uint8_t)(address >> 8u);
            memcpy(packet, values + span->start, span->length);
            packet += span->length;
        }
        *packet = 0u;
    }
}

static uint8_t submit(int16_t x, int16_t y, uint8_t tile, uint8_t props)
{
    uint8_t first, last, line;
    if (x <= -8 || y <= -8 || x >= 160 || y >= FIELD_PX_H) return 0u;
    /* No object pixel enters the fixed HUD. Top-clipped objects are legal. */
    if (y > FIELD_PX_H - 8 || objects == OBJ_LIMIT) return 0u;
    if (target.panel && x + 8 > PANEL_X * 8 && x < (PANEL_X + PANEL_W) * 8 &&
        y + 8 > PANEL_Y * 8 && y < (PANEL_Y + PANEL_H) * 8) return 0u;
    first = y < 0 ? 0u : (uint8_t)y;
    last = y + 8;
    for (line = first; line != last; ++line) {
        if (probe_workspace.oam_rows[line] == OBJ_ROW_LIMIT) return 0u;
    }
    for (line = first; line != last; ++line) ++probe_workspace.oam_rows[line];
    shadow_OAM[objects].x = (uint8_t)(x + 8);
    shadow_OAM[objects].y = (uint8_t)(y + 16);
    shadow_OAM[objects].tile = tile;
    shadow_OAM[objects].prop = props;
    ++objects;
    return 1u;
}

static int16_t screen_at(uint8_t site, uint8_t origin)
{
    return ((int16_t)site * target.scale - origin) * 8;
}

static void draw_objects(void)
{
    uint8_t i, old_count = probe_shadow_end;
    const SimCart *cart = &mine_sim.carts[0];
    int16_t x = screen_at(target.site_x, target.x);
    int16_t y = screen_at(target.site_y, target.y);
    memset(probe_workspace.oam_rows, 0, sizeof probe_workspace.oam_rows);
    objects = probe_hot_threats = probe_shed = 0u;
    probe_cart_x = cart->x;
    probe_load = cart->load;
    probe_defence = 0u;
    submit(x, y, FIRST_OBJ, 4u);
    if (target.scale == 3u) {
        submit(x + 16, y, FIRST_OBJ, 4u | 0x20u);
        submit(x, y + 16, FIRST_OBJ, 4u | 0x40u);
        submit(x + 16, y + 16, FIRST_OBJ, 4u | 0x60u);
    }
    x = screen_at(cart->x, target.x);
    y = screen_at(cart->y, target.y);
    if (target.scale == 3u) {
        x += 8 + (timer & 3u);
        y += 8;
    }
    if (cart->load) submit(x, y - 4, FIRST_OBJ + 7u, 0u);
    for (i = 0u; i != SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *enemy = &mine_sim.enemies[i];
        if (enemy->hp) {
            /* A compact threat uses one cell instead of a full 3x3 object. */
            ++probe_hot_threats;
            submit(screen_at(enemy->x, target.x) + (target.scale == 3u ? 7u : 0u),
                   screen_at(enemy->y, target.y) + (target.scale == 3u ? 15u : 0u),
                   FIRST_OBJ + 2u + i, 1u + i * 2u);
        }
    }
    for (i = 0u; i != mine_sim.machine_count; ++i) {
        const SimMachine *machine = &mine_sim.machines[i];
        if (machine->kind == B_TURRET && machine->y == 8u && machine->powered) {
            probe_defence = 1u;
            submit(screen_at(machine->x, target.x) + (target.scale == 3u ? 8u : 0u),
                   screen_at(machine->y, target.y) + (target.scale == 3u ? 1u : 0u),
                   FIRST_OBJ + 5u, 2u);
        }
    }
    if (cart->load) submit(x, y + 4, FIRST_OBJ + 1u, 0u);
    if (target.scale == 3u && target.y >= 10u && target.y <= 24u) {
        /* A dense particle band proves deterministic shedding after gameplay. */
        for (i = 0u; i != 19u; ++i) {
            if (!submit(i * 8, y, FIRST_OBJ + 6u, 6u)) ++probe_shed;
        }
    }
    if (target.y < 12u) {
        submit((int16_t)((probe_tick + timer) & 15u) * 8 - (int16_t)target.x * 8,
               -4 - (int16_t)target.y * 8, FIRST_OBJ + 7u, 2u);
    }
    probe_shadow_end = objects;
    for (i = objects; i < old_count; ++i) shadow_OAM[i].y = 0u;
}

static void request(uint8_t reason)
{
    uint8_t dx = difference(target.x, visible.x), dy = difference(target.y, visible.y);
    ++probe_requested_generation;
    probe_reason = reason;
    plan_x = plan_y = 0u;
    plan_panel = target.panel != visible.panel;
    plan_dirty = reason == PATCH && !plan_panel;
    plan_full = reason == SEED || target.scale != visible.scale || dx > PAN_STEP || dy > PAN_STEP ||
        ((visible.panel || target.panel) && (dx || dy)) || probe_state == TRANSITION;
    if (plan_full) plan_panel = plan_dirty = 0u;
    pending_transition = plan_full && probe_state != TRANSITION;
    if (target.scale != visible.scale && target.scale == 3u) upload = PHASE_UPLOAD;
    else upload = 0u;
    if (pending_transition) probe_state = STREAM;
    else if (probe_state == STABLE) probe_state = STREAM;
    if (plan_full) probe_pending = FIELD_W * FIELD_H;
    else if (plan_panel) probe_pending = PANEL_W * PANEL_H;
    else if (plan_dirty) probe_pending = target.scale * target.scale;
    else probe_pending = (uint16_t)dx * FIELD_H + (uint16_t)dy * (FIELD_W - dx);
    if (!probe_pending) plan_y = FIELD_H;
}

static void focus(uint8_t scale)
{
    if (visible.scale == 1u) overview_y = visible.y;
    target.scale = scale;
    if (scale == 3u) {
        target.x = centred(target.site_x, 9u, 40u);
        target.y = centred(target.site_y, 7u, 176u);
    } else {
        target.x = 0u;
        target.y = follow(overview_y, target.site_y, FIELD_H, 1u);
    }
}

static uint8_t clamp_step(uint8_t value, uint8_t maximum, uint8_t plus, uint8_t minus)
{
    if (plus && !minus && value < maximum) return value + 1u;
    if (minus && !plus && value) return value - 1u;
    return value;
}

static void input(void)
{
    uint8_t pad = joypad(), pressed = pad & (uint8_t)~previous_pad;
    uint8_t directions = pad & 15u;
    probe_sampled_pad = pad;
    if (directions != (previous_pad & 15u)) repeat = 5u;
    else if (directions && --repeat == 0u) {
        pressed |= directions;
        repeat = 5u;
    }
    previous_pad = pad;
    if (!pressed) return;
    ++probe_step;
    if ((pad & (J_SELECT | J_B)) == (J_SELECT | J_B)) {
        target.panel = 0u;
        focus(1u);
        request(FALLBACK);
    } else if ((pad & (J_START | J_B)) == (J_START | J_B)) {
        seed_pending = 1u;
        request(SEED);
    } else if (pressed & J_SELECT) {
        target.panel = 0u;
        focus(target.scale == 1u ? 3u : 1u);
        request(SWITCH);
    } else if (pressed & J_START) {
        target.site_x = target.site_y < 32u ? 19u : 0u;
        target.site_y = target.site_y < 32u ? 63u : 0u;
        focus(target.scale);
        request(JUMP);
    } else if (pressed & J_A) {
        target.panel = !target.panel;
        request(PATCH);
    } else if (pressed & J_B) {
        /* The fixture records a real ore mutation where the selected site has
         * a deposit. Otherwise displace the fixture lamp/roadbed treatment. */
        world_ore_take(target.site_x, target.site_y, 1u);
        probe_workspace.roles[target.site_y][target.site_x] = (probe_mutation++ & 1u) ? 20u : 17u;
        request(PATCH);
    } else {
        uint8_t x = clamp_step(target.site_x, WORLD_W - 1u, pressed & J_RIGHT, pressed & J_LEFT);
        uint8_t y = clamp_step(target.site_y, WORLD_H - 1u, pressed & J_DOWN, pressed & J_UP);
        if (x != target.site_x || y != target.site_y) {
            target.site_x = x;
            target.site_y = y;
            target.x = follow(target.x, x, FIELD_W, target.scale);
            target.y = follow(target.y, y, FIELD_H, target.scale);
            request(PAN);
        }
    }
    probe_cursor_x = target.site_x;
    probe_cursor_y = target.site_y;
}

static void light_surface(void)
{
    static const uint16_t sky[4u][4u] = {
        {RGB(14, 23, 29), RGB(10, 19, 27), RGB(23, 28, 29), RGB(31, 27, 18)},
        {RGB(15, 11, 21), RGB(6, 8, 17), RGB(30, 17, 12), RGB(31, 24, 15)},
        {RGB(3, 5, 12), RGB(2, 3, 8), RGB(9, 12, 19), RGB(28, 23, 14)},
        {RGB(17, 16, 25), RGB(8, 13, 24), RGB(31, 23, 16), RGB(31, 25, 18)},
    };
    static const uint16_t stone[4u] = {RGB(2, 1, 4), RGB(9, 5, 14), RGB(18, 9, 25), RGB(30, 20, 31)};
    uint8_t phase = target.y < 6u && target.scale == 3u ? (probe_tick >> 2u) & 3u : 4u;
    if (phase == shown_light) return;
    shown_light = phase;
    set_bkg_palette(6u, 1u, phase < 4u ? sky[phase] : stone);
}

void probe_latch(void)
{
    light_surface();
    LCDC_REG &= (uint8_t)~0x08u;
    SCX_REG = target.x * 8u;
    SCY_REG = target.y * 8u;
    LCDC_REG |= 0x02u;
    refresh_OAM();
    /* The hardware boundary ends after the synchronous OAM DMA. RAM-only
     * publication bookkeeping can cross the frame edge safely. */
    if ((LCDC_REG & 0x80u) && (STAT_REG & 3u) != 1u) ++probe_overrun;
    visible = target;
    probe_scale = visible.scale;
    probe_x = visible.x;
    probe_y = visible.y;
    probe_panel = visible.panel;
    probe_generation = probe_requested_generation;
    probe_display_cursor_x = visible.site_x;
    probe_display_cursor_y = visible.site_y;
    probe_state = STABLE;
}

void probe_mask(void)
{
    static const uint8_t loading[12] = {46u, 47u, 48u, 49u, 50u, 51u, 52u, 53u, 54u, 55u, 56u, 57u};
    static const uint8_t restored[12] = {58u, 59u, 60u, 61u, 62u, 63u, 64u, 65u, 66u, 67u, 68u, 69u};
    VBK_REG = 0u;
    probe_copy(12u, (uint8_t *)(0x9c00u + 10u * 32u + 4u), probe_reason == FALLBACK ? restored : loading);
    SCX_REG = 0u;
    SCY_REG = 16u;
    LCDC_REG = (LCDC_REG | 0x08u) & (uint8_t)~0x02u;
    probe_state = TRANSITION;
    pending_transition = 0u;
}

void probe_boot(void) MINE_BANKED
{
    uint8_t y, i;
    uint8_t blank[FIELD_W];
    populate_fixture(MINE_DEFAULT_SEED);
    cache_world();
    probe_boot_ui();
    for (y = 2u; y != 18u; ++y) {
        memset(blank, (y == 9u || y == 10u) ? 1u : 3u, FIELD_W);
        set_win_tiles(0u, y, FIELD_W, 1u, blank);
        VBK_REG = 1u;
        memset(blank, 8u, FIELD_W);
        set_win_tiles(0u, y, FIELD_W, 1u, blank);
        VBK_REG = 0u;
    }
    set_bkg_data(FIRST_BG0, BG0_COUNT, detail_patterns);
    set_sprite_data(FIRST_OBJ, 8u, object_patterns);
    for (i = 0u; i != OBJ_LIMIT; ++i) shadow_OAM[i].y = 0u;
    DISABLE_OAM_DMA;
    target.scale = 1u;
    target.site_x = probe_cursor_x = 10u;
    target.site_y = probe_cursor_y = 8u;
    plan_full = 1u;
    probe_pending = FIELD_W * FIELD_H;
    do {
        prepare();
        flush();
    } while (plan_y != FIELD_H);
    draw_objects();
    probe_latch();
}

void probe_run(void) MINE_BANKED
{
    for (;;) {
        uint8_t final = 0u, upload_count = 0u;
        probe_pairs = probe_spans = probe_patterns = 0u;
        input();
        if (!target.panel && !seed_pending && ++timer == MINE_FRAMES_PER_TICK) {
            timer = 0u;
            hold_load();
            sim_tick();
            probe_tick = mine_sim.tick;
        }
        if (pending_transition) {
            vsync();
            ++probe_frame;
            probe_mask();
            continue;
        }
        if (seed_pending) {
            populate_fixture(probe_seed + 1u);
            cache_world();
            seed_pending = 0u;
        }
        if (probe_state != STABLE) {
            if (upload) upload_count = upload > PATTERN_BUDGET ? PATTERN_BUDGET : upload;
            else prepare();
            final = !upload && plan_y == FIELD_H;
        } else {
            pairs = spans = 0u;
            final = 1u;
        }
        if (upload_count) {
            uint8_t at = PHASE_UPLOAD - upload, remaining = upload_count;
            VBK_REG = 1u;
            while (remaining) {
                uint8_t chunk = remaining > 12u ? 12u : remaining;
                probe_copy(chunk * 16u, (uint8_t *)(0x8800u + (FIRST_BG1 - 128u + at) * 16u),
                           detail_patterns + (uint16_t)(BG0_COUNT + at) * 16u);
                at += chunk;
                remaining -= chunk;
            }
            VBK_REG = 0u;
            upload -= upload_count;
            probe_patterns = upload_count;
        } else if (pairs) {
            if (plan_dirty || plan_panel) stage_atomic();
            else {
                /* Entering spans do not touch the current view. Full replacements
                 * are behind the alternate map until their publication. */
                flush();
            }
        }
        if (final) draw_objects();
        vsync();
        ++probe_frame;
        if (pairs && (plan_dirty || plan_panel)) {
            probe_atomic(1u, probe_workspace.packet[1]);
            probe_atomic(0u, probe_workspace.packet[0]);
            probe_pairs = pairs;
            probe_spans = spans;
        }
        if (final) probe_latch();
        pairs = spans = 0u;
    }
}
