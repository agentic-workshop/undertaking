#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "fake_gbdk.h"
#include "gb/gb.h"
#include "hal.h"
#include "zoom_assets.h"
#include "zoom_objects.h"
#include "zoom_projection.h"

static void check_visible_cells(uint8_t cells, uint8_t field_tiles)
{
    for (unsigned origin = 0; origin <= (unsigned)cells * ZOOM_CELL_TILES - field_tiles; ++origin) {
        for (unsigned cell = 0; cell < cells; ++cell) {
            int start_px = (int)cell * ZOOM_CELL_PIXELS - (int)origin * ZOOM_TILE_PIXELS;
            int end_px = start_px + ZOOM_CELL_PIXELS;
            assert(zoom_cell_on_axis(cell, origin, field_tiles) ==
                   (start_px < field_tiles * ZOOM_TILE_PIXELS && end_px > 0));
        }
    }
}

static void strips(void)
{
    const ZoomCamera start = { 20, 29 };
    for (int8_t dy = -16; dy <= 16; ++dy) {
        for (int8_t dx = -20; dx <= 20; ++dx) {
            const ZoomCamera next = { start.x + dx, start.y + dy };
            assert(zoom_is_small_pan(&start, &next) ==
                   (dx >= -3 && dx <= 3 && dy >= -3 && dy <= 3));
            uint16_t cells = 0;
            for (uint8_t row = 0; row < ZOOM_FIELD_ROWS; ++row) {
                ZoomSpan entering;
                zoom_entering_span(&start, &next, row, &entering);
                assert(entering.first + entering.count <= ZOOM_FIELD_COLS);
                for (uint8_t col = 0; col < ZOOM_FIELD_COLS; ++col) {
                    uint8_t wx = next.x + col, wy = next.y + row;
                    uint8_t shared = wx >= start.x && wx < start.x + ZOOM_FIELD_COLS &&
                                     wy >= start.y && wy < start.y + ZOOM_FIELD_ROWS;
                    uint8_t written = col >= entering.first && col < entering.first + entering.count;
                    assert(shared != written);
                    cells += written;
                }
            }
            if (dx == 3 && dy == 3) assert(cells == 99);
        }
    }
}

static void stamps(void)
{
    const PanelBounds panel = { 5, 5, 10, 6 }, no_width = { 5, 5, 0, 6 }, no_height = { 5, 5, 10, 0 };
    const ZoomObjectPiece pieces[] = { {0, 0, 9, 1}, {8, 8, 10, 2} };
    ZoomObjectBudget budget = { 0, {0} };
    ZoomObjectPosition position;
    ZoomObjectStamp stamp = { 0, 0, pieces, 2 };
    ZoomObject oam[ZOOM_OAM_CAPACITY];
    const uint8_t outside_panel[][2] = { {32, 40}, {120, 40}, {40, 32}, {40, 88} };

    assert(!zoom_object_reserve(&budget, NULL, -8, 0, &position));
    assert(!zoom_object_reserve(&budget, NULL, 160, 0, &position));
    assert(!zoom_object_reserve(&budget, NULL, 0, -8, &position));
    assert(!zoom_object_reserve(&budget, NULL, 0, 121, &position));
    assert(!zoom_object_reserve(&budget, &panel, 39, 39, &position));
    assert(zoom_object_reserve(&budget, &no_width, 41, 41, &position));
    assert(zoom_object_reserve(&budget, &no_height, 41, 41, &position));
    for (uint8_t i = 0; i < sizeof outside_panel / sizeof outside_panel[0]; ++i) {
        const uint8_t *one = outside_panel[i];
        assert(zoom_object_reserve(&budget, &panel, one[0], one[1], &position));
    }
    assert(zoom_object_reserve(&budget, NULL, -7, -7, &position));
    assert(position.x == 1 && position.y == 9 && budget.scanline[0] == 1 && budget.scanline[1] == 0);
    assert(zoom_object_reserve(&budget, NULL, 159, 120, &position));
    assert(position.x == 167 && position.y == 136 && budget.scanline[127] == 1);

    memset(&budget, 0, sizeof budget);
    for (uint8_t i = 0; i < ZOOM_OAM_LINE_LIMIT; ++i)
        assert(zoom_object_reserve(&budget, NULL, i * 8, 8, &position));
    assert(!zoom_object_reserve(&budget, NULL, 80, 8, &position));
    assert(!zoom_object_stamp(&budget, NULL, &stamp, oam));
    assert(budget.count == ZOOM_OAM_LINE_LIMIT && budget.scanline[0] == 0);
    for (uint8_t i = 0; i < 30; ++i)
        assert(zoom_object_reserve(&budget, NULL, i % 10 * 8, 32 + i / 10 * 8, &position));
    assert(budget.count == ZOOM_OAM_CAPACITY);
    assert(!zoom_object_reserve(&budget, NULL, 0, 110, &position));

    memset(&budget, 0, sizeof budget);
    stamp.x = -135;
    assert(!zoom_object_stamp(&budget, NULL, &stamp, oam));
    stamp.x = 288;
    assert(!zoom_object_stamp(&budget, NULL, &stamp, oam));
    stamp.x = 0;
    stamp.y = -135;
    assert(!zoom_object_stamp(&budget, NULL, &stamp, oam));
    stamp.y = 249;
    assert(!zoom_object_stamp(&budget, NULL, &stamp, oam));
    stamp.x = -8;
    stamp.y = 0;
    assert(zoom_object_stamp(&budget, NULL, &stamp, oam) == 1u);
    assert(oam[0].x == 8 && oam[0].y == 24 && oam[0].tile == 10 && oam[0].attr == 2);
}

static void pattern_banks(void)
{
    const uint8_t sentinel[16] = {
        0x39, 0x39, 0x39, 0x39, 0x39, 0x39, 0x39, 0x39,
        0x39, 0x39, 0x39, 0x39, 0x39, 0x39, 0x39, 0x39
    };

    fake_gbdk_reset();
    hal_boot();
    for (uint16_t pattern = 0; pattern <= ZOOM_PATTERN_COUNT; ++pattern) {
        memcpy(fake_gbdk.bg_data[3], sentinel, sizeof sentinel);
        memcpy(fake_gbdk.bg_data_bank_1[4], sentinel, sizeof sentinel);
        memcpy(fake_gbdk.obj_data_bank_1[5], sentinel, sizeof sentinel);
        VBK_REG = 1;
        zoom_upload_bg_pattern(pattern, 3, 0);
        zoom_upload_bg_pattern(pattern, 4, 1);
        zoom_upload_obj_pattern(pattern, 5);
        assert(VBK_REG == 1);
        assert(!memcmp(fake_gbdk.bg_data[3], fake_gbdk.bg_data_bank_1[4], sizeof sentinel));
        assert(!memcmp(fake_gbdk.bg_data[3], fake_gbdk.obj_data_bank_1[5], sizeof sentinel));
        assert((!memcmp(fake_gbdk.bg_data[3], sentinel, sizeof sentinel)) == (pattern == ZOOM_PATTERN_COUNT));
    }
}

static void surface_variants(void)
{
    uint16_t night_changes = 0;
    uint16_t relief_changes = 0;

    for (uint8_t stage = 0; stage < 3; ++stage) {
        for (uint8_t y = 0; y < 15; ++y) {
            for (uint8_t x = 0; x < 60; ++x) {
                ZoomTile default_day = zoom_surface_tile(stage, x, y, 0, 0);
                ZoomTile default_night = zoom_surface_tile(stage, x, y, 0, 1);
                ZoomTile developed_day = zoom_surface_tile(stage, x, y, 8, 0);
                assert((default_day & ZOOM_TILE_PATTERN_MASK) < ZOOM_PATTERN_COUNT);
                assert((default_night & ZOOM_TILE_PATTERN_MASK) < ZOOM_PATTERN_COUNT);
                assert((developed_day & ZOOM_TILE_PATTERN_MASK) < ZOOM_PATTERN_COUNT);
                if (default_day != default_night) ++night_changes;
                if (default_day != developed_day) ++relief_changes;
            }
        }
    }
    assert(night_changes && relief_changes);
    assert(zoom_surface_tile(3, 0, 0, 0, 1) == 0x3000u);
    assert(zoom_surface_tile(0, 60, 0, 0, 1) == 0x3000u);
    assert(zoom_surface_tile(0, 0, 15, 0, 1) == 0x3000u);
}

int main(void)
{
    check_visible_cells(WORLD_W, ZOOM_FIELD_COLS);
    check_visible_cells(WORLD_H, ZOOM_FIELD_ROWS);
    strips();
    stamps();
    pattern_banks();
    surface_variants();
    return 0;
}
