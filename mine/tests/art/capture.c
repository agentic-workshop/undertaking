/* Compose native-size art evidence from the production renderer's CGB uploads. */
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "fake_gbdk.h"
#include "render.h"
#include "sim_internal.h"
#include "ui.h"

enum { LIMIT_X = 160, LIMIT_Y = 144, VRAM_MASK = 255, TILES = 8 };

static uint8_t palette_index(const uint8_t tile[16], uint8_t x, uint8_t y, uint8_t attr)
{
    unsigned bit = attr & 0x20 ? x : 7u - x;
    unsigned row = attr & 0x40 ? 7u - y : y;
    return (uint8_t)(((tile[row * 2u] >> bit) & 1u) |
                     (((tile[row * 2u + 1u] >> bit) & 1u) << 1u));
}

static uint16_t background(uint8_t x, uint8_t y)
{
    unsigned map_x, map_y, attr, tile;
    const uint8_t *data;
    if (y >= fake_gbdk.window_y) {
        map_x = (x + 7u - fake_gbdk.window_x) & VRAM_MASK;
        map_y = y - fake_gbdk.window_y;
        tile = fake_gbdk.window_tiles[map_y / TILES][map_x / TILES];
        attr = fake_gbdk.window_attributes[map_y / TILES][map_x / TILES];
    } else {
        map_x = (x + fake_gbdk.scroll_x) & VRAM_MASK;
        map_y = (y + fake_gbdk.scroll_y) & VRAM_MASK;
        tile = fake_gbdk.bg_tiles[map_y / TILES][map_x / TILES];
        attr = fake_gbdk.bg_attributes[map_y / TILES][map_x / TILES];
    }
    data = (attr & 0x08u) ? fake_gbdk.bg_data_bank_1[tile] : fake_gbdk.bg_data[tile];
    return fake_gbdk.bg_palettes[attr & 7u][palette_index(data, map_x % TILES, map_y % TILES, attr)];
}

static uint16_t composite(uint8_t x, uint8_t y)
{
    for (unsigned i = 0; i < 40u; ++i) {
        const FakeSprite *sprite = &fake_gbdk.sprites[i];
        int sx = x + 8 - sprite->x;
        int sy = y + 16 - sprite->y;
        if (sx >= 0 && sx < TILES && sy >= 0 && sy < TILES) {
            uint8_t index = palette_index(fake_gbdk.obj_data[sprite->tile],
                                          (uint8_t)sx, (uint8_t)sy, sprite->prop);
            if (index) {
                return fake_gbdk.obj_palettes[sprite->prop & 7u][index];
            }
        }
    }
    return background(x, y);
}

static unsigned scanline_peak(void)
{
    unsigned peak = 0;
    for (unsigned y = 0; y < LIMIT_Y; ++y) {
        unsigned count = 0;
        for (unsigned i = 0; i < 40; ++i) {
            int offset = y + 16 - fake_gbdk.sprites[i].y;
            count += offset >= 0 && offset < TILES;
        }
        if (count > peak) {
            peak = count;
        }
    }
    return peak;
}

static void write_capture(const char *scene)
{
    unsigned y, x, peak;
    render_frame();
    for (unsigned frame = 0; frame < 8u && render_animating(); ++frame) {
        render_frame();
    }
    assert(!render_animating());
    peak = scanline_peak();
    assert(peak <= 10);
    if (strcmp(scene, "crowded-scanline") == 0) {
        assert(peak == 10);
    }
    fprintf(stderr, "%s: peak %u OAM entries on one native scanline\n", scene, peak);
    printf("P6\n%d %d\n255\n", LIMIT_X, LIMIT_Y);
    for (y = 0; y < LIMIT_Y; ++y) {
        for (x = 0; x < LIMIT_X; ++x) {
            uint16_t value = composite(x, y);
            for (unsigned channel = 0; channel < 3; ++channel) {
                putchar((((value >> (channel * 5u)) & 31u) * 255u + 15u) / 31u);
            }
        }
    }
}

static void dig_to(uint8_t y)
{
    while (world_shaft_bottom() < y) {
        assert(sim_build(SHAFT_X, world_shaft_bottom(), B_SINK) == P_OK);
    }
}

static void open_side(uint8_t y, uint8_t distance, int8_t step)
{
    uint8_t i, x = SHAFT_X;
    for (i = 1u; i <= distance; ++i) {
        x += step;
        assert(sim_build(x, y, B_TUNNEL) == P_OK);
        if (i % (WORLD_LAMP_RADIUS + 1u) == 1u) {
            assert(sim_build(x, y, B_LAMP) == P_OK);
        }
    }
}

static void gallery(void)
{
    const unsigned floor = 1;
    ui.scroll = 10;
    ui.x = 11;
    ui.y = WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE - WORLD_SHALLOW_OFFSET;
    mine_sim.cash = 2000;
    mine_sim.tech = TECH_HEAVY_DRILL;
    mine_sim.extracted = 34;

    dig_to(ui.y);
    open_side(ui.y, 8u, 1);
    for (unsigned x = 9; x >= 7; --x) {
        assert(sim_build(x, ui.y, B_TUNNEL) == P_OK);
    }
    for (unsigned x = 11; x <= 18; ++x) {
        uint8_t kind = world_ore_tier(x, ui.y) ? B_HEAVY_DRILL : B_RAIL;
        assert(sim_build(x, ui.y, kind) == P_OK);
        if (kind == B_HEAVY_DRILL) {
            mine_sim.machines[mine_sim.machine_count - 1u].phase = MINE_DRILL_RUNNING;
            break;
        }
    }
    mine_sim.tick = 1;
    mine_sim.carts[floor].x = 11;
    mine_sim.carts[floor].y = ui.y;
    mine_sim.carts[floor].load = 5;
    mine_sim.carts[floor].tier = 2;
    mine_sim.lift.y = ui.y - 1;
    mine_sim.lift.load = 6;
    mine_sim.lift.tier = 2;
}

static void threatened_depth(uint8_t crowded)
{
    const unsigned floor = WORLD_LEVEL_COUNT - 1u;
    const uint8_t y = WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE * floor;
    ui.scroll = WORLD_H - UI_VIEW_ROWS;
    ui.x = 6;
    ui.y = y;
    mine_sim.cash = 2000;
    mine_sim.tech = TECH_ARC;
    mine_sim.wave = 3;

    dig_to(y);
    open_side(y, 8u, 1);
    open_side(y, 8u, -1);

    for (unsigned x = 7; x <= 17; ++x) {
        if (x != SHAFT_X && (crowded || x == 7u || x == 14u)) {
            assert(sim_build(x, y, B_TURRET) == P_OK);
            mine_sim.machines[mine_sim.machine_count - 1u].powered = 1;
            mine_sim.machines[mine_sim.machine_count - 1u].timer = 1;
        }
    }
    for (unsigned i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        mine_sim.enemies[i] = (SimEnemy){.x = 3u + i, .y = y, .kind = i + 1u, .hp = 2u};
    }
    mine_sim.carts[floor].x = 11;
    mine_sim.carts[floor].y = y;
    mine_sim.carts[floor].load = 6;
    mine_sim.carts[floor].tier = 3;
    mine_sim.lift.y = y;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        return 2;
    }
    fake_gbdk_reset();
    sim_init(0x4F4E);
    ui_init();
    render_init();
    if (strcmp(argv[1], "surface") == 0) {
        ui.x = 13;
        ui.y = WORLD_SURFACE_Y;
        mine_sim.crane_load = 5;
        mine_sim.crane_tier = 1;
    } else if (strcmp(argv[1], "active-gallery") == 0) {
        gallery();
    } else if (strcmp(argv[1], "threatened-depth") == 0) {
        threatened_depth(0);
    } else if (strcmp(argv[1], "crowded-scanline") == 0) {
        threatened_depth(1);
    } else if (strcmp(argv[1], "site-palette") == 0) {
        for (unsigned i = WORLD_SURFACE_Y; i < WORLD_FIRST_LEVEL_Y; ++i) ui_input(UI_DOWN);
        ui_input(UI_RIGHT);
        ui_input(UI_A);
    } else {
        return 2;
    }
    write_capture(argv[1]);
    return ferror(stdout);
}
