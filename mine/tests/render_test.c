#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "render.h"
#include "sim_internal.h"
#include "ui.h"

static uint8_t bg_tile(uint8_t x, uint8_t y)
{
    return fake_gbdk.bg_tiles[y & 31u][x];
}

static uint8_t font(char character)
{
    const char *code = strchr(mine_glyphs, character);
    assert(code != NULL);
    return ART_GLYPH_FIRST + (uint8_t)(code - mine_glyphs);
}

static const FakeSprite *find_sprite(uint8_t x, uint8_t y, uint8_t tile)
{
    const uint8_t pixel_x = (x + 1u) * 8u;
    const uint8_t pixel_y = (y - ui.scroll + 2u) * 8u;
    unsigned i;
    for (i = 0; i < 40u; ++i) {
        const FakeSprite *sprite = &fake_gbdk.sprites[i];
        if (sprite->x == pixel_x && sprite->y == pixel_y && sprite->tile == tile)
            return sprite;
    }
    return NULL;
}

static void begin(void)
{
    fake_gbdk_reset();
    sim_init(0x1984);
    ui_init();
    render_init();
    render_frame();
}

static void press(uint8_t keys)
{
    ui_input(keys);
    render_frame();
}

static void carve_right(uint8_t y, uint8_t through)
{
    while (world_shaft_bottom() < y) {
        assert(world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0) == P_OK);
    }
    for (uint8_t x = SHAFT_X + 1u; x <= through; ++x) {
        assert(world_place(x, y, B_TUNNEL, 0) == P_OK);
    }
    for (uint8_t x = SHAFT_X + 1u; x < through || x == SHAFT_X + 1u; x += WORLD_LAMP_RADIUS) {
        assert(world_place(x, y, B_LAMP, 0) == P_OK);
    }
}

static void assert_view(void)
{
    assert(fake_gbdk.scroll_x == 0);
    assert(fake_gbdk.scroll_y == (uint8_t)((ui.scroll & 31u) * 8u));
    assert(fake_gbdk.window_x == 7);
    assert(fake_gbdk.window_y == (UI_VIEW_ROWS - ui_menu_rows()) * 8u);
    assert(fake_gbdk.window_tiles[ui_menu_rows()][0] == ART_ICON_CASH);
    assert(fake_gbdk.window_tiles[ui_menu_rows() + 1u][0] == ART_ICON_POWER);
    assert(fake_gbdk.window_attributes[ui_menu_rows()][0] == ART_P_HUD);
}

static void viewport(void)
{
    unsigned i;
    uint32_t writes;
    uint8_t hud[20];

    begin();
    assert(memcmp(fake_gbdk.bg_data, mine_bg_tiles, sizeof mine_bg_tiles) == 0);
    assert(memcmp(fake_gbdk.obj_data, mine_obj_tiles, sizeof mine_obj_tiles) == 0);
    assert(memcmp(fake_gbdk.bg_palettes, mine_bg_palettes, sizeof mine_bg_palettes) == 0);
    assert(memcmp(fake_gbdk.obj_palettes, mine_obj_palettes, sizeof mine_obj_palettes) == 0);
    assert(bg_tile(SHAFT_X, WORLD_SURFACE_Y) == ART_SHAFT_HEAD);
    assert(bg_tile(SHAFT_X, 1) == ART_HEADFRAME_TOP_R);
    assert(bg_tile(0, WORLD_SURFACE_Y + 1u) == ART_SURFACE_FLOOR);
    assert(bg_tile(WORLD_W - 1u, WORLD_SURFACE_Y + 1u) == ART_SURFACE_FLOOR);
    assert(find_sprite(SHAFT_X, WORLD_SURFACE_Y, ART_S_CURSOR));
    assert(find_sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK));
    assert_view();

    writes = fake_gbdk.bg_writes;
    render_frame();
    assert(fake_gbdk.bg_writes == writes);
    assert(fake_gbdk.window_writes <= 4);
    memcpy(hud, fake_gbdk.window_tiles[0], sizeof hud);

    for (i = 0; i < WORLD_W; ++i) press(UI_RIGHT);
    assert(ui.x == WORLD_W - 1u);
    for (i = 0; i < WORLD_H; ++i) {
        press(UI_DOWN);
        assert_view();
        assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
        assert(memcmp(hud, fake_gbdk.window_tiles[0], sizeof hud) == 0);
    }
    assert(ui.scroll == WORLD_H - UI_VIEW_ROWS && ui.y == WORLD_H - 1u);
    assert(bg_tile(0, WORLD_H - 1u) == ART_ROCK_BEDROCK);
    assert(bg_tile(WORLD_W - 1u, WORLD_H - 1u) == ART_ROCK_BEDROCK);
    assert(bg_tile(SHAFT_X, WORLD_H - 1u) == ART_ROCK_BEDROCK);
    /* A new build revision invalidates a cached site even while it is off-screen. */
    carve_right(WORLD_FIRST_LEVEL_Y, SHAFT_X + 1u);
    assert(world_place(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y, B_RAIL, 0) == P_OK);
    for (i = 0; i < WORLD_W; ++i) press(UI_LEFT);
    assert(ui.x == 0);
    for (i = 0; i < WORLD_H; ++i) {
        press(UI_UP);
        assert_view();
        assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    }
    assert(ui.scroll == 0 && ui.y == 0);
    assert(bg_tile(SHAFT_X, 1) == ART_HEADFRAME_TOP_R);
    assert(bg_tile(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y) == ART_RAIL_LIT);
}

static void overlays(void)
{
    unsigned i;
    uint8_t x;
    uint32_t writes;
    begin();
    press(UI_A);
    assert_view();
    assert(fake_gbdk.window_tiles[0][0] == ART_PANEL_TITLE);
    assert(fake_gbdk.window_tiles[0][1] == font('L'));
    assert(fake_gbdk.window_tiles[1][0] == ART_ICON_ARROW);
    assert(fake_gbdk.window_attributes[1][8] == ART_P_PANEL);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    writes = fake_gbdk.window_writes;
    render_frame();
    assert(fake_gbdk.window_writes == writes);
    press(UI_DOWN);
    assert(fake_gbdk.window_tiles[2][0] == ART_ICON_ARROW);
    assert(fake_gbdk.window_attributes[2][8] == ART_P_PANEL);
    assert(fake_gbdk.window_attributes[1][8] != ART_P_PANEL);
    press(UI_B);
    assert_view();

    press(UI_SELECT);
    press(UI_A);
    assert_view();
    assert(fake_gbdk.window_y == 80);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    press(UI_B);
    press(UI_B);
    assert_view();

    press(UI_START);
    assert_view();
    assert(fake_gbdk.window_tiles[0][1] == font('S')); /* Shift paused */
    press(UI_B);

    for (i = 0; i < WORLD_H; ++i) press(UI_DOWN);
    press(UI_A);
    assert_view();
    assert(ui.scroll > WORLD_H - UI_VIEW_ROWS);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    press(UI_B);
    assert(ui.scroll == WORLD_H - UI_VIEW_ROWS);

    while (ui.y > WORLD_FIRST_LEVEL_Y + WORLD_LEVEL_STRIDE) press(UI_UP);
    for (x = SHAFT_X + 1u; x <= WORLD_GALLERY_RIGHT; ++x) {
        if (world_ore_tier(x, ui.y) > 1u) break;
    }
    assert(x <= WORLD_GALLERY_RIGHT);
    carve_right(ui.y, x);
    for (uint8_t rail = SHAFT_X + 1u; rail < x; ++rail) {
        assert(world_place(rail, ui.y, B_RAIL, 0) == P_OK);
    }
    ui.x = x;
    press(UI_A);
    press(UI_A);
    assert_view();
    assert(ui_menu_rows() == UI_MENU_MAX_ROWS);
    assert(fake_gbdk.window_tiles[1][19] == ART_PANEL_THUMB);
    assert(fake_gbdk.window_tiles[4][19] == ART_PANEL_SCROLL);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    for (i = 0; i < 4; ++i) press(UI_DOWN);
    assert(fake_gbdk.window_tiles[4][19] == ART_PANEL_THUMB);
    assert(fake_gbdk.window_tiles[4][0] == ART_ICON_ARROW);
}

static void site_updates(void)
{
    const uint8_t y = WORLD_FIRST_LEVEL_Y;
    uint32_t writes;
    begin();
    assert(bg_tile(SHAFT_X, y) == ART_SHAFT_BASE);
    assert(bg_tile(SHAFT_X, y + 1u) == ART_SHAFT_FRONTIER);
    assert(bg_tile(11, y) == ART_ROCK_SOFT);
    assert(bg_tile(11, y - 1u) != ART_GALLERY_LAMP);
    assert(bg_tile(8, y - 1u) == ART_GALLERY_LAMP);
    assert(fake_gbdk.bg_attributes[y + 1u][WORLD_BACKUP_DRILL_X] == ART_P_SHALE);

    assert(world_place(11, y, B_TUNNEL, 0) == P_OK);
    writes = fake_gbdk.bg_writes;
    render_frame();
    assert(fake_gbdk.bg_writes - writes <= 6);
    assert(bg_tile(11, y - 1u) == ART_GALLERY_BEAM);
    assert(bg_tile(11, y) == ART_GALLERY_FLOOR);
    assert(bg_tile(12, y) == ART_ROCK_SOFT);

    for (uint8_t x = 12; x <= 14; ++x) assert(world_place(x, y, B_TUNNEL, 0) == P_OK);
    assert(world_place(13, y, B_LAMP, 0) == P_OK);
    render_frame();
    assert(bg_tile(13, y - 1u) == ART_GALLERY_LAMP);
    assert(bg_tile(11, y) == ART_GALLERY_LIT);
    assert(fake_gbdk.bg_attributes[y + 1u][WORLD_BACKUP_DRILL_X] == ART_P_BRASS);
    assert(world_place(11, y, B_RAIL, 0) == P_OK);
    render_frame();
    assert(bg_tile(11, y) == ART_RAIL_LIT);

    assert(world_place(11, y, B_FAST_CART, TECH_FAST_CART) == P_OK);
    assert(world_place(13, y, B_TURRET, 0) == P_OK);
    assert(world_place(13, y, B_ARC, TECH_ARC) == P_OK);
    assert(world_place(SHAFT_X, WORLD_SURFACE_Y, B_ARMOURED_LIFT, TECH_ARMOURED_LIFT) == P_OK);
    render_frame();
    assert(bg_tile(11, y) == ART_RAIL_SWITCH);
    assert(bg_tile(13, y) == ART_TURRET_PAD);
    assert(bg_tile(14, y) == ART_BUILD_CAPACITOR);
    assert(fake_gbdk.bg_attributes[WORLD_SURFACE_Y][SHAFT_X] == ART_P_IRON);
    assert(find_sprite(SHAFT_X, WORLD_SURFACE_Y, ART_S_LIFT_ARMOURED));

    assert(world_ore_take(WORLD_START_DRILL_X, y, 255u) != 0);
    assert(world_place(SHAFT_X, y, B_SINK, 0) == P_OK);
    render_frame();
    assert(bg_tile(SHAFT_X, y) == ART_SHAFT_A);
    assert(bg_tile(SHAFT_X, y + WORLD_SINK_STEP) == ART_SHAFT_BASE);
    assert(bg_tile(SHAFT_X, y + WORLD_SINK_STEP + 1u) == ART_SHAFT_FRONTIER);
    assert(bg_tile(WORLD_START_DRILL_X, y + 1u) >= ART_ROCK_CAP_A);
    assert(bg_tile(WORLD_START_DRILL_X, y + 1u) <= ART_ROCK_CAP_B);

    /* A new shift clears terrain and placements in cached ring slots. */
    sim_init(0xbabe);
    ui_init();
    render_frame();
    assert(bg_tile(SHAFT_X, y) == ART_SHAFT_BASE);
    assert(bg_tile(SHAFT_X, y + 1u) == ART_SHAFT_FRONTIER);
    assert(bg_tile(11, y) == ART_ROCK_SOFT);
    assert(bg_tile(13, y) != ART_TURRET_PAD);
    assert(find_sprite(SHAFT_X, WORLD_SURFACE_Y, ART_S_LIFT_L));
    ui.scroll = WORLD_LEVEL_STRIDE;
    render_frame();
    assert(!find_sprite(SHAFT_X, y + WORLD_LEVEL_STRIDE, ART_S_CART));
}

static void freight_and_threats(void)
{
    unsigned i, line_sprites = 0;
    const FakeSprite *sprite;
    begin();
    mine_sim.tick = 1;
    mine_sim.cash = UINT16_MAX;
    mine_sim.extracted = UINT16_MAX;
    mine_sim.fuel = 120;
    mine_sim.debt = 1;
    mine_sim.truck_away = MINE_TRUCK_AWAY;
    mine_sim.crane_load = 4;
    mine_sim.lift.load = 4;
    mine_sim.lift.y = 7;
    mine_sim.carts[0].x = 8;
    mine_sim.carts[0].load = 3;
    mine_sim.carts[0].tier = 1;
    mine_sim.enemies[0] = (SimEnemy){2, 8, SIM_THREAT_FUNGUS, 4, 0, MINE_THREAT_ADVANCING, 0};
    mine_sim.enemies[1] = (SimEnemy){13, 8, SIM_THREAT_VINE, 5, 0, MINE_THREAT_ADVANCING, 0};
    mine_sim.enemies[2] = (SimEnemy){14, 8, SIM_THREAT_OOZE, 8, 0, MINE_THREAT_ADVANCING, 0};
    mine_sim.machine_count = 12;
    for (i = 0; i < mine_sim.machine_count; ++i) {
        mine_sim.machines[i] = (SimMachine){ .x = i + 3u, .y = 8, .kind = B_TURRET, .hp = 5 };
    }
    mine_sim.machines[0].kind = B_HEAVY_DRILL;
    mine_sim.machines[0].phase = MINE_DRILL_RUNNING;
    mine_sim.machines[1].kind = B_ARC;
    mine_sim.machines[2].timer = 1;
    mine_sim.machines[2].powered = 1;
    mine_sim.machines[3].kind = B_DRILL;
    mine_sim.machines[4].hp = 0;
    render_frame();

    assert(!find_sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK));
    assert(find_sprite(15, WORLD_SURFACE_Y, ART_S_CRANE_LOAD));
    assert(find_sprite(SHAFT_X, 7, ART_S_LIFT_CARGO));
    assert(find_sprite(8, 8, ART_S_CART_LOAD_LOW));
    assert(find_sprite(2, 8, ART_S_ENEMY_R1));
    sprite = find_sprite(13, 8, ART_S_VINE1);
    assert(sprite && sprite->prop == (0x20 | ART_O_MINT));
    assert(find_sprite(14, 8, ART_S_OOZE1));
    assert(find_sprite(3, 8, ART_S_DRILL_R1));
    assert(find_sprite(4, 8, ART_S_ARC_R));
    assert(find_sprite(5, 8, ART_S_TURRET_FIRE_R));
    assert(find_sprite(6, 8, ART_S_DRILL_R0));
    sprite = find_sprite(7, 8, ART_S_TURRET_R);
    assert(sprite && sprite->prop == ART_O_CORAL);
    for (i = 0; i < 40u; ++i) {
        FakeSprite *entry = &fake_gbdk.sprites[i];
        if (entry->y == (8u + 2u) * 8u) ++line_sprites;
    }
    assert(line_sprites == 10);
    assert(fake_gbdk.window_tiles[0][1] == font('6'));
    assert(fake_gbdk.window_tiles[0][8] == font('9'));
    assert(fake_gbdk.window_tiles[0][17] == font('3'));
    assert(fake_gbdk.window_tiles[0][19] == ART_HUD_ALERT);
    assert(fake_gbdk.window_attributes[0][19] == ART_P_COPPER);
    assert(fake_gbdk.window_tiles[1][8] == font('9'));
    assert(fake_gbdk.window_tiles[1][19] == ART_HUD_ALERT);

    mine_sim.lift.hp = 0;
    mine_sim.carts[0].tier = 3;
    mine_sim.enemies[0].phase = MINE_THREAT_DESTROYED;
    mine_sim.enemies[1].x = 3;
    mine_sim.enemies[2].x = 4;
    mine_sim.machines[0].x = 15;
    mine_sim.machines[1].x = 16;
    mine_sim.machines[2].x = 17;
    render_frame();
    assert(find_sprite(8, 8, ART_S_CART_LOAD_HIGH));
    assert(find_sprite(2, 8, ART_S_ENEMY_HIT));
    assert(find_sprite(15, 8, ART_S_DRILL_L1));
    assert(find_sprite(16, 8, ART_S_ARC_L));
    assert(find_sprite(17, 8, ART_S_TURRET_FIRE_L));
}

int main(void)
{
    viewport();
    overlays();
    site_updates();
    freight_and_threats();
    puts("render: ring, HUD, menu, construction and sprite budgets passed");
    return 0;
}
