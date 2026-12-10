#include "world.h"

static bool replaces(BuildingKind existing, BuildingKind kind)
{
    return (kind == B_HEAVY_DRILL && existing == B_DRILL) ||
           (kind == B_ARC && existing == B_TURRET) ||
           (kind == B_FAST_CART && existing == B_RAIL);
}

uint8_t world_arc_capacitor_x(uint8_t anchor_x)
{
    return anchor_x < SHAFT_X ? anchor_x - 1u : anchor_x + 1u;
}

static bool recovery_pad(uint8_t x, uint8_t y)
{
    return y == WORLD_FIRST_LEVEL_Y &&
           (x == SHAFT_X + 1u || x == WORLD_BACKUP_DRILL_X);
}

static PlacementReason clear_pad(uint8_t x, uint8_t y)
{
    if (world_terrain(x, y) != TERRAIN_AIR) {
        return P_SPACE;
    }
    if (world_terrain(x, y + 1u) == TERRAIN_AIR) {
        return P_SUPPORT;
    }
    return P_OK;
}

static PlacementReason arc_footprint(uint8_t x, uint8_t y, BuildingKind existing)
{
    uint8_t capacitor = world_arc_capacitor_x(x);
    PlacementReason reason;

    if (capacitor >= WORLD_W) {
        return P_BOUNDS;
    }
    if (world_building(capacitor, y) != B_NONE) {
        return P_OCCUPIED;
    }
    if (recovery_pad(capacitor, y)) {
        return P_RESERVED;
    }
    reason = clear_pad(capacitor, y);
    if (reason != P_OK) {
        return reason;
    }
    if (!world_is_service_row(y)) {
        return P_SPACE;
    }
    if (!world_is_lit(capacitor, y)) {
        return P_DARK;
    }
    return existing == B_TURRET ? P_OK : P_UPGRADE;
}

static PlacementReason tunnel_reason(uint8_t x, uint8_t y)
{
    if (x < WORLD_GALLERY_LEFT || x > WORLD_GALLERY_RIGHT) {
        return P_BOUNDS;
    }
    if (x == SHAFT_X) {
        return P_SHAFT;
    }
    if (world_level_index(y) >= WORLD_LEVEL_COUNT) {
        return P_SPACE;
    }
    if (!world_is_service_row(y)) {
        return P_STATION;
    }
    if (world_terrain(x, y) == TERRAIN_AIR) {
        return P_OCCUPIED;
    }
    return world_tunnel_frontier(x, y) ? P_OK : P_FRONTIER;
}

PlacementReason world_place_reason(uint8_t x, uint8_t y, BuildingKind kind,
                                  uint8_t tech_flags)
{
    static const uint8_t requirements[B_COUNT] = {
        0u, 0u, 0u, 0u, 0u, 0u, TECH_HEAVY_DRILL, TECH_ARC,
        TECH_FAST_CART, TECH_ARMOURED_LIFT
    };
    BuildingKind existing;
    PlacementReason reason;

    if (x >= WORLD_W || y >= WORLD_H) {
        return P_BOUNDS;
    }
    if (kind == B_NONE || kind >= B_COUNT) {
        return P_KIND;
    }
    if ((tech_flags & requirements[kind]) != requirements[kind]) {
        return P_LOCKED;
    }

    if (kind == B_SINK) {
        if (x != SHAFT_X) {
            return P_SHAFT;
        }
        if (!world_shaft_frontier(x, y)) {
            return P_FRONTIER;
        }
        return world_shaft_bottom() == WORLD_LAST_LEVEL_Y ? P_BEDROCK : P_OK;
    }
    if (kind == B_TUNNEL) {
        return tunnel_reason(x, y);
    }
    if (kind == B_LAMP) {
        if (x == SHAFT_X) {
            return P_SHAFT;
        }
        if (!world_is_service_row(y) || world_terrain(x, y) != TERRAIN_AIR) {
            return P_SPACE;
        }
        return world_has_lamp(x, y) ? P_OCCUPIED : P_OK;
    }

    existing = world_building(x, y);
    if (x == SHAFT_X || kind == B_ARMOURED_LIFT) {
        if (kind != B_ARMOURED_LIFT || x != SHAFT_X || y != WORLD_SURFACE_Y) {
            return P_SHAFT;
        }
        return existing == B_NONE ? P_OK : P_OCCUPIED;
    }
    if ((existing != B_NONE && !replaces(existing, kind)) ||
        (x == WORLD_TRUCK_X && y == WORLD_SURFACE_Y)) {
        return P_OCCUPIED;
    }
    if (kind == B_FAST_CART) {
        return existing == B_NONE ? P_UPGRADE : P_OK;
    }
    reason = clear_pad(x, y);
    if (reason != P_OK) {
        return reason;
    }
    if (y != WORLD_SURFACE_Y && !world_is_service_row(y)) {
        return P_SPACE;
    }
    if (!world_is_lit(x, y)) {
        return P_DARK;
    }
    if (kind == B_ARC) {
        return arc_footprint(x, y, existing);
    }

    switch (kind) {
        case B_DRILL:
        case B_HEAVY_DRILL: {
            uint8_t tier = world_ore_tier(x, y);
            if (!tier) {
                return P_ORE;
            }
            if (kind == B_DRILL && tier > 1u) {
                return P_TIER;
            }
            return world_drill_connected(x, y) ? P_OK : P_ROUTE;
        }
        case B_RAIL:
            if (y == WORLD_FIRST_LEVEL_Y && x == WORLD_BACKUP_DRILL_X) {
                return P_RESERVED;
            }
            return world_drill_connected(x, y) ? P_OK : P_ROUTE;
        case B_CRANE:
            if (y != WORLD_SURFACE_Y || (x != SHAFT_X - 1u && x != SHAFT_X + 1u)) {
                return P_ROUTE;
            }
            return P_OK;
        default:
            /* Keep a one-rail recovery route open when the starter seam runs dry. */
            if (recovery_pad(x, y)) {
                return P_RESERVED;
            }
            return P_OK;
    }
}

const char *world_reason_text(PlacementReason reason)
{
    static const char *const messages[] = {
        "OK", "MAP EDGE", "INVALID ITEM", "RESEARCH FIRST", "SHAFT RESERVED",
        "OCCUPIED", "NEEDS CLEAR PAD", "NEEDS FLOOR", "NEEDS ORE", "HEAVY DRILL",
        "NEEDS ROUTE", "NEEDS BASE ITEM", "LOW CASH", "MACHINE LIMIT", "FREIGHT RESERVE",
        "NEEDS A LAMP", "NEEDS DIG FACE", "BEDROCK LIMIT", "STATION ELSEWHERE"
    };
    return reason < sizeof messages / sizeof *messages ? messages[reason] : "INVALID";
}
