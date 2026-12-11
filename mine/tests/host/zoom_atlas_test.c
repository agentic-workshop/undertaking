#include <assert.h>
#include <string.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "hal.h"
#include "zoom_assets.h"
#include "zoom_controls.h"
#include "zoom_objects.h"
#include "zoom_projection.h"
#include "zoom_render.h"

static void check_surface(void)
{
    ZoomTile row[60], day[60], changed[60];
    unsigned star_changes = 0u, relief_changes = 0u;

    for (uint8_t stage = 0u; stage < 3u; ++stage) {
        for (uint8_t y = 0u; y < 15u; ++y) {
            zoom_surface_span(stage, 0u, y, 0u, 0u, 60u, day);
            zoom_surface_span(stage, 0u, y, 0u, 1u, 60u, changed);
            for (uint8_t x = 0u; x < 60u; ++x) star_changes += day[x] != changed[x];

            for (uint8_t relief = 0u; relief < 8u; ++relief) {
                zoom_surface_span(stage, 0u, y, relief, 0u, 60u, row);
                for (uint8_t x = 0u; x < 60u; ++x) {
                    assert(row[x] == zoom_surface_tile(stage, x, y, relief, 0u));
                    assert((row[x] & ZOOM_TILE_PATTERN_MASK) < ZOOM_PATTERN_COUNT);
                    relief_changes += row[x] != day[x];
                }
            }
        }
    }
    assert(star_changes && relief_changes);

    const ZoomTile border = zoom_surface_tile(3u, 0u, 0u, 0u, 0u);
    assert(border == zoom_surface_tile(0u, 60u, 0u, 0u, 0u));
    assert(border == zoom_surface_tile(0u, 0u, 15u, 0u, 0u));
    zoom_surface_span(0u, 59u, 0u, 0u, 1u, 2u, row);
    assert(row[0] == border && row[1] == border);
}

static void check_uploads(void)
{
    const uint8_t slot = 14u;
    uint8_t expected[16];
    for (uint16_t art = 0u; art < ZOOM_PATTERN_COUNT; ++art) {
        VBK_REG = 1u;
        zoom_upload_bg_pattern(art, slot, 0u);
        assert(VBK_REG == 1u);
        memcpy(expected, fake_gbdk.bg_data[slot], sizeof expected);

        VBK_REG = 0u;
        memset(fake_gbdk.bg_data_bank_1[slot], 0x7f, sizeof expected);
        memset(fake_gbdk.obj_data_bank_1[slot], 0x7f, sizeof expected);
        zoom_upload_bg_pattern(art, slot, 1u);
        zoom_upload_obj_pattern(art, slot);
        assert(VBK_REG == 0u);
        assert(!memcmp(expected, fake_gbdk.bg_data_bank_1[slot], sizeof expected));
        assert(!memcmp(expected, fake_gbdk.obj_data_bank_1[slot], sizeof expected));
    }

    memset(fake_gbdk.bg_data[slot], 0x75, sizeof expected);
    memcpy(expected, fake_gbdk.bg_data[slot], sizeof expected);
    zoom_upload_bg_pattern(ZOOM_PATTERN_COUNT, slot, 0u);
    assert(!memcmp(expected, fake_gbdk.bg_data[slot], sizeof expected));
}

static uint8_t surface_change_count(const ZoomMapRequest *old, const ZoomMapRequest *next,
                                    const ZoomMapRoles *floor)
{
    uint8_t first_x = old->x > next->x ? old->x : next->x;
    uint8_t last_x = (old->x < next->x ? old->x : next->x) + ZOOM_FIELD_COLS;
    uint8_t first_y = old->y > next->y ? old->y : next->y;
    uint8_t last_y = WORLD_SURFACE_Y * ZOOM_CELL_TILES + (floor ? ZOOM_CELL_TILES : 0u);
    uint8_t changed = 0u;
    if (next->night && first_y < 6u) first_y = 6u;
    for (uint8_t y = first_y; y < last_y; ++y) {
        for (uint8_t x = first_x; x < last_x; ++x) {
            if (y >= WORLD_SURFACE_Y * ZOOM_CELL_TILES) {
                uint8_t role = floor->tiles[x / ZOOM_CELL_TILES];
                if (role != ART_SURFACE_FLOOR && role != ART_SURFACE_SKY) continue;
            }
            ZoomTile before = zoom_surface_tile(old->settlement, x, y, old->y >> 1u, old->night);
            ZoomTile after = zoom_surface_tile(next->settlement, x, y, next->y >> 1u, next->night);
            if (before != after && ++changed > HAL_ZOOM_OVERLAP_MAX) return changed;
        }
    }
    return changed;
}

static void check_relief_admission(void)
{
    ZoomMapRoles floor = {0};
    ZoomMapRequest old = {0}, next = {0};
    uint8_t saw_larger_pan = 0u;
    for (uint8_t x = 0u; x < WORLD_W; ++x)
        floor.tiles[x] = x & 1u ? ART_SURFACE_FLOOR : ART_AIR;

    for (uint8_t stage = 0u; stage < 3u; ++stage) {
        old.settlement = next.settlement = stage;
        for (uint8_t night = 0u; night < 2u; ++night) {
            old.night = next.night = night;
            for (uint8_t x = 0u; x <= 36u; x += 9u) {
                old.x = x;
                next.x = x + 3u;
                for (uint8_t y = 0u; y < 15u; ++y) {
                    old.y = y;
                    next.y = y + 1u;
                    uint8_t sky_only = surface_change_count(&old, &next, NULL) > HAL_ZOOM_OVERLAP_MAX;
                    uint8_t including_floor = surface_change_count(&old, &next, &floor) > HAL_ZOOM_OVERLAP_MAX;
                    assert(zoom_surface_relief_overflow(&old, &next, NULL) == sky_only);
                    assert(zoom_surface_relief_overflow(&old, &next, &floor) == including_floor);
                    assert(zoom_surface_relief_overflow(&next, &old, &floor) == including_floor);
                    saw_larger_pan |= including_floor;
                }
            }
        }
    }
    assert(saw_larger_pan);
    old = next = (ZoomMapRequest){.y = 2u};
    next.settlement = 1u;
    assert(!zoom_surface_relief_overflow(&old, &next, &floor));
    old.settlement = next.settlement;
    next.night = 1u;
    assert(!zoom_surface_relief_overflow(&old, &next, &floor));
    old.night = next.night;
    old.settlement = next.settlement = 3u;
    assert(!zoom_surface_relief_overflow(&old, &next, &floor));
}

static void check_sprite_role(uint8_t index, uint8_t role)
{
    const uint8_t reference_slot = 200u;
    const FakeSprite *sprite = &fake_gbdk.sprites[index];
    uint8_t compact = zoom_obj_stamps[role].compact;
    assert(compact != ZOOM_OBJ_NO_ROLE && sprite->x && sprite->y);
    assert(zoom_obj_stamps[compact].count == 1u && (sprite->prop & 8u));
    ZoomTile expected = zoom_obj_pieces[zoom_obj_stamps[compact].first].packed;
    zoom_upload_obj_pattern(expected & ZOOM_TILE_PATTERN_MASK, reference_slot);
    assert(!memcmp(fake_gbdk.obj_data_bank_1[sprite->tile],
                   fake_gbdk.obj_data_bank_1[reference_slot], 16u));
}

static void check_freight_shapes(void)
{
    const PanelBounds no_panel = {0};
    const ZoomMapRequest gallery = {.x = 24u, .y = 16u};
    const ZoomMapRequest yard = {.x = 40u, .y = 9u};
    ZoomMapRoles roles[ZOOM_MAP_ROLE_ROWS];
    uint8_t tags[ZOOM_OAM_CAPACITY];

    sim_init(MINE_DEFAULT_SEED);
    assert(world_place(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT, TECH_ARMOURED_LIFT) == P_OK);
    assert(world_place(SHAFT_X - 1u, WORLD_FIRST_LEVEL_Y, B_FAST_CART, TECH_FAST_CART) == P_OK);
    SimState scene = *sim_state();
    for (uint8_t i = 0u; i < SIM_CART_COUNT; ++i) scene.carts[i].y = WORLD_H;
    scene.lift.y = 6u;
    scene.lift.load = SIM_LIFT_CAPACITY;
    scene.lift.tier = 2u;
    scene.lift.hp = 0u;
    scene.carts[0] = (SimCart){.x = SHAFT_X - 1u, .y = WORLD_FIRST_LEVEL_Y, .load = 1u, .tier = 3u};
    scene.carts[1] = (SimCart){.x = SHAFT_X, .y = 7u, .load = 1u, .tier = 2u};
    scene.truck_away = MINE_TRUCK_AWAY;

    zoom_map_invalidate(roles);
    zoom_sprites_cache_roles(tags);
    mine_zoom_request.x_tiles = gallery.x;
    mine_zoom_request.y_tiles = gallery.y;
    zoom_sprites_begin(&gallery, &no_panel);
    assert(zoom_freight_sprites(&scene) == 3u);
    zoom_sprites_present();
    check_sprite_role(0u, ZOOM_OBJ_CAGE_ARMOURED_DISABLED_G2);
    check_sprite_role(1u, ZOOM_OBJ_CART_FAST_G3);
    check_sprite_role(2u, ZOOM_OBJ_CART_G2);

    scene.lift.y = world_shaft_bottom() + 1u;
    scene.carts[0].y = scene.carts[1].y = WORLD_H;
    scene.crane_load = 1u;
    scene.crane_tier = 2u;
    scene.truck_away = MINE_TRUCK_DOCKED;
    scene.truck_load = 1u;
    scene.truck_tier = 3u;
    mine_zoom_request.x_tiles = yard.x;
    mine_zoom_request.y_tiles = yard.y;
    zoom_sprites_begin(&yard, &no_panel);
    assert(zoom_freight_sprites(&scene) == 2u);
    zoom_sprites_present();
    check_sprite_role(0u, ZOOM_OBJ_CRANE_G2);
    check_sprite_role(1u, ZOOM_OBJ_TRUCK_G3);
    assert(fake_gbdk.sprites[2].y == 0u);
}

int main(void)
{
    fake_gbdk_reset();
    check_surface();
    check_uploads();
    check_relief_admission();
    check_freight_shapes();
    return 0;
}
