#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "art_assets.h"
#include "book.h"
#include "fake_gbdk.h"
#include "game.h"
#include "gb/gb.h"
#include "hal.h"
#include "hud.h"
#include "render.h"
#include "sim_internal.h"
#include "ui.h"

static uint8_t bg_tile(uint8_t x, uint8_t y)
{
    return fake_gbdk.bg_tiles[y & 31u][x];
}

static void assert_pair(const uint8_t *pattern, char left, char right)
{
    assert(pattern[0] == 0 && pattern[1] == 0);
    for (uint8_t row = 0; row < ART_PANEL_FONT_ROWS; ++row) {
        uint8_t expected = (uint8_t)(mine_panel_font[left - ART_PANEL_FONT_FIRST][row] << 4)
                         | mine_panel_font[right - ART_PANEL_FONT_FIRST][row];
        assert(pattern[(row + 1u) * 2u] == expected);
        assert(pattern[(row + 1u) * 2u + 1u] == expected);
    }
    assert(pattern[14] == 0 && pattern[15] == 0);
}

static void assert_panel_pair(uint8_t column, uint8_t row, char left, char right)
{
    uint8_t slot = (ui.scroll + row) & 31u;
    assert(fake_gbdk.bg_attributes[slot][column] & 0x08u);
    assert_pair(fake_gbdk.bg_data_bank_1[fake_gbdk.bg_tiles[slot][column]], left, right);
}

static void assert_hud_pair(uint8_t column, uint8_t row, char left, char right)
{
    const uint8_t *pattern = fake_gbdk.bg_data_bank_1[fake_gbdk.window_tiles[row][column]];
    const uint8_t *frame = &mine_bg_tiles[16u * (column % 5u == 4u ? ART_HUD_EDGE : ART_HUD_FILL)];
    assert(fake_gbdk.window_attributes[row][column] == (ART_P_HUD | 0x08u));
    assert(memcmp(pattern, frame, 2u) == 0);
    for (uint8_t line = 1u; line <= ART_PANEL_FONT_ROWS; ++line) {
        uint8_t pixels = (uint8_t)(mine_panel_font[left - ART_PANEL_FONT_FIRST][line - 1u] << 4)
                       | mine_panel_font[right - ART_PANEL_FONT_FIRST][line - 1u];
        assert(pattern[line * 2u] == (frame[line * 2u] | pixels));
        assert(pattern[line * 2u + 1u] == (frame[line * 2u + 1u] | pixels));
    }
    assert(memcmp(pattern + 14u, frame + 14u, 2u) == 0);
}

static void assert_hud_value(uint8_t row, uint8_t start, const char *pairs)
{
    for (; *pairs; pairs += 2) assert_hud_pair(start++, row, pairs[0], pairs[1]);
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

static const FakeSprite *find_ambient(uint8_t first_tile)
{
    for (unsigned i = 0; i < 40u; ++i) {
        const FakeSprite *sprite = &fake_gbdk.sprites[i];
        if (sprite->x && sprite->y && (sprite->tile == first_tile || sprite->tile == first_tile + 1u))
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

static void settle_panel(void)
{
    unsigned remaining = 6u;
    while (render_animating()) {
        assert(remaining-- > 0u);
        render_frame();
    }
}

static void pad_frame(uint8_t pressed)
{
    fake_gbdk.pad = pressed;
    game_frame();
}

static void tap_pad(uint8_t button)
{
    pad_frame(button);
    pad_frame(0);
}

static void assert_book_text(uint8_t x, uint8_t y, const char *content)
{
    static const char alphabet[] =
        " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,!?/$+-><'=&";
    for (; *content; ++content, ++x) {
        const char *glyph = strchr(alphabet, *content);
        assert(glyph && x < 18u);
        assert(fake_gbdk.window_tiles[y][x] == BOOK_FONT_FIRST + (glyph - alphabet));
        assert(fake_gbdk.window_attributes[y][x] == 0x80u);
    }
}

static void codex_glyphs_and_freight(void)
{
    static const uint8_t icons[][2] = {
        { ART_ICON_CASH, ART_ICON_ORE }, { ART_ICON_CREW, ART_ICON_THREAT },
        { ART_ICON_POWER, ART_ICON_CLOCK }, { ART_ICON_ARROW, ART_ICON_WORK }
    };
    static const char *const headings[BOOK_PAGE_COUNT][2] = {
        { "TILL", "ORE MINED" }, { "CREW", "THREATS" }, { "STEAM", "FUEL" },
        { "DEPTH", "TRUCK LOAD" }, { "RESERVE", "SPENDABLE CASH" },
        { "CREDIT COVERS", "$48 CREDIT CAP" }, { "RECOVERY", "RECOVERY ROUTE" },
        { "PLACEMENT", "TUNNEL FACE" }, { "FREIGHT", "FREIGHT ROUTE" }
    };
    uint8_t original_tiles[32][32], original_attributes[32][32];
    uint8_t hud_tiles[2][32], hud_attributes[2][32], hud_ink[29][16];
    uint16_t palettes[8][4];
    FakeSprite sprites[40];
    MineUi before;
    SimState paused;

    fake_gbdk_reset();
    game_boot();
    tap_pad(UI_A);
    for (unsigned frame = 0; frame < 1600u && !sim_state()->lift.load; ++frame)
        pad_frame(0);
    assert(sim_state()->lift.load && sim_state()->lift.phase == MINE_FREIGHT_RETURNING);
    paused = *sim_state();
    before = ui;
    memcpy(original_tiles, fake_gbdk.bg_tiles, sizeof original_tiles);
    memcpy(original_attributes, fake_gbdk.bg_attributes, sizeof original_attributes);
    memcpy(hud_tiles, fake_gbdk.window_tiles, sizeof hud_tiles);
    memcpy(hud_attributes, fake_gbdk.window_attributes, sizeof hud_attributes);
    memcpy(hud_ink, &fake_gbdk.bg_data_bank_1[ART_HUD_TEXT_FIRST], sizeof hud_ink);
    memcpy(palettes, fake_gbdk.bg_palettes, sizeof palettes);
    memcpy(sprites, fake_gbdk.sprites, sizeof sprites);
    tap_pad(UI_START);
    tap_pad(UI_UP);
    tap_pad(UI_A);
    assert(ui.mode == MINE_MODE_CODEX && mine_panel_phase == MINE_PANEL_HIDDEN);
    assert(fake_gbdk.window_x == 7u && fake_gbdk.window_y == 0);
    assert(!(LCDC_REG & 0x02u));
    assert(fake_gbdk.window_tiles[0][0] == fake_gbdk.window_tiles[17][19]);
    assert(fake_gbdk.window_attributes[0][0] == 0x81u);
    assert(fake_gbdk.window_attributes[17][19] == 0xe1u);
    assert_book_text(2, 2, "FIELD CODEX");
    assert_book_text(4, 15, "START Resume");
    assert_book_text(2, 16, "< > Page  B Back");
    for (unsigned page = 0; page < BOOK_PAGE_COUNT; ++page) {
        char label[] = "1/9";
        label[0] += page;
        assert(codex_page == page);
        assert_book_text(15, 2, label);
        for (unsigned part = 0; part < 2u; ++part) {
            uint8_t y = 5u + 5u * part;
            uint8_t tile = fake_gbdk.window_tiles[y][2];
            assert_book_text(4, y, headings[page][part]);
            if (page < 4u) {
                uint8_t icon = icons[page][part];
                assert(tile == BOOK_GAUGE_FIRST + page * 2u + part);
                assert(memcmp(fake_gbdk.bg_data[tile], mine_bg_tiles + 16u * icon, 16u) == 0);
            } else {
                assert(tile < BOOK_GAUGE_FIRST && tile != BOOK_FONT_FIRST);
            }
        }
        tap_pad(UI_RIGHT);
    }
    assert(codex_page == BOOK_PAGE_COUNT - 1u);
    assert_book_text(2, 11, "Drill>cart>lift>");
    assert_book_text(2, 14, "Wait for return.");
    tap_pad(UI_LEFT);
    assert_book_text(4, 5, "PLACEMENT");
    for (unsigned frame = 0; frame < 60u; ++frame) pad_frame(0);
    assert(memcmp(sim_state(), &paused, sizeof paused) == 0);

    tap_pad(UI_B);
    settle_panel();
    hal_vsync();
    assert(ui.mode == MINE_MODE_PAUSED && mine_panel_phase == MINE_PANEL_OPEN);
    assert_panel_pair(3, 6, 'S', 'H');
    assert(fake_gbdk.window_y == 128u);
    assert(memcmp(hud_tiles, fake_gbdk.window_tiles, sizeof hud_tiles) == 0);
    tap_pad(UI_A);
    assert(ui.mode == MINE_MODE_CODEX && codex_page == 0u);
    pad_frame(UI_START);
    hal_vsync();
    assert(mine_panel_phase == MINE_PANEL_HIDDEN && !ui_paused());
    assert(fake_gbdk.window_y == 128u && (LCDC_REG & 0x02u));
    assert(memcmp(&ui, &before, sizeof before) == 0);
    assert(memcmp(sim_state(), &paused, sizeof paused) == 0);
    assert(memcmp(original_tiles, fake_gbdk.bg_tiles, sizeof original_tiles) == 0);
    assert(memcmp(original_attributes, fake_gbdk.bg_attributes, sizeof original_attributes) == 0);
    assert(memcmp(hud_tiles, fake_gbdk.window_tiles, sizeof hud_tiles) == 0);
    assert(memcmp(hud_attributes, fake_gbdk.window_attributes, sizeof hud_attributes) == 0);
    assert(memcmp(hud_ink, &fake_gbdk.bg_data_bank_1[ART_HUD_TEXT_FIRST], sizeof hud_ink) == 0);
    assert(memcmp(palettes, fake_gbdk.bg_palettes, sizeof palettes) == 0);
    assert(memcmp(sprites, fake_gbdk.sprites, sizeof sprites) == 0);
    for (unsigned frame = 0; frame < 1600u && !sim_state()->sold; ++frame) pad_frame(0);
    assert(sim_state()->sold);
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
    assert(fake_gbdk.window_y == UI_VIEW_ROWS * 8u);
    for (uint8_t meter = 0; meter < ART_HUD_ICON_COUNT; ++meter) {
        uint8_t row = meter / 4u, x = (meter % 4u) * 5u;
        uint8_t tile = ART_HUD_ICON_FIRST + meter;
        assert(fake_gbdk.window_tiles[row][x] == tile);
        assert(fake_gbdk.window_attributes[row][x] == (ART_P_HUD | 8u));
        assert(memcmp(fake_gbdk.bg_data_bank_1[tile], mine_hud_icons + meter * 16u, 16u) == 0);
    }
}

static void framed_hud_values(void)
{
    SimState ledger = {0};

    begin();
    ledger.cash = UINT16_MAX;
    ledger.extracted = 42781u;
    ledger.crew = 16u;
    ledger.power = 255u;
    ledger.demand = 102u;
    ledger.fuel = 140u;
    ledger.truck_load = SIM_TRUCK_CAPACITY - 1u;
    ledger.debt = 1u;
    hud_draw(&ledger, 61u, 3u);

    assert_hud_value(0, 2, "65535 ");
    assert_hud_value(0, 7, "42781 ");
    assert_hud_value(0, 13, " 16 ");
    assert_hud_value(0, 18, "  3 ");
    assert_hud_value(1, 1, "255/102 ");
    assert_hud_value(1, 8, "140 ");
    assert_hud_value(1, 13, " 61 ");
    assert_hud_value(1, 17, "  7/8 ");
    assert(fake_gbdk.window_tiles[0][1] == ART_HUD_WARNING);
    assert(fake_gbdk.window_tiles[0][16] == ART_HUD_WARNING);
    assert(fake_gbdk.window_attributes[0][1] == ART_P_COPPER);
    assert(fake_gbdk.window_attributes[0][16] == ART_P_COPPER);

    ledger.demand = 4u;
    hud_draw(&ledger, 61u, 3u);
    assert_hud_value(1, 1, "  255/4 ");

    ledger = (SimState){0};
    hud_draw(&ledger, 0, 0);
    assert_hud_value(0, 2, "    0 ");
    assert_hud_value(0, 7, "    0 ");
    assert_hud_value(0, 13, "  0 ");
    assert_hud_value(0, 18, "  0 ");
    assert_hud_value(1, 1, "    0/0 ");
    assert_hud_value(1, 8, "  0 ");
    assert_hud_value(1, 13, "  0 ");
    assert_hud_value(1, 17, "  0/8 ");
    assert(fake_gbdk.window_tiles[0][1] == ART_HUD_FILL);
    assert(fake_gbdk.window_tiles[0][16] == ART_HUD_FILL);
    assert(fake_gbdk.window_attributes[0][1] == ART_P_HUD);
    assert(fake_gbdk.window_attributes[0][16] == ART_P_HUD);
}

static void viewport(void)
{
    unsigned i;
    uint32_t writes;
    uint8_t hud[20];

    begin();
    assert(memcmp(fake_gbdk.bg_data, mine_bg_tiles, sizeof mine_bg_tiles) == 0);
    assert(memcmp(fake_gbdk.bg_data_bank_1, mine_panel_tiles, sizeof mine_panel_tiles) == 0);
    assert(memcmp(fake_gbdk.obj_data, mine_obj_tiles, sizeof mine_obj_tiles) == 0);
    assert(memcmp(fake_gbdk.bg_palettes, mine_bg_palettes, ART_P_VIOLET * 8u) == 0);
    assert(memcmp(fake_gbdk.bg_palettes[ART_P_HUD], &mine_bg_palettes[ART_P_HUD*4u], 8u) == 0);
    assert(memcmp(fake_gbdk.obj_palettes, mine_obj_palettes, sizeof mine_obj_palettes) == 0);
    assert(bg_tile(SHAFT_X, WORLD_SURFACE_Y) == ART_SHAFT_HEAD);
    assert((fake_gbdk.bg_attributes[1][SHAFT_X] & 7u) == ART_P_VIOLET);
    assert(bg_tile(0, WORLD_SURFACE_Y + 1u) == ART_SOIL_A ||
           bg_tile(0, WORLD_SURFACE_Y + 1u) == ART_SOIL_B);
    assert(bg_tile(WORLD_W - 1u, WORLD_SURFACE_Y + 1u) == ART_SOIL_A ||
           bg_tile(WORLD_W - 1u, WORLD_SURFACE_Y + 1u) == ART_SOIL_B);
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
    assert((fake_gbdk.bg_attributes[1][SHAFT_X] & 7u) == ART_P_VIOLET);
    assert(bg_tile(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y) == ART_RAIL_LIT);
}

static void read_ground_sample(uint8_t *sample)
{
    static const uint8_t rows[] = { 5, 6, 10, 11, 12 };
    for (unsigned i = 0; i < sizeof rows; ++i) {
        uint8_t y = rows[i];
        for (uint8_t x = 0; x < 7u; ++x) {
            *sample++ = bg_tile(x, y);
            *sample++ = fake_gbdk.bg_attributes[y & 31u][x];
        }
    }
}

static void seeded_art(void)
{
    uint8_t original[70], current[70];
    begin();
    read_ground_sample(original);
    assert(!find_ambient(ART_S_ROOK0) && !find_ambient(ART_S_BAT0));
    mine_sim.tick = 80u / MINE_FRAMES_PER_TICK;
    render_ambient(80u % MINE_FRAMES_PER_TICK);
    const FakeSprite *rook = find_ambient(ART_S_ROOK0);
    assert(rook);
    uint8_t prior_x = rook->x;
    render_ambient(85u % MINE_FRAMES_PER_TICK);
    rook = find_ambient(ART_S_ROOK0);
    assert(rook && rook->x == prior_x + 5u);
    mine_sim.tick = 180u / MINE_FRAMES_PER_TICK;
    render_ambient(180u % MINE_FRAMES_PER_TICK);
    const FakeSprite *bat = find_ambient(ART_S_BAT0);
    assert(bat && bat->x < (SHAFT_X + 1u) * 8u && bat->y >= WORLD_SURFACE_Y * 8u);
    read_ground_sample(current);
    assert(memcmp(original, current, sizeof original) == 0);

    ui.scroll = WORLD_H - UI_VIEW_ROWS;
    render_frame();
    assert(!find_ambient(ART_S_ROOK0) && !find_ambient(ART_S_BAT0));
    ui.scroll = 0;
    render_frame();
    read_ground_sample(current);
    assert(memcmp(original, current, sizeof original) == 0);

    sim_init(0x1985);
    ui_init();
    render_frame();
    read_ground_sample(current);
    assert(memcmp(original, current, sizeof original) != 0);

    sim_init(0x1984);
    ui_init();
    render_frame();
    read_ground_sample(current);
    assert(memcmp(original, current, sizeof original) == 0);
    assert(!find_ambient(ART_S_ROOK0) && !find_ambient(ART_S_BAT0));
}

static void assert_panel_geometry(uint8_t phase)
{
    const PanelBounds *panel = &mine_panel_bounds[phase];
    assert(mine_panel_phase == phase);
    for (uint8_t y = 0; y < UI_VIEW_ROWS; ++y) {
        uint8_t slot = (ui.scroll + y) & 31u;
        for (uint8_t x = 0; x < WORLD_W; ++x) {
            bool inside = x >= panel->x && x < panel->x + panel->width &&
                          y >= panel->y && y < panel->y + panel->height;
            assert((bool)(fake_gbdk.bg_attributes[slot][x] & 0x80u) == inside);
            if (inside) assert(fake_gbdk.bg_attributes[slot][x] & 0x08u);
        }
    }
    if (phase == MINE_PANEL_HIDDEN) return;
    assert(panel->x * 2u + panel->width == WORLD_W);
    assert(panel->y * 2u + panel->height == 18u);
    assert(bg_tile(panel->x, ui.scroll + panel->y) == ART_PANEL_CORNER);
    assert(bg_tile(panel->x + 1u, ui.scroll + panel->y) == ART_PANEL_HORIZONTAL);
    assert(bg_tile(panel->x + panel->width - 1u, ui.scroll + panel->y) == ART_PANEL_CORNER);
    assert(bg_tile(panel->x, ui.scroll + panel->y + panel->height - 1u) == ART_PANEL_CORNER);
}

static void overlays(void)
{
    unsigned i;
    uint8_t x;
    uint32_t window_writes, bg_writes;
    uint8_t original_tiles[32][32], original_attributes[32][32];
    begin();
    memcpy(original_tiles, fake_gbdk.bg_tiles, sizeof original_tiles);
    memcpy(original_attributes, fake_gbdk.bg_attributes, sizeof original_attributes);
    window_writes = fake_gbdk.window_writes;
    press(UI_A);
    assert_view();
    for (uint8_t phase = MINE_PANEL_SEED; phase < MINE_PANEL_OPEN; ++phase) {
        assert_panel_geometry(phase);
        render_frame();
    }
    assert_panel_geometry(MINE_PANEL_OPEN);
    assert(!render_animating());
    assert(bg_tile(2, 7) == ART_PANEL_FOCUS);
    const char *title = ui_menu_line(0);
    assert_panel_pair(3, 6, title[0], title[1]);
    assert((fake_gbdk.bg_attributes[7][8] & 7u) == ART_P_PANEL);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    bg_writes = fake_gbdk.bg_writes;
    render_frame();
    assert(fake_gbdk.bg_writes == bg_writes);
    press(UI_DOWN);
    assert(bg_tile(2, 8) == ART_PANEL_FOCUS);
    assert((fake_gbdk.bg_attributes[8][8] & 7u) == ART_P_PANEL);
    assert((fake_gbdk.bg_attributes[7][8] & 7u) != ART_P_PANEL);
    press(UI_B);
    assert_view();
    assert_panel_geometry(MINE_PANEL_HIDDEN);
    assert(fake_gbdk.window_writes == window_writes);
    assert(memcmp(original_tiles, fake_gbdk.bg_tiles, sizeof original_tiles) == 0);
    assert(memcmp(original_attributes, fake_gbdk.bg_attributes, sizeof original_attributes) == 0);

    press(UI_SELECT);
    press(UI_A);
    settle_panel();
    assert_view();
    assert_panel_geometry(MINE_PANEL_OPEN);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    press(UI_B);
    press(UI_B);
    assert_view();

    press(UI_START);
    settle_panel();
    assert_view();
    assert_panel_geometry(MINE_PANEL_OPEN);
    title = ui_menu_line(0);
    assert_panel_pair(3, 6, title[0], title[1]);
    press(UI_B);

    for (i = 0; i < WORLD_H; ++i) press(UI_DOWN);
    press(UI_A);
    settle_panel();
    assert_view();
    assert(ui.scroll == WORLD_H - UI_VIEW_ROWS);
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
    settle_panel();
    assert_view();
    assert(ui_menu_rows() == UI_MENU_MAX_ROWS);
    assert(bg_tile(18, ui.scroll + 7u) == ART_PANEL_HANDLE);
    assert(bg_tile(18, ui.scroll + 10u) == ART_PANEL_RAIL);
    assert((bool)find_sprite(ui.x, ui.y, ART_S_CURSOR) ==
           (ui.y - ui.scroll < 5 || ui.y - ui.scroll >= 13));
    for (i = 0; i < 4; ++i) press(UI_DOWN);
    assert(bg_tile(18, ui.scroll + 10u) == ART_PANEL_HANDLE);
    assert(bg_tile(2, ui.scroll + 10u) == ART_PANEL_FOCUS);

    /* A work site behind the box stays selected while other sprites keep
     * their original positions and the selected reticle returns on close. */
    begin();
    ui.x = SHAFT_X;
    ui.y = 8u;
    render_frame();
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
    press(UI_A);
    settle_panel();
    assert(!find_sprite(ui.x, ui.y, ART_S_CURSOR));
    assert(find_sprite(WORLD_TRUCK_X, WORLD_SURFACE_Y, ART_S_TRUCK));
    press(UI_B);
    assert(find_sprite(ui.x, ui.y, ART_S_CURSOR));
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
    mine_sim.carts[0].y = WORLD_FIRST_LEVEL_Y;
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
    mine_sim.machines[2].phase = MINE_DEFENCE_FIRING;
    mine_sim.machines[2].connected = 2;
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
    sprite = find_sprite(5, 8, ART_S_TURRET_RAISED_R);
    assert(sprite && sprite->prop == ART_O_COPPER);
    assert(find_sprite(6, 8, ART_S_DRILL_R0));
    sprite = find_sprite(7, 8, ART_S_TURRET_R);
    assert(sprite && sprite->prop == ART_O_CORAL);
    for (i = 0; i < 40u; ++i) {
        FakeSprite *entry = &fake_gbdk.sprites[i];
        if (entry->y == (8u + 2u) * 8u) ++line_sprites;
    }
    assert(line_sprites == 10);
    assert_hud_value(0, 2, "65535 ");
    assert_hud_value(0, 7, "65535 ");
    assert_hud_value(0, 18, "  3 ");
    assert_hud_value(1, 8, "120 ");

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
    sprite = find_sprite(17, 8, ART_S_TURRET_RAISED_R);
    assert(sprite && sprite->prop == (0x20u | ART_O_COPPER));
}

static void staggered_tunnels(void)
{
    const uint8_t x = SHAFT_X + 1u;
    const uint8_t shallow = WORLD_FIRST_LEVEL_Y;
    const uint8_t deep = shallow + 2u;
    begin();
    assert(world_place(SHAFT_X, shallow, B_SINK, 0u) == P_OK);
    render_frame();
    assert(bg_tile(x, shallow) == ART_ROCK_SOFT);
    assert(bg_tile(x, deep) == ART_ROCK_SOFT);

    assert(world_place(x, deep, B_TUNNEL, 0u) == P_OK);
    render_frame();
    assert(bg_tile(x, shallow) != ART_ROCK_SOFT);
    assert(bg_tile(x, deep - 1u) == ART_GALLERY_BEAM);
    assert(bg_tile(x, deep) == ART_GALLERY_FLOOR);

    assert(world_place(x, deep, B_LAMP, 0u) == P_OK);
    assert(world_place(x, deep, B_RAIL, 0u) == P_OK);
    render_frame();
    assert(bg_tile(x, deep - 1u) == ART_GALLERY_LAMP);
    assert(bg_tile(x, deep) == ART_RAIL_LIT);
    assert(bg_tile(x, deep + 1u) != ART_GALLERY_FLOOR);
}

int main(void)
{
    viewport();
    framed_hud_values();
    seeded_art();
    overlays();
    codex_glyphs_and_freight();
    site_updates();
    staggered_tunnels();
    freight_and_threats();
    puts("render: ring, HUD, menu, construction and sprite budgets passed");
    return 0;
}
