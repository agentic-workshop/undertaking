#include "world_internal.h"

#include <string.h>

enum {
    SITE_EMPTY, SITE_DRILL, SITE_BOILER, SITE_TURRET,
    SITE_HEAVY, SITE_ARC, SITE_CAPACITOR
};

static const BuildingKind site_kinds[WORLD_PAD_STRUCTURE + 1u] = {
    B_NONE, B_DRILL, B_BOILER, B_TURRET,
    B_HEAVY_DRILL, B_ARC, B_ARC_CAPACITOR
};
static const uint8_t site_codes[B_COUNT] = {
    [B_DRILL] = SITE_DRILL, [B_BOILER] = SITE_BOILER, [B_TURRET] = SITE_TURRET,
    [B_HEAVY_DRILL] = SITE_HEAVY, [B_ARC] = SITE_ARC
};
BuildingKind world_surface_buildings[WORLD_W];

static uint8_t inward(uint8_t x)
{
    return x < SHAFT_X ? x + 1u : x - 1u;
}

static BuildingKind rail_kind(uint8_t flags)
{
    flags &= WORLD_PAD_TRACK;
    if (!flags) return B_NONE;
    return flags == WORLD_PAD_FAST ? B_FAST_CART : B_RAIL;
}

BuildingKind world_rail_kind(uint8_t x, uint8_t y)
{
    return rail_kind(world_pad_flags(x, y));
}

BuildingKind world_building(uint8_t x, uint8_t y)
{
    uint8_t flags;
    if (x >= WORLD_W) return B_NONE;
    if (y == WORLD_SURFACE_Y) return world_surface_buildings[x];
    flags = world_pad_flags(x, y);
    if (flags & WORLD_PAD_STRUCTURE) return site_kinds[flags & WORLD_PAD_STRUCTURE];
    return rail_kind(flags);
}

bool world_has_lamp(uint8_t x, uint8_t y)
{
    return (world_pad_flags(x, y) & WORLD_PAD_LAMP) != 0u;
}

bool world_is_lit(uint8_t x, uint8_t y)
{
    uint8_t first, last;
    if (x >= WORLD_W || y >= WORLD_H) return false;
    if (y <= WORLD_SURFACE_Y) return true;
    if (x == SHAFT_X) return y <= world_shaft_bottom();
    if (!world_is_gallery_pad(x, y)) return false;
    first = x - WORLD_LAMP_RADIUS;
    last = x + WORLD_LAMP_RADIUS;
    if (x < SHAFT_X && last >= SHAFT_X) last = SHAFT_X - 1u;
    if (x > SHAFT_X && first <= SHAFT_X) first = SHAFT_X + 1u;
    for (; first <= last; ++first) {
        if (world_has_lamp(first, y)) return true;
    }
    return false;
}

bool world_rail_connected(uint8_t x, uint8_t y)
{
    if (x >= WORLD_W || y > world_shaft_bottom() || y < WORLD_FIRST_LEVEL_Y) return false;
    if (x == SHAFT_X) return world_gallery_open(y);
    for (; x != SHAFT_X; x = inward(x)) {
        if (!(world_pad_flags(x, y) & WORLD_PAD_TRACK)) return false;
    }
    return true;
}

bool world_drill_connected(uint8_t x, uint8_t y)
{
    return world_is_gallery_pad(x, y) && world_rail_connected(inward(x), y);
}

void world_install_lamp(uint8_t x, uint8_t y)
{
    world_set_pad_flags(x, y, world_pad_flags(x, y) | WORLD_PAD_LAMP);
}

void world_install_equipment(uint8_t x, uint8_t y, BuildingKind kind)
{
    uint8_t flags;
    if (y == WORLD_SURFACE_Y) {
        world_surface_buildings[x] = kind;
        return;
    }

    flags = world_pad_flags(x, y);
    if (kind == B_RAIL || kind == B_FAST_CART) {
        flags = (flags & ~WORLD_PAD_TRACK) | (kind == B_RAIL ? WORLD_PAD_RAIL : WORLD_PAD_FAST);
    } else {
        flags = (flags & ~WORLD_PAD_STRUCTURE) | site_codes[kind];
        if (kind == B_ARC) {
            uint8_t cap = world_arc_capacitor_x(x);
            world_set_pad_flags(cap, y, world_pad_flags(cap, y) | SITE_CAPACITOR);
        }
    }
    world_set_pad_flags(x, y, flags);
}

void world_sites_init(void)
{
    memset(world_surface_buildings, B_NONE, sizeof world_surface_buildings);
    world_install_equipment(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y, B_RAIL);
    world_install_equipment(SHAFT_X - 2u, WORLD_FIRST_LEVEL_Y, B_RAIL);
    world_install_equipment(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, B_DRILL);
    world_install_equipment(WORLD_START_BOILER_X, WORLD_SURFACE_Y, B_BOILER);
    world_install_equipment(WORLD_START_CRANE_X, WORLD_SURFACE_Y, B_CRANE);
    world_install_lamp(SHAFT_X - 2u, WORLD_FIRST_LEVEL_Y);
}
