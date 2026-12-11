#include "zoom_render.h"

#include "art_assets.h"
#include "world.h"
#include "zoom_assets.h"
#include "zoom_controls.h"
#include "zoom_projection.h"

enum { CRANE_HOOK_X = 15u };

static uint8_t freight_sprite(uint8_t x, uint8_t y, uint8_t art, uint8_t palette,
                           uint8_t base, uint8_t grade)
{
    uint8_t role = base + grade * (ZOOM_OBJ_CART_G1 - ZOOM_OBJ_CART_EMPTY);
    return zoom_sprite_add_role((uint16_t)x * 24u, (uint16_t)y * 24u, art, role, palette);
}

uint8_t zoom_freight_sprites(const SimState *sim) MINE_BANKED
{
    const SimLift *lift = &sim->lift;
    uint8_t i, tile, palette, count = 0u;
    uint8_t top = mine_zoom_request.y_tiles, left = mine_zoom_request.x_tiles;

    if (zoom_cell_on_axis(lift->y, top, ZOOM_FIELD_ROWS) &&
        zoom_cell_on_axis(SHAFT_X, left, ZOOM_FIELD_COLS) && lift->y <= world_shaft_bottom()) {
        uint8_t armoured = world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT;
        uint8_t role = lift->hp ? ZOOM_OBJ_CAGE_EMPTY : ZOOM_OBJ_CAGE_DISABLED;
        tile = lift->load ? ART_S_LIFT_CARGO : (armoured ? ART_S_LIFT_ARMOURED : ART_S_LIFT_L);
        if (armoured) role += ZOOM_OBJ_CAGE_ARMOURED_EMPTY - ZOOM_OBJ_CAGE_EMPTY;
        count += freight_sprite(SHAFT_X, lift->y, tile, lift->hp ? ART_O_BRASS : ART_O_CORAL,
                       role, lift->load ? lift->tier : 0u);
    }

    for (i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
        uint8_t terrain, role;
        if (cart->y >= WORLD_H || !zoom_cell_on_axis(cart->y, top, ZOOM_FIELD_ROWS) ||
            !zoom_cell_on_axis(cart->x, left, ZOOM_FIELD_COLS)) continue;
        terrain = world_terrain(cart->x, cart->y);
        if (terrain != TERRAIN_AIR && terrain != TERRAIN_SHAFT) continue;
        tile = ART_S_CART;
        if (cart->load) tile = cart->tier > 1u ? ART_S_CART_LOAD_HIGH : ART_S_CART_LOAD_LOW;
        palette = cart->tier > 1u ? ART_O_ICE : ART_O_BRASS;
        role = world_rail_kind(cart->x, cart->y) == B_FAST_CART
             ? ZOOM_OBJ_CART_FAST_EMPTY : ZOOM_OBJ_CART_EMPTY;
        count += freight_sprite(cart->x, cart->y, tile, palette, role, cart->load ? cart->tier : 0u);
    }

    if (!zoom_cell_on_axis(WORLD_SURFACE_Y, top, ZOOM_FIELD_ROWS)) return count;
    if (sim->crane_load) {
        count += freight_sprite(CRANE_HOOK_X, WORLD_SURFACE_Y, ART_S_CRANE_LOAD, ART_O_BRASS,
                       ZOOM_OBJ_CRANE_EMPTY, sim->crane_tier);
    }
    if (sim->truck_away == MINE_TRUCK_DOCKED) {
        count += freight_sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK, ART_O_BRASS,
                       ZOOM_OBJ_TRUCK_EMPTY, sim->truck_load ? sim->truck_tier : 0u);
    }
    return count;
}
