#include "machinery.h"

#include <actors.h>
#include "art_assets.h"
#include "fuel.h"
#include "hal.h"
#include "hours_machinery.h"
#include "workers.h"
#include "world_internal.h"

enum { MIRROR = 0x20u, HOOK_X = 15u, POSES = 16u, COAL_INK = 4u };
typedef char MachineTrackGroups[
    BODY_PLANT_ARC_FIRE - BODY_PLANT_DRILL_OBJ + 1u == POSES &&
    BODY_PLANT_DRILL_OBJ_TRACK - BODY_PLANT_DRILL_OBJ == POSES &&
    BODY_PLANT_DRILL_OBJ_FAST - BODY_PLANT_DRILL_OBJ == 2u * POSES ? 1 : -1];

void hours_machine_load(void) MINE_BANKED
{
    hal_extra_bg(HOURS_MACHINE_FIRST, sizeof hours_machine_ink / 16u, hours_machine_ink);
}

uint16_t hours_machine_rows(uint8_t scroll) MINE_BANKED
{
    const SimState *sim = sim_state();
    const SimMachine *machine = sim->machines;
    uint16_t rows = 0u;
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

void hours_machine_overview(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    const SimState *sim = sim_state();
    const SimMachine *m = sim->machines;
    for (uint8_t i = 0; i < sim->machine_count; ++i, ++m) {
        uint8_t kind, palette;
        if (m->y != y) continue;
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
        tiles[m->x] = HOURS_MACHINE_FIRST + kind * 6u + track(m) * 2u + !!hours_worker(i);
        if (!m->hp) palette = ART_P_COPPER;
        else if ((kind < 2u && m->phase == MINE_DRILL_RUNNING && (sim->tick & 1u)) ||
                 (kind >= 2u && m->phase == MINE_DEFENCE_IMPACT)) palette = ART_P_PANEL;
        attrs[m->x] = palette | mirror(sim, m, kind >= 2u);
    }
}

static void sit(ZoomMapRoles *row, uint8_t x, uint8_t tile, uint8_t attr)
{
    row->tiles[x] = tile;
    row->attrs[x] = attr;
}

static void station(ZoomMapRoles *row, const SimState *sim, const SimMachine *m, uint8_t i)
{
    uint8_t tile, attr;
    switch (m->kind) {
        case B_DRILL:
        case B_HEAVY_DRILL:
            tile = m->kind == B_DRILL ? BODY_PLANT_DRILL_OBJ : BODY_PLANT_HEAVY_DRILL_OBJ;
            if (m->phase == MINE_DRILL_RUNNING) tile += 1u + (sim->tick & 1u);
            else if (m->phase == MINE_DRILL_IDLE || m->phase == MINE_DRILL_DISABLED) tile += 3u;
            attr = mirror(sim, m, 0u);
            break;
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
            return;
        default: return;
    }
    if (hours_worker(i)) attr |= HOURS_CREW_INLAY;
    sit(row, m->x, tile + track(m) * POSES, attr);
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
    } else {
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
    } else if (y >= WORLD_FIRST_LEVEL_Y) {
        for (uint8_t i = 0; i < SIM_CART_COUNT; ++i) {
            const SimCart *cart = sim->carts + i;
            if (cart->y != y) continue;
            uint8_t rail = world_terrain_cells[y][cart->x] & WORLD_PAD_TRACK;
            uint8_t body = rail == WORLD_PAD_FAST ? BODY_CART_FAST_EMPTY : BODY_CART_EMPTY;
            uint8_t grade = cart->load ? (cart->tier == HH_COAL_TIER ? COAL_INK : cart->tier) : 0u;
            freight(row, cart->x, body, grade);
        }
    }
    if (y == sim->lift.y) {
        uint8_t body = sim->lift.hp ? BODY_CAGE_EMPTY : BODY_CAGE_DISABLED;
        uint8_t coal = sim->lift.load && sim->lift.tier == HH_COAL_TIER;
        if (sim->lift.max_hp > 20u) body += BODY_CAGE_ARMOURED_EMPTY - BODY_CAGE_EMPTY;
        sit(row, SHAFT_X, body + (sim->lift.load ? (coal ? 1u : sim->lift.tier) : 0u),
            coal ? ART_P_IRON : 0u);
    }
}

void hours_machine_patterns(uint8_t tile, uint8_t attr, uint8_t sub_y,
                            ZoomTile *patterns) MINE_BANKED
{
    uint8_t station_role = tile - BODY_PLANT_DRILL_OBJ;
    uint8_t pose = station_role & (POSES - 1u);
    uint8_t freight_code = attr & HOURS_FREIGHT_INLAY;
    if ((attr & HOURS_CREW_INLAY) && sub_y < 6u) {
        uint8_t column = pose < 8u ? 2u : 0u;
        patterns[column] = hours_crew_patterns[pose][sub_y != 0u];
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
