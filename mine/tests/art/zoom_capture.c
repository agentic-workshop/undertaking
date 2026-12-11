#ifdef MINE_BANKED_ROM
/* Native art fixture driven by a single Right press between settled scenes. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "zoom_assets.h"

enum { SCREEN_COLUMNS = 20, FIELD_ROWS = 16, SCENE_COUNT = 9, SCENE_BG_SLOTS = 244 };
volatile uint8_t zoom_capture_case, zoom_capture_done, zoom_capture_bg;
static uint16_t scene_patterns[SCENE_BG_SLOTS];
static uint8_t scene_bg_count, scene_oam_count, scene_lines[128];

void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    VBK_REG = bank;
    set_bkg_data(first, count, data);
    VBK_REG = 0;
}

void hal_zoom_obj_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    VBK_REG = bank;
    set_sprite_data(first, count, data);
    VBK_REG = 0;
}

static uint8_t palette_attrs(ZoomTile packed)
{
    return ((packed >> ZOOM_TILE_PALETTE_SHIFT) & 7u) |
           (packed & ZOOM_TILE_FLIP_X ? 0x20u : 0u) |
           (packed & ZOOM_TILE_FLIP_Y ? 0x40u : 0u);
}

static uint8_t background_slot(ZoomTile packed)
{
    uint16_t pattern = packed & ZOOM_TILE_PATTERN_MASK;
    uint8_t slot;
    for (slot = 0u; slot < scene_bg_count; ++slot)
        if (scene_patterns[slot] == pattern) return slot;
    if (scene_bg_count == SCENE_BG_SLOTS) return 0u;
    scene_patterns[slot] = pattern;
    zoom_upload_bg_pattern(pattern, slot, 0u);
    ++scene_bg_count;
    return slot;
}

static void stamp_obj(uint8_t role, int16_t x, int16_t y, uint8_t compact)
{
    const ZoomObjRole *stamp = &zoom_obj_stamps[role];
    uint8_t p;
    if (compact && stamp->compact != ZOOM_OBJ_NO_ROLE) stamp = &zoom_obj_stamps[stamp->compact];
    for (p = 0u; p < stamp->count && scene_oam_count < 40u; ++p) {
        const ZoomObjPiece *piece = &zoom_obj_pieces[stamp->first + p];
        int16_t px = x + piece->x, py = y + piece->y;
        uint8_t line, eligible = 1u;
        if (px <= -8 || px >= 160 || py <= -8 || py > 120) continue;
        line = py < 0 ? 0u : (uint8_t)py;
        for (; line < py + 8; ++line) {
            if (scene_lines[line] == 10u) eligible = 0u;
        }
        if (!eligible) continue;
        line = py < 0 ? 0u : (uint8_t)py;
        for (; line < py + 8; ++line) ++scene_lines[line];
        zoom_upload_obj_pattern(piece->packed & ZOOM_TILE_PATTERN_MASK, scene_oam_count);
        set_sprite_tile(scene_oam_count, scene_oam_count);
        set_sprite_prop(scene_oam_count, 8u | palette_attrs(piece->packed));
        move_sprite(scene_oam_count++, px + 8, py + 16);
    }
}

static void rgb_fixture(uint8_t frame)
{
    static const uint16_t skies[4][4] = {
        { RGB(14,23,29), RGB(4,5,6), RGB(13,16,16), RGB(31,27,18) },
        { RGB(15,11,21), RGB(4,4,7), RGB(14,10,14), RGB(31,24,15) },
        { RGB(3,5,12), RGB(2,3,5), RGB(7,9,14), RGB(28,23,14) },
        { RGB(17,16,25), RGB(4,5,7), RGB(12,12,17), RGB(31,25,18) }
    };
    static const uint16_t celestial[4] = { 0x0000u, 0x437fu, 0x7f98u, 0x3948u };
    SWITCH_ROM(1);
    set_bkg_palette(0u, ART_BG_PALETTE_COUNT, mine_bg_palettes);
    set_sprite_palette(0u, ART_OBJ_PALETTE_COUNT, mine_obj_palettes);
    if (frame < 4u) set_bkg_palette(ART_P_VIOLET, 1u, skies[frame]);
    set_sprite_palette(7u, 1u, celestial);
    SWITCH_ROM(7);
}

static void write_glyph_pair(uint8_t tile, uint8_t first, uint8_t second, const uint8_t *frame)
{
    uint8_t glyphs[16] = { 0 };
    uint8_t line;
    if (frame) memcpy(glyphs, frame, sizeof glyphs);
    for (line = 0u; line < ART_PANEL_FONT_ROWS; ++line) {
        uint8_t bits = (mine_panel_font[first][line] << 4u) | mine_panel_font[second][line];
        glyphs[2u * line + 2u] |= bits;
        glyphs[2u * line + 3u] |= bits;
    }
    hal_zoom_bg_pattern(1u, tile, 1u, glyphs);
}

static void paint_hud(void)
{
    static const char values[8][7] = {
        "  400 ", "   28 ", "    6 ", "    3 ",
        "  2/2 ", "   96 ", "   40 ", " 8/24 "
    };
    uint8_t tiles[20], attrs[20], row, column;
    SWITCH_ROM(1);
    hal_zoom_bg_pattern(1u, 160u, ART_HUD_ICON_COUNT, mine_hud_icons);
    hal_zoom_bg_pattern(1u, 168u, 1u, &mine_bg_tiles[(uint16_t)ART_HUD_FILL * 16u]);
    memset(attrs, 8u | ART_P_HUD, sizeof attrs);
    for (row = 0; row < 2u; ++row) {
        for (column = 0; column < 20u; ++column) {
            uint8_t part = column % 5u;
            uint8_t meter = 4u * row + column / 5u;
            if (part < 2u) {
                tiles[column] = part ? 168u : 160u + meter;
            } else {
                const char *pair = &values[meter][(part - 2u) * 2u];
                uint8_t plate = part == 4u ? ART_HUD_EDGE : ART_HUD_FILL;
                tiles[column] = 232u + meter * 3u + part - 2u;
                write_glyph_pair(tiles[column], pair[0] - ' ', pair[1] - ' ',
                                 &mine_bg_tiles[(uint16_t)plate * 16u]);
            }
        }
        VBK_REG = 0u;
        set_bkg_tiles(0u, 16u + row, 20u, 1u, tiles);
        VBK_REG = 1u;
        set_bkg_tiles(0u, 16u + row, 20u, 1u, attrs);
    }
    VBK_REG = 0u;
    SWITCH_ROM(7);
}

static void paint_panel(void)
{
    static const char *const labels[] = { "MINE OFFICE", "> 1x Overview", "  Surface", "  B Back" };
    uint8_t tiles[14], attrs[14], y, x;
    SWITCH_ROM(1);
    hal_zoom_bg_pattern(1u, 174u, ART_PANEL_FRAME_COUNT, mine_panel_tiles);
    for (y = 0; y < 6u; ++y) {
        uint8_t edge = y == 0u || y == 5u;
        const char *text = NULL;
        if (!edge) text = labels[y - 1u];
        for (x = 0u; x < 14u; ++x) {
            uint8_t col_edge = x == 0u || x == 13u;
            tiles[x] = 174u + (col_edge ? (edge ? ART_PANEL_CORNER : ART_PANEL_VERTICAL) :
                                       (edge ? ART_PANEL_HORIZONTAL : ART_PANEL_EMPTY));
            attrs[x] = 8u | (x == 13u ? 0x20u : 0u) | (y == 5u ? 0x40u : 0u);
            if (text && !col_edge && *text) {
                uint8_t first = *text++ - ' ';
                uint8_t second = *text ? *text++ - ' ' : 0u;
                tiles[x] = 180u + (y - 1u) * 12u + x;
                write_glyph_pair(tiles[x], first, second, NULL);
            }
        }
        VBK_REG = 0u;
        set_bkg_tiles(3u, 1u + y, 14u, 1u, tiles);
        VBK_REG = 1u;
        set_bkg_tiles(3u, 1u + y, 14u, 1u, attrs);
    }
    VBK_REG = 0u;
    SWITCH_ROM(7);
}

static ZoomTile gallery_tile(uint8_t scene, uint8_t tx, uint8_t ty)
{
    static const uint8_t rocks[] = { ZOOM_BG_SHALE_A, ZOOM_BG_SHALE_B, ZOOM_BG_SHALE_C, ZOOM_BG_SHALE_D };
    static const uint8_t ore[] = { ZOOM_BG_IRONSTONE_A, ZOOM_BG_COPPER_B, ZOOM_BG_CLEAVABLE_COPPER,
                                  ZOOM_BG_VIOLET_ORE, ZOOM_BG_FOXFIRE, ZOOM_BG_FOXFIRE_GLINT };
    uint8_t x = tx / 3u, y = ty / 3u, role = rocks[(x + 3u * y) & 3u];
    uint8_t material = scene == 4u ? ART_P_SLATE : ART_P_VIOLET;
    if (y == 1u) role = ZOOM_BG_BEDDING_A + (x & 3u);
    if (y == 2u && x > 0u && x < 8u)
        role = x & 1u ? ZOOM_BG_GALLERY_LAMP : ZOOM_BG_GALLERY_ROOF_LIT;
    if (y == 3u && x > 0u && x < 8u) {
        role = x >= 6u ? ZOOM_BG_RAIL_FAST_LIT : ZOOM_BG_RAIL_LIT;
        if (x == 1u) role = scene == 4u ? ZOOM_BG_PLANT_DRILL_TRACK_BASIC : ZOOM_BG_PLANT_TURRET_TRACK_BASIC;
        if (x == 3u) role = scene == 4u ? ZOOM_BG_PLANT_BOILER_TRACK_BASIC : ZOOM_BG_RAIL_LIT;
        if (x == 7u) role = scene == 4u ? ZOOM_BG_PLANT_HEAVY_DRILL_TRACK_FAST : ZOOM_BG_PLANT_ARC_CAPACITOR_TRACK_FAST;
    }
    if (y == 4u && x >= 1u && x <= 6u) {
        role = ore[x - 1u];
        material = x == 1u ? ART_P_BRASS : x <= 3u ? ART_P_COPPER : ART_P_VIOLET;
    }
    if (x == 4u && y > 0u && y < 6u)
        role = y < 4u ? ZOOM_BG_SHAFT_CABLE_A : y == 5u ? ZOOM_BG_SHAFT_BASE : ZOOM_BG_SHAFT_B;
    if (scene == 8u && y >= 5u) role = ZOOM_BG_BEDROCK;
    ZoomTile tile = zoom_bg_cells[role][(ty % 3u) * 3u + (tx % 3u)];
    return ((tile >> ZOOM_TILE_PALETTE_SHIFT) & 7u) ? tile : tile | ((uint16_t)material << ZOOM_TILE_PALETTE_SHIFT);
}

static void draw_scene(uint8_t scene)
{
    static const uint8_t origin_x[] = { 22u, 9u, 31u, 15u, 2u, 3u, 6u, 6u, 7u };
    static const uint8_t origin_y[] = { 0u, 0u, 1u, 0u, 2u, 3u, 1u, 1u, 5u };
    static const uint8_t stage[] = { 0u, 1u, 2u, 2u };
    uint8_t cx = origin_x[scene], cy = origin_y[scene], row, column;
    int16_t shift_x = -8 * (int16_t)cx, shift_y = -8 * (int16_t)cy;
    DISPLAY_OFF;
    scene_bg_count = scene_oam_count = 0u;
    memset(scene_lines, 0, sizeof scene_lines);
    for (row = 0u; row < 40u; ++row) move_sprite(row, 0u, 0u);
    rgb_fixture(scene);
    for (row = 0u; row < FIELD_ROWS; ++row) {
        uint8_t tiles[20], attrs[20];
        ZoomTile surface[20];
        uint8_t world_y = cy + row;
        if (scene < 4u && world_y < 15u)
            zoom_surface_span(stage[scene], cx, world_y, cy / 2u, scene == 2u, 20u, surface);
        for (column = 0u; column < SCREEN_COLUMNS; ++column) {
            uint8_t world_x = cx + column;
            ZoomTile tile = scene >= 4u ? gallery_tile(scene, world_x, world_y) :
                world_y >= 15u ? zoom_bg_cells[ZOOM_BG_LOAM_A][(world_y % 3u) * 3u + world_x % 3u] :
                world_y >= 12u && world_x / 3u == 10u ?
                    zoom_bg_cells[ZOOM_BG_SHAFT_HEAD_CABLE][(world_y % 3u) * 3u + world_x % 3u] :
                    surface[column];
            tiles[column] = background_slot(tile);
            attrs[column] = palette_attrs(tile);
        }
        VBK_REG = 0u;
        set_bkg_tiles(0u, row, 20u, 1u, tiles);
        VBK_REG = 1u;
        set_bkg_tiles(0u, row, 20u, 1u, attrs);
    }
    VBK_REG = 0u;
    paint_hud();
    if (scene == 7u) paint_panel();
    if (scene < 4u) {
        stamp_obj(ZOOM_OBJ_RETICLE, 24 * (scene == 2u ? 15 : scene == 1u ? 6 : 10) + shift_x, 96 + shift_y, 0u);
        stamp_obj(scene == 0u || scene == 3u ? ZOOM_OBJ_SKY_SUN : ZOOM_OBJ_SKY_MOON,
                  8 * cx + 54 + shift_x, 24 + shift_y, 0u);
        stamp_obj(ZOOM_OBJ_SMOKE_PLUME_1, 8 * cx + 36 + shift_x, 30 + shift_y, 0u);
        if (scene == 2u) {
            stamp_obj(ZOOM_OBJ_CRANE_G2, 360 + shift_x, 96 + shift_y, 0u);
            stamp_obj(ZOOM_OBJ_TRUCK_G3, 384 + shift_x, 96 + shift_y, 0u);
        }
    } else {
        stamp_obj(ZOOM_OBJ_RETICLE, 96 + shift_x, 72 + shift_y, 0u);
        stamp_obj(ZOOM_OBJ_CART_G2, 48 + shift_x, 72 + shift_y, scene != 4u);
        stamp_obj(ZOOM_OBJ_CAGE_ARMOURED_G3, 96 + shift_x, 72 + shift_y, scene != 4u);
        if (scene == 4u || scene == 8u) {
            stamp_obj(ZOOM_OBJ_WORKER_1, 120 + shift_x, 72 + shift_y, 1u);
        } else {
            stamp_obj(ZOOM_OBJ_FUNGUS_0, 48 + shift_x + 8, 72 + shift_y, 1u);
            stamp_obj(ZOOM_OBJ_VINE_1, 96 + shift_x - 9, 72 + shift_y, 1u);
            stamp_obj(ZOOM_OBJ_OOZE_1, 120 + shift_x, 72 + shift_y, 1u);
            stamp_obj(ZOOM_OBJ_PLANT_ARC_RAISED, 144 + shift_x, 72 + shift_y, scene != 5u);
            stamp_obj(ZOOM_OBJ_ARC_SPARK_0, 120 + shift_x + 4, 65 + shift_y, 1u);
            stamp_obj(ZOOM_OBJ_SHOT_0, 48 + shift_x - 8, 67 + shift_y, 1u);
        }
    }
    zoom_capture_bg = scene_bg_count;
    DISPLAY_ON;
}

void main(void)
{
    uint8_t pressed = 0u;
    DISPLAY_OFF;
    LCDC_REG = 0x03u;
    zoom_capture_case = 0u;
    SWITCH_ROM(7);
    draw_scene(0u);
    zoom_capture_done = 1u;
    while (1) {
        uint8_t next;
        wait_vbl_done();
        next = joypad() & J_RIGHT;
        if (next && !pressed && zoom_capture_case + 1u < SCENE_COUNT) {
            ++zoom_capture_case;
            draw_scene(zoom_capture_case);
            ++zoom_capture_done;
        }
        pressed = next;
    }
}

#else
/* Verify the compiled art against the editable sources in zoom_export.py. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hal.h"
#include "zoom_assets.h"

enum { PATTERN_BYTES = 16, CAPTURE_SLOT = 23 };
static uint8_t capture[PATTERN_BYTES];
static uint8_t uploads;

static void take_pattern(uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(first == CAPTURE_SLOT && count == 1u);
    assert(!uploads);
    memcpy(capture, data, PATTERN_BYTES);
    ++uploads;
}

void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(bank == 0u || bank == 1u);
    take_pattern(first, count, data);
}

void hal_zoom_obj_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(bank == 1u);
    take_pattern(first, count, data);
}

static void dump_patterns(void)
{
    uint16_t pattern;
    for (pattern = 0; pattern < ZOOM_PATTERN_COUNT; ++pattern) {
        uint8_t saved[PATTERN_BYTES];
        uploads = 0u;
        zoom_upload_bg_pattern(pattern, CAPTURE_SLOT, pattern & 1u);
        assert(uploads == 1u);
        memcpy(saved, capture, PATTERN_BYTES);
        uploads = 0u;
        zoom_upload_obj_pattern(pattern, CAPTURE_SLOT);
        assert(uploads == 1u);
        assert(memcmp(saved, capture, PATTERN_BYTES) == 0);
        if (fwrite(capture, 1u, PATTERN_BYTES, stdout) != PATTERN_BYTES) exit(EXIT_FAILURE);
    }
}

static void dump_surface(void)
{
    uint8_t stage, ty, tx, relief, night, first;
    for (stage = 0; stage < 3u; ++stage) {
        for (ty = 0; ty < 15u; ++ty) {
            ZoomTile spans[8][2][20];
            for (first = 0; first < 60u; first += 20u) {
                for (relief = 0; relief <= ty / 2u; ++relief) {
                    for (night = 0; night < 2u; ++night) {
                        zoom_surface_span(stage, first, ty, relief, night, 20u, spans[relief][night]);
                    }
                }
                for (tx = 0; tx < 20u; ++tx) {
                    for (relief = 0; relief <= ty / 2u; ++relief) {
                        for (night = 0; night < 2u; ++night) {
                            ZoomTile tile = zoom_surface_tile(stage, first + tx, ty, relief, night);
                            assert(tile == spans[relief][night][tx]);
                            assert((tile & ZOOM_TILE_PATTERN_MASK) < ZOOM_PATTERN_COUNT);
                            if (putchar(tile & 0xffu) == EOF || putchar(tile >> 8u) == EOF) exit(EXIT_FAILURE);
                        }
                    }
                }
            }
        }
    }
    assert(zoom_surface_tile(3u, 0u, 0u, 0u, 0u) == (6u << ZOOM_TILE_PALETTE_SHIFT));
    assert(zoom_surface_tile(0u, 60u, 0u, 0u, 0u) == (6u << ZOOM_TILE_PALETTE_SHIFT));
    assert(zoom_surface_tile(0u, 0u, 15u, 0u, 0u) == (6u << ZOOM_TILE_PALETTE_SHIFT));
}

int main(int argc, char *argv[])
{
    if (argc != 2) return EXIT_FAILURE;
    if (strcmp(argv[1], "patterns") == 0) {
        dump_patterns();
    } else if (strcmp(argv[1], "surface") == 0) {
        dump_surface();
    } else {
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}

#endif
