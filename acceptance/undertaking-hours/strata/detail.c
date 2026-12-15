#include "zoom_assets.h"

/* Reuse the engine's ring-buffer and VBlank test harness. Its original atlas
 * limit describes the standalone cartridge, so use the Hours exporter limit. */
#undef ZOOM_PATTERN_COUNT
#define ZOOM_PATTERN_COUNT 2016u
#define main base_zoom_probe
#include "../../../mine/tests/probes/zoom_render.c"
#undef main

#include "hours/machinery.h"
#include "hours/stone.h"

volatile uint8_t mine_view_pending;

uint8_t world_shaft_bottom(void) { return 0u; }
uint8_t ui_menu_rows(void) { return 0u; }
void campaign_actors(ZoomMapRoles *row) { (void)row; }
void hours_machine_detail(ZoomMapRoles *row) { (void)row; }
uint8_t hours_machine_detail_rows(uint8_t first_y) { (void)first_y; return 0u; }
void hours_machine_patterns(uint8_t tile, uint8_t attr, uint8_t sub_y, ZoomTile *patterns)
{
    (void)tile;
    (void)attr;
    (void)sub_y;
    (void)patterns;
}

static const struct {
    uint8_t x, y, role, attr;
} samples[] = {
    {8u, 48u, HOURS_STONE_WATER, ART_P_IRON},
    {9u, 49u, HOURS_STONE_COPPER, ART_P_COPPER | FLIP_X},
    {11u, 50u, HOURS_STONE_FOXFIRE, ART_P_VIOLET},
    {12u, 48u, HOURS_STONE_COAL, ART_P_SLATE},
    {13u, 49u, HOURS_STONE_HARD, ART_P_IRON},
    {12u, 50u, HOURS_STONE_CAVERN, ART_P_SHALE},
};

static void present_hours(const ZoomMapRequest *request)
{
    uint8_t original[sizeof samples / sizeof samples[0]];
    unsigned i;
    /* Resolve only the expected image after the update. The renderer always
     * receives the unanimated base roles from render_zoom_roles. */
    for (i = 0; i < sizeof samples / sizeof samples[0]; ++i) {
        uint8_t *tile = &roles[samples[i].y][samples[i].x];
        original[i] = *tile;
        *tile = hours_stone_tile(*tile, request->foxfire);
    }
    present(request, &no_panel);
    for (i = 0; i < sizeof samples / sizeof samples[0]; ++i)
        roles[samples[i].y][samples[i].x] = original[i];
}

static void grab(const char *path)
{
    FILE *file = fopen(path, "wb");
    assert(file);
    fputs("P6\n160 128\n255\n", file);
    for (unsigned py = 0; py < 128; ++py) {
        for (unsigned px = 0; px < 160; ++px) {
            const MapTile *map = screen_tile(px / 8, py / 8);
            const uint8_t *tile = bg_patterns[!!(map->attr & VRAM_BANK)][map->id];
            uint8_t x = (px & 7u) ^ (map->attr & FLIP_X ? 7u : 0u);
            uint8_t y = (py & 7u) ^ (map->attr & FLIP_Y ? 7u : 0u);
            uint8_t bit = 128u >> x;
            uint8_t ink = !!(tile[y * 2u] & bit) + 2u * !!(tile[y * 2u + 1u] & bit);
            uint16_t color = mine_bg_palettes[(map->attr & 7u) * 4u + ink];
            for (unsigned shift = 0; shift < 15; shift += 5) {
                uint8_t channel = (color >> shift) & 31u;
                fputc((channel << 3u) | (channel >> 2u), file);
            }
        }
    }
    assert(fclose(file) == 0);
}

int main(int argc, char **argv)
{
    static const uint8_t changes[] = {1u, 2u, 1u, 1u, 1u, 2u, 1u, 1u};
    ZoomMapRequest request = {.x=22u, .y=141u, .session=1u};
    for (uint8_t y = 0; y < WORLD_H; ++y) {
        for (uint8_t x = 0; x < WORLD_W; ++x) {
            uint8_t rock = ART_ROCK_A + ((x * 5u + y * 3u) & 3u);
            set_role(x, y, x == SHAFT_X ? ART_SHAFT_A + (y & 1u) : rock,
                     x == SHAFT_X ? ART_P_BRASS : ART_P_SHALE + (y >> 5u));
        }
    }
    for (unsigned i = 0; i < sizeof samples / sizeof samples[0]; ++i)
        set_role(samples[i].x, samples[i].y, samples[i].role, samples[i].attr);
    set_role(13u, 50u, HOURS_STONE_CAVERN, ART_P_SHALE | FLIP_X);
    set_role(12u, 51u, ART_GALLERY_FLOOR, ART_P_SHALE);
    set_role(13u, 51u, ART_GALLERY_FLOOR, ART_P_SHALE);
    zoom_map_invalidate(role_cache);
    rebuild(&request);
    if (argc == 3) grab(argv[1]);

    for (uint8_t i = 0; i < sizeof changes; ++i) {
        request.foxfire = (i + 1u) & 7u;
        assert(update(&request, &no_panel) == ZOOM_MAP_READY);
        assert(ring_writes() == 0u && overlap_count == changes[i]);
        present_hours(&request);
        if (argc == 3 && request.foxfire == 6u) grab(argv[2]);
    }

    /* Pan the full viewport away, change phase, then return. Only the
     * intersecting strip is streamed during each in-range camera move. */
    for (unsigned x = 19u; x > 0u; x -= 3u) {
        pan(&request, x, request.y);
        if (x < 3u) break;
    }
    request.foxfire = 6u;
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && !overlap_count);
    present_hours(&request);
    for (uint8_t x = 4u; x <= 22u; x += 3u) {
        ZoomMapRequest before = request;
        request.x = x;
        assert(update(&request, &no_panel) == ZOOM_MAP_READY);
        assert_entering(&before, &request);
        assert(!overlap_count);
        present_hours(&request);
    }

    hide();
    for (unsigned chunk = 0u; chunk < 4u; ++chunk)
        assert(update(&request, &no_panel) == (chunk == 3u ? ZOOM_MAP_READY : ZOOM_MAP_BUILDING));
    present_hours(&request);
    set_role(samples[2].x, samples[2].y, ART_ROCK_A, ART_P_VIOLET);
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && overlap_count <= 9u);
    present_hours(&request);
    request.foxfire = 7u;
    assert(update(&request, &no_panel) == ZOOM_MAP_READY);
    assert(!ring_writes() && !overlap_count);
    present_hours(&request);
    assert(discarded == 1u);
    puts("Detail queued 1 or 2 hardware tiles per phase, panned and rebuilt correctly,");
    puts("and left no foxfire phase writes after the deposit became rock.");
    return 0;
}
