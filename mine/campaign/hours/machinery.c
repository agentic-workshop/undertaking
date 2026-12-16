#include "machinery.h"

#include <actors.h>
#include "art_assets.h"
#include "beasts.h"
#include "fuel.h"
#include "hal.h"
#include "hours_machinery.h"
#include "response.h"
#include "sim_internal.h"
#include "workers.h"
#include "world_internal.h"

enum { MIRROR = 0x20u, BEHIND_BG = 0x80u, HOOK_X = 15u, POSES = 16u, COAL_INK = 4u };
enum {
    PLANT_HIT = 1u, PLANT_CHIPS, PLANT_BROKEN, PLANT_STOPPED,
    STRIKE_STEP = 32u, STRIKE_TICKS = 4u, STRIKE_TARGET_MASK = STRIKE_STEP - 1u,
    RESPONSE_CUTS = 6u, RESPONSE_CUT_MASK = 7u,
    /* A decorated hand with this flag and no load code shows pause bars. */
    RESPONSE_PAUSE = HOURS_SPECIAL_CARGO
};
typedef char MachineTrackGroups[
    BODY_PLANT_ARC_FIRE - BODY_PLANT_DRILL_OBJ + 1u == POSES &&
    BODY_PLANT_DRILL_OBJ_TRACK - BODY_PLANT_DRILL_OBJ == POSES &&
    BODY_PLANT_DRILL_OBJ_FAST - BODY_PLANT_DRILL_OBJ == 2u * POSES ? 1 : -1];
typedef char StrikeTargetFits[HOURS_PLANT_CART + SIM_CART_COUNT <= STRIKE_STEP ? 1 : -1];
typedef char FreshStrikeFits[STRIKE_STEP * STRIKE_TICKS == HOURS_PLANT_FRESH ? 1 : -1];

/* Five bits identify the target. Three hold the remaining pulse time. */
uint8_t hours_plant_strikes[SIM_ENEMY_CAPACITY];

void hours_plant_reset(void) MINE_BANKED
{
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) hours_plant_strikes[i] = 0u;
}

void hours_plant_age(void) MINE_BANKED
{
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i)
        if (hours_plant_strikes[i] >= STRIKE_STEP) hours_plant_strikes[i] -= STRIKE_STEP;
}

void hours_plant_remove(uint8_t slot) MINE_BANKED
{
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        uint8_t target = hours_plant_strikes[i] & STRIKE_TARGET_MASK;
        if (target == slot) hours_plant_strikes[i] = 0u;
        else if (target > slot && target < SIM_MACHINE_CAPACITY) --hours_plant_strikes[i];
    }
}

void hours_plant_repaired(uint8_t target) MINE_BANKED
{
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i)
        if ((hours_plant_strikes[i] & STRIKE_TARGET_MASK) == target) hours_plant_strikes[i] = 0u;

    /* Orders can land between simulation ticks while the zoom cache is live. */
    if (target == HOURS_PLANT_LIFT) {
        world_revise_rows(WORLD_SURFACE_Y, world_shaft_bottom());
    } else {
        uint8_t y = sim_state()->machines[target].y;
        world_revise_rows(y, y);
    }
    world_revise_render();
}

void hours_plant_strike(uint8_t attacker, uint8_t target) MINE_BANKED
{
    hours_plant_strikes[attacker] = HOURS_PLANT_FRESH | target;
}

uint8_t hours_plant_impact(uint8_t attacker) MINE_BANKED
{
    /* The resistance signal and the reaching body share the same contact. */
    uint8_t pulse = hours_plant_strikes[attacker];
    if (pulse < 3u * STRIKE_STEP) return 0u;
    const SimState *sim = sim_state();
    const SimEnemy *enemy = &sim->enemies[attacker];
    uint8_t target = pulse & STRIKE_TARGET_MASK;
    uint8_t x = SHAFT_X, y = WORLD_SURFACE_Y;
    if (target < sim->machine_count) {
        x = sim->machines[target].x;
        y = sim->machines[target].y;
    } else if (target >= HOURS_PLANT_CART) {
        const SimCart *cart = &sim->carts[target - HOURS_PLANT_CART];
        x = cart->x;
        y = cart->y;
    }
    if (x < enemy->x) return BEAST_LEFT;
    if (x > enemy->x) return BEAST_RIGHT;
    return y < enemy->y ? BEAST_UP : BEAST_DOWN;
}

static uint8_t strike(uint8_t target)
{
    uint8_t age = 0u;
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        uint8_t pulse = hours_plant_strikes[i];
        if ((pulse & STRIKE_TARGET_MASK) == target && pulse > age) age = pulse;
    }
    if (age >= 3u * STRIKE_STEP) return PLANT_HIT;
    return age >= STRIKE_STEP ? PLANT_CHIPS : 0u;
}

static uint8_t lift_signal(const SimState *sim)
{
    if (!sim->lift.hp) return PLANT_BROKEN;
    if (!sim->freight_service ||
        (sim->lift.phase == MINE_FREIGHT_LOADING && !sim->labour_service) ||
        (!(sim->powered & SIM_POWER_LIFT) && sim->demand > sim->power && sim_freight_wants_lift()))
        return PLANT_STOPPED;
    return 0u;
}

static uint8_t cart_signal(const SimState *sim, uint8_t i)
{
    uint8_t hit = strike(HOURS_PLANT_CART + i);
    if (hit) return hit;
    if (!sim->freight_service || !sim->labour_service || sim_freight_braked(&sim->carts[i]))
        return PLANT_STOPPED;
    return 0u;
}

static uint8_t station_signal(const SimState *sim, const SimMachine *m, uint8_t i, uint8_t crew)
{
    uint8_t hit = strike(i);
    if (hit) return hit;
    if (!m->hp) return PLANT_BROKEN;
    switch (m->kind) {
        case B_DRILL: case B_HEAVY_DRILL:
            if (!crew || !sim->labour_service || !sim->lift.hp ||
                m->phase == MINE_DRILL_NO_POWER || m->ore >= SIM_DRILL_BUFFER ||
                (m->phase == MINE_DRILL_IDLE && !world_ore_remaining(m->x, m->y)))
                return PLANT_STOPPED;
            break;
        case B_TURRET: case B_ARC:
            if (!crew || !sim->labour_service || !sim->steam_service ||
                (!m->powered && sim->demand > sim->power && sim_defence_wants_power(m)))
                return PLANT_STOPPED;
            break;
        case B_BOILER:
            if (!sim->steam_service || (!m->powered && sim->demand > sim->power))
                return PLANT_STOPPED;
            break;
        case B_CRANE:
            if (!sim->freight_service || !sim->labour_service ||
                (!m->powered && sim->demand > sim->power && sim_freight_wants_crane()))
                return PLANT_STOPPED;
            break;
    }
    return 0u;
}

static uint8_t signal_tile(uint8_t signal, uint8_t route)
{
    return HOURS_PLANT_OVERVIEW + (signal - 1u) * 3u + route;
}

uint16_t hours_freight_ink(uint8_t target) MINE_BANKED
{
    const SimState *sim = sim_state();
    uint8_t tile, palette, signal;
    if (target == HOURS_PLANT_LIFT) {
        signal = sim->lift.y == WORLD_SURFACE_Y ? strike(HOURS_PLANT_LIFT) : 0u;
        if (!signal) signal = lift_signal(sim);
        if (sim->lift.load) tile = ART_S_LIFT_CARGO;
        else if (world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT)
            tile = ART_S_LIFT_ARMOURED;
        else tile = ART_S_LIFT_L;
        palette = sim->lift.load && sim->lift.tier == HH_COAL_TIER ? ART_O_SOOT : ART_O_BRASS;
    } else {
        uint8_t i = target - HOURS_PLANT_CART;
        const SimCart *cart = &sim->carts[i];
        uint8_t building = world_building(cart->x, cart->y);
        signal = cart_signal(sim, i);
        tile = !cart->load ? ART_S_CART : cart->tier > 1u ? ART_S_CART_LOAD_HIGH : ART_S_CART_LOAD_LOW;
        palette = cart->tier > 1u ? ART_O_ICE : ART_O_BRASS;
        if (cart->load && cart->tier == HH_COAL_TIER) palette = ART_O_SOOT;
        if (building != B_NONE && building != B_RAIL && building != B_FAST_CART)
            palette |= BEHIND_BG;
    }
    if (signal) {
        tile = signal_tile(signal, 0u);
        palette = signal == PLANT_HIT ? ART_O_ICE : signal == PLANT_STOPPED ? ART_O_BRASS : ART_O_CORAL;
    }
    return ((uint16_t)palette << 8u) | tile;
}

void hours_machine_load(void) MINE_BANKED
{
    hal_extra_bg(HOURS_MACHINE_FIRST, sizeof hours_machine_ink / 16u, hours_machine_ink);
}

uint16_t hours_machine_rows(uint8_t scroll) MINE_BANKED
{
    const SimState *sim = sim_state();
    const SimMachine *machine = sim->machines;
    uint8_t surface = WORLD_SURFACE_Y - scroll;
    uint16_t rows = surface < 16u ? (uint16_t)1u << surface : 0u;
    for (uint8_t i = 0; i < sim->machine_count; ++i, ++machine) {
        uint8_t row = machine->y - scroll;
        if (row < 16u) rows |= (uint16_t)1u << row;
    }
    return rows;
}

static uint8_t detail_row_bit(uint8_t first_y, uint8_t y)
{
    uint8_t row = y - first_y;
    return row < ZOOM_MAP_ROLE_ROWS ? 1u << row : 0u;
}

uint8_t hours_machine_detail_rows(uint8_t first_y) MINE_BANKED
{
    const SimState *sim = sim_state();
    uint8_t rows = (uint8_t)hours_machine_rows(first_y);
    if (sim->crane_load || sim->truck_away == MINE_TRUCK_DOCKED)
        rows |= detail_row_bit(first_y, WORLD_SURFACE_Y);
    for (uint8_t i = 0u; i < SIM_CART_COUNT; ++i) {
        if (sim->carts[i].y >= WORLD_FIRST_LEVEL_Y)
            rows |= detail_row_bit(first_y, sim->carts[i].y);
    }
    if (sim->lift.y >= WORLD_SURFACE_Y) rows |= detail_row_bit(first_y, sim->lift.y);
    return rows;
}

static uint8_t mirror(const SimState *sim, const SimMachine *m, uint8_t defence)
{
    if (defence && m->connected && m->hp) {
        uint8_t x = m->phase == MINE_DEFENCE_IMPACT ?
            m->connected >> SIM_DEFENCE_CONTACT_SHIFT : sim->enemies[m->connected - 1u].x;
        if (x != m->x) return x < m->x ? MIRROR : 0u;
    }
    return m->x > SHAFT_X ? MIRROR : 0u;
}

static uint8_t track(const SimMachine *m)
{
    if (m->y == WORLD_SURFACE_Y) return 0u;
    return (world_terrain_cells[m->y][m->x] & WORLD_PAD_TRACK) >> 3u;
}

/* The background mirrors the whole station. Precompose the hand's aim
 * relative to that mirror so the equipment keeps its ordinary orientation. */
static uint8_t response_cut(uint8_t slot, uint8_t attr)
{
    uint8_t pose = hours_response_pose(slot);
    if (!pose) return 0u;
    uint8_t left = !!(pose & HOURS_RESPONSE_LEFT) ^ !!(attr & MIRROR);
    return (pose & HOURS_RESPONSE_PHASE) + (left ? 3u : 0u);
}

void hours_machine_overview(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    const SimState *sim = sim_state();
    const SimMachine *m = sim->machines;
    for (uint8_t i = 0; i < sim->machine_count; ++i, ++m) {
        uint8_t kind, palette;
        if (m->y != y) continue;
        uint8_t crew = !!hours_worker(i);
        uint8_t signal = station_signal(sim, m, i, crew);
        uint8_t drill = m->kind == B_DRILL || m->kind == B_HEAVY_DRILL;
        if (drill && crew && (!signal || signal == PLANT_STOPPED)) {
            uint8_t flip = mirror(sim, m, 0u);
            uint8_t cut = response_cut(i, flip);
            if (cut) {
                uint8_t heavy = m->kind == B_HEAVY_DRILL;
                tiles[m->x] = HOURS_RESPONSE_OVERVIEW + cut - 1u + RESPONSE_CUTS *
                               (heavy * 6u + track(m) * 2u + !!signal);
                palette = (cut == HOURS_RESPONSE_FLASH || cut == HOURS_RESPONSE_FLASH + 3u || signal) ?
                          ART_P_HUD : heavy ? ART_P_IRON : ART_P_BRASS;
                attrs[m->x] = palette | flip;
                continue;
            }
        }
        if (signal) {
            tiles[m->x] = signal_tile(signal, track(m));
            attrs[m->x] = (signal == PLANT_HIT || signal == PLANT_STOPPED) ? ART_P_HUD : ART_P_COPPER;
            continue;
        }
        switch (m->kind) {
            case B_DRILL: kind = 0u; palette = ART_P_BRASS; break;
            case B_HEAVY_DRILL: kind = 1u; palette = ART_P_IRON; break;
            case B_TURRET: kind = 2u; palette = ART_P_BRASS; break;
            case B_ARC: kind = 3u; palette = ART_P_IRON; break;
            case B_CRANE:
                tiles[m->x] = HOURS_CRANE_OVERVIEW;
                attrs[m->x] = ART_P_IRON | mirror(sim, m, 0u);
                continue;
            default: continue;
        }
        tiles[m->x] = HOURS_MACHINE_FIRST + kind * 6u + track(m) * 2u + crew;
        if ((kind < 2u && m->phase == MINE_DRILL_RUNNING && (sim->tick & 1u)) ||
                 (kind >= 2u && m->phase == MINE_DEFENCE_IMPACT)) palette = ART_P_PANEL;
        attrs[m->x] = palette | mirror(sim, m, kind >= 2u);
    }
    if (y == WORLD_SURFACE_Y) {
        uint8_t signal = strike(HOURS_PLANT_LIFT);
        if (!signal) signal = lift_signal(sim);
        if (signal) {
            tiles[SHAFT_X] = signal_tile(signal, 0u);
            attrs[SHAFT_X] = (signal == PLANT_HIT || signal == PLANT_STOPPED) ? ART_P_HUD : ART_P_COPPER;
        }
    }
}

static void sit(ZoomMapRoles *row, uint8_t x, uint8_t tile, uint8_t attr)
{
    row->tiles[x] = tile;
    row->attrs[x] = attr;
}

static void mark(ZoomMapRoles *row, uint8_t x, uint8_t signal)
{
    if (!signal) return;
    uint8_t attr = row->attrs[x];
    if (signal == PLANT_STOPPED && (attr & HOURS_CREW_INLAY) && (attr & RESPONSE_CUT_MASK) &&
        (attr & HOURS_PLANT_INLAY) != HOURS_PLANT_INLAY) {
        row->attrs[x] = (attr & ~HOURS_FREIGHT_INLAY) | RESPONSE_PAUSE;
        return;
    }
    row->attrs[x] = (attr & (MIRROR | HOURS_CREW_INLAY)) | HOURS_PLANT_INLAY | signal;
}

static void station(ZoomMapRoles *row, const SimState *sim, const SimMachine *m, uint8_t i)
{
    uint8_t tile, attr, crew = hours_worker(i);
    uint8_t signal = station_signal(sim, m, i, crew);
    switch (m->kind) {
        case B_DRILL:
        case B_HEAVY_DRILL: {
            tile = m->kind == B_DRILL ? BODY_PLANT_DRILL_OBJ : BODY_PLANT_HEAVY_DRILL_OBJ;
            attr = mirror(sim, m, 0u);
            uint8_t cut = crew && (!signal || signal == PLANT_STOPPED) ? response_cut(i, attr) : 0u;
            if (cut) attr |= cut;
            else if (m->phase == MINE_DRILL_RUNNING) tile += 1u + (sim->tick & 1u);
            else if (m->phase == MINE_DRILL_IDLE || m->phase == MINE_DRILL_DISABLED) tile += 3u;
            break;
        }
        case B_TURRET:
        case B_ARC:
            tile = m->kind == B_TURRET ? BODY_PLANT_TURRET : BODY_PLANT_ARC;
            if (m->connected && m->hp) {
                tile += m->phase == MINE_DEFENCE_RISING ? 1u :
                        m->phase == MINE_DEFENCE_IMPACT ? 3u : 2u;
            }
            attr = mirror(sim, m, 1u);
            break;
        case B_CRANE:
            sit(row, m->x, BODY_HOURS_CRANE, mirror(sim, m, 0u));
            /* The crane cut has no recess for a crew figure. */
            mark(row, m->x, signal);
            return;
        default:
            mark(row, m->x, signal);
            return;
    }
    if (crew) attr |= HOURS_CREW_INLAY;
    sit(row, m->x, tile + track(m) * POSES, attr);
    mark(row, m->x, signal);
}

static void freight(ZoomMapRoles *row, uint8_t x, uint8_t body, uint8_t grade)
{
    static const uint8_t freight_bits[] = {
        0x40u, 0x80u, 0xc0u, 0x40u | HOURS_SPECIAL_CARGO, 0x80u | HOURS_SPECIAL_CARGO
    };
    uint8_t building = world_building(x, row->world_y);
    if (building == B_NONE || building == B_RAIL || building == B_FAST_CART) {
        uint8_t coal = grade == COAL_INK;
        sit(row, x, body + (coal ? 1u : grade), coal ? ART_P_IRON : 0u);
    } else if ((row->attrs[x] & HOURS_PLANT_INLAY) != HOURS_PLANT_INLAY &&
               (row->attrs[x] & (RESPONSE_PAUSE | HOURS_FREIGHT_INLAY)) != RESPONSE_PAUSE) {
        row->attrs[x] = (row->attrs[x] & ~(HOURS_FREIGHT_INLAY | HOURS_SPECIAL_CARGO)) |
                        freight_bits[grade];
    }
}

void hours_machine_detail(ZoomMapRoles *row) MINE_BANKED
{
    const SimState *sim = sim_state();
    const SimMachine *m = sim->machines;
    uint8_t y = row->world_y;
    for (uint8_t i = 0; i < sim->machine_count; ++i, ++m)
        if (m->y == y) station(row, sim, m, i);

    if (y == WORLD_SURFACE_Y) {
        if (sim->crane_load) freight(row, HOOK_X, BODY_CRANE_EMPTY, sim->crane_tier);
        if (sim->truck_away == MINE_TRUCK_DOCKED)
            sit(row, WORLD_TRUCK_X, BODY_TRUCK_EMPTY + (sim->truck_load ? sim->truck_tier : 0u), 0u);
        if (sim->lift.y != y) {
            uint8_t signal = strike(HOURS_PLANT_LIFT);
            mark(row, SHAFT_X, signal ? signal : lift_signal(sim));
        }
    } else if (y >= WORLD_FIRST_LEVEL_Y) {
        for (uint8_t i = 0; i < SIM_CART_COUNT; ++i) {
            const SimCart *cart = sim->carts + i;
            if (cart->y != y) continue;
            uint8_t rail = world_terrain_cells[y][cart->x] & WORLD_PAD_TRACK;
            uint8_t body = rail == WORLD_PAD_FAST ? BODY_CART_FAST_EMPTY : BODY_CART_EMPTY;
            uint8_t grade = cart->load ? (cart->tier == HH_COAL_TIER ? COAL_INK : cart->tier) : 0u;
            freight(row, cart->x, body, grade);
            mark(row, cart->x, cart_signal(sim, i));
        }
    }
    if (y == sim->lift.y) {
        uint8_t body = sim->lift.hp ? BODY_CAGE_EMPTY : BODY_CAGE_DISABLED;
        uint8_t coal = sim->lift.load && sim->lift.tier == HH_COAL_TIER;
        if (sim->lift.max_hp > 20u) body += BODY_CAGE_ARMOURED_EMPTY - BODY_CAGE_EMPTY;
        sit(row, SHAFT_X, body + (sim->lift.load ? (coal ? 1u : sim->lift.tier) : 0u),
            coal ? ART_P_IRON : 0u);
        uint8_t signal = y == WORLD_SURFACE_Y ? strike(HOURS_PLANT_LIFT) : 0u;
        mark(row, SHAFT_X, signal ? signal : lift_signal(sim));
    }
}

void hours_machine_patterns(uint8_t tile, uint8_t *base_attr, uint8_t sub_y,
                            ZoomTile *patterns) MINE_BANKED
{
    uint8_t attr = *base_attr;
    uint8_t station_role = tile - BODY_PLANT_DRILL_OBJ;
    uint8_t pose = station_role & (POSES - 1u);
    uint8_t freight_code = attr & HOURS_FREIGHT_INLAY;
    uint8_t plant = (attr & HOURS_PLANT_INLAY) == HOURS_PLANT_INLAY;
    uint8_t cut = (attr & HOURS_CREW_INLAY) && !plant ? attr & RESPONSE_CUT_MASK : 0u;
    if (plant || cut) *base_attr &= MIRROR;
    if ((attr & HOURS_CREW_INLAY) && sub_y < 6u) {
        uint8_t column = pose < 8u ? 2u : 0u;
        patterns[column] = cut ? hours_response_patterns[pose >= 4u][cut - 1u][sub_y != 0u] :
                                 hours_crew_patterns[pose][sub_y != 0u];
    }
    if (plant || (cut && (attr & (RESPONSE_PAUSE | HOURS_FREIGHT_INLAY)) == RESPONSE_PAUSE)) {
        if (sub_y < 6u) {
            uint8_t mark = plant ? attr & HOURS_PLANT_SIGNAL_MASK : PLANT_STOPPED;
            const ZoomTile *signal = hours_plant_patterns[mark - 1u] + sub_y;
            for (uint8_t i = 0u; i < 3u; ++i) if (signal[i]) patterns[i] = signal[i];
        }
        return;
    }
    if (freight_code) {
        uint8_t grade = (freight_code >> 6u) - 1u;
        uint8_t coal = (attr & HOURS_SPECIAL_CARGO) && grade == 1u;
        if ((attr & HOURS_SPECIAL_CARGO) && !coal) grade = 3u;
        uint8_t route = station_role < POSES * 3u ? station_role / POSES : 0u;
        if (tile >= ART_TRACK_BOILER && tile <= ART_TRACK_ARC_CAP) route = 1u;
        if (tile >= ART_FAST_TRACK_BOILER && tile <= ART_FAST_TRACK_ARC_CAP) route = 2u;
        if (route && sub_y == 6u) {
            const ZoomTile *wagon = hours_wagon_patterns[route - 1u][grade];
            patterns[0] = wagon[0]; patterns[1] = wagon[1]; patterns[2] = wagon[2];
            if (coal) patterns[1] = (patterns[1] & ~0x3800u) | (ART_P_IRON << 11u);
        } else if (!route && !sub_y) {
            patterns[1] = hours_hook_patterns[grade];
        }
    }
}
