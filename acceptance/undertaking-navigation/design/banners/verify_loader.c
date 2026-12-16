/* Exercise the generated loaders against a model of CGB tile data and map. */
#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "hal.h"
#include "house.h"

void menu_banner_0(uint8_t id, uint8_t half) MINE_BANKED;
void menu_banner_1(uint8_t id, uint8_t half) MINE_BANKED;
void menu_banner_2(uint8_t id, uint8_t half) MINE_BANKED;

enum { COLS = 20, HALF = 10, QUARTER = 5, SOURCE_START = 2, PATTERN = 16, SENTINEL = 0xcd };

HouseVideo house_video;
static uint8_t patterns[256][PATTERN];
static uint8_t tile_map[HALF][COLS], attributes[HALF][COLS];
static uint8_t half_patterns[256][PATTERN], half_attrs[HALF][COLS];
static HousePatch half_patches[24];
static uint16_t palette[32];
static uint8_t allowed_rows, palette_written;

void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    assert(bank == 0 && first + count <= allowed_rows * COLS + 19);
    memcpy(patterns[first], data, count * PATTERN);
}

void hal_window_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                    const uint8_t *attrs)
{
    assert(x == 0 && y < allowed_rows && count == COLS);
    for (uint8_t i = 0; i < count; ++i) {
        assert(tiles[i] == y * COLS + i && attrs[i] >= 1 && attrs[i] <= 7);
        tile_map[y][i] = tiles[i];
        attributes[y][i] = attrs[i];
    }
}

void hal_bg_palettes(uint8_t count, const uint16_t *colors)
{
    assert(count == 8);
    memcpy(palette, colors, sizeof palette);
    assert(palette[0] == 4130 && palette[1] == 10509);
    assert(palette[2] == 10909 && palette[3] == 23455);
    palette_written = 1;
}

static void reset(uint8_t rows)
{
    allowed_rows = rows;
    palette_written = 0;
    memset(patterns, SENTINEL, sizeof patterns);
    memset(tile_map, SENTINEL, sizeof tile_map);
    house_video.count = 24;
}

static void check_patches(uint8_t rows)
{
    assert(house_video.count > 0 && house_video.count < 20);
    for (uint8_t i = 0; i < house_video.count; ++i) {
        const HousePatch *p = house_video.patch + i;
        assert(p->group == 1 || p->group == 2 || p->group == 4);
        assert(p->x < COLS && p->y < rows);
        assert(p->base == p->y * COLS + p->x && p->alt == rows * COLS + i);
        assert(memcmp(patterns[p->base], patterns[p->alt], PATTERN) != 0);
    }
}

int main(void)
{
    void (*const builders[])(uint8_t, uint8_t) = {menu_banner_0, menu_banner_1, menu_banner_2};
    for (uint8_t id = 0; id < 6; ++id) {
        reset(HALF);
        builders[id / 2](id, 1);
        assert(palette_written && tile_map[HALF - 1][COLS - 1] == 199);
        check_patches(HALF);
        memcpy(half_patterns, patterns, sizeof half_patterns);
        memcpy(half_attrs, attributes, sizeof half_attrs);
        memcpy(half_patches, house_video.patch, sizeof half_patches);
        uint8_t half_count = house_video.count;
        reset(QUARTER);
        builders[id / 2](id, 0);
        assert(palette_written && tile_map[QUARTER - 1][COLS - 1] == 99);
        assert(tile_map[QUARTER][0] == SENTINEL && patterns[128][0] == SENTINEL);
        assert(!memcmp(patterns, half_patterns[SOURCE_START * COLS], QUARTER * COLS * PATTERN));
        assert(!memcmp(attributes, half_attrs[SOURCE_START], QUARTER * COLS));
        check_patches(QUARTER);
        uint8_t visible = 0;
        for (uint8_t i = 0; i < half_count; ++i) {
            const HousePatch *original = half_patches + i;
            if (original->y < SOURCE_START || original->y >= SOURCE_START + QUARTER) continue;
            const HousePatch *cropped = house_video.patch + visible++;
            assert(cropped->x == original->x && cropped->y == original->y - SOURCE_START);
            assert(cropped->group == original->group);
            assert(!memcmp(patterns[cropped->alt], half_patterns[original->alt], PATTERN));
        }
        assert(visible == house_video.count);
    }
    return 0;
}
