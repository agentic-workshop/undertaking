#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "art_assets.h"
#include "hours/stone.h"
#include "world_internal.h"
#include "stone_art.h"

static uint8_t vram[128][16];
static unsigned uploads;

void hal_extra_bg(uint8_t first, uint8_t count, const uint8_t *ink)
{
    assert(first >= HOURS_STONE_HARD && first + count <= HOURS_STONE_END);
    memcpy(vram[first], ink, count * sizeof vram[0]);
    uploads += count;
}

/* Engineering is outside this renderer test. Use an unresearched holding. */
uint8_t hours_field_level(uint8_t tech)
{
    (void)tech;
    return 0;
}

static const struct {
    Terrain kind;
    uint8_t role, palette;
} geology[] = {
    {TERRAIN_HARD_ROCK, HOURS_STONE_HARD, ART_P_IRON},
    {TERRAIN_CAVERN, HOURS_STONE_CAVERN, ART_P_SHALE},
    {TERRAIN_ORE_COAL, HOURS_STONE_COAL, ART_P_SLATE},
    {TERRAIN_WATER, HOURS_STONE_WATER, ART_P_IRON},
    {TERRAIN_ORE_CLEAVABLE, HOURS_STONE_COPPER, ART_P_COPPER},
    {TERRAIN_ORE_FOXFIRE, HOURS_STONE_FOXFIRE, ART_P_VIOLET},
};

static void overview_cycle(void)
{
    static const uint8_t expected[3][8] = {
        {0, 0, 1, 1, 2, 2, 1, 1},
        {0, 1, 2, 0, 0, 0, 0, 0},
        {0, 0, 0, 0, 0, 1, 2, 0},
    };
    uint8_t phase, n;
    hours_stone_load(0);
    assert(uploads == 6u);
    for (phase = 1u; phase <= 16u; ++phase) {
        uint8_t step = phase & 7u, before = (phase - 1u) & 7u;
        unsigned changes = 0;
        uploads = 0;
        hours_stone_animate(before, step);
        for (n = 0u; n < 3u; ++n) {
            uint8_t tile = HOURS_STONE_WATER + 3u * n;
            uint8_t art = tile + expected[n][step];
            assert(hours_stone_tile(tile, step) == art);
            assert(!memcmp(vram[tile], stone_ink[art - HOURS_STONE_HARD], 16u));
            changes += expected[n][step] != expected[n][before];
        }
        assert(uploads == changes && uploads <= 2u);
    }
    memset(vram, 0x55, sizeof vram);
    hours_stone_load(6);
    assert(!memcmp(vram[HOURS_STONE_FOXFIRE],
                   stone_ink[HOURS_STONE_FOXFIRE + 2u - HOURS_STONE_HARD], 16u));
    puts("Overview loads all six art roles and updates at most two patterns per phase.");
}

static void draw_row(uint8_t y, uint8_t *tiles, uint8_t *attrs)
{
    uint8_t x;
    memset(tiles, ART_ROCK_A, WORLD_W);
    memset(attrs, ART_P_SHALE, WORLD_W);
    for (x = 0; x < WORLD_W; ++x) {
        if (world_has_lamp(x, y + 1u)) tiles[x] = ART_GALLERY_LAMP;
    }
    hours_stone_row(y, tiles, attrs);
}

static void depleted(uint8_t x, uint8_t y, uint8_t role)
{
    uint8_t tiles[WORLD_W], attrs[WORLD_W];
    uint8_t stock = world_ore_remaining(x, y - 1u);
    uint8_t revision = world_row_revision(y);
    /* Set the local working pad so this test can drive the production ore
     * consumer without repeating an unrelated tunnel and rail fixture. */
    assert(stock > 1u);
    world_set_pad_flags(x, y - 1u, 0u);
    world_install_equipment(x, y - 1u, B_HEAVY_DRILL);
    assert(world_ore_take(x, y - 1u, 1u) == 1u);
    draw_row(y, tiles, attrs);
    assert(tiles[x] == role && world_row_revision(y) == revision);
    assert(world_ore_take(x, y - 1u, stock) == stock - 1u);
    assert(world_row_revision(y) != revision);
    draw_row(y, tiles, attrs);
    assert(tiles[x] != role && hours_stone_tile(tiles[x], 6u) == tiles[x]);
}

static void generated_claims(void)
{
    unsigned seen[sizeof geology / sizeof geology[0]] = {0};
    uint8_t exhausted = 0, lamp = 0;
    uint16_t seed;
    for (seed = 0; seed < 512u; ++seed) {
        uint8_t y;
        world_init(seed);
        while (world_shaft_bottom() < WORLD_LAST_LEVEL_Y)
            assert(world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0u) == P_OK);
        for (y = 0; y < WORLD_H; ++y) {
            uint8_t tiles[WORLD_W], attrs[WORLD_W], x;
            draw_row(y, tiles, attrs);
            for (x = 0; x < WORLD_W; ++x) {
                uint8_t i;
                Terrain terrain = world_terrain(x, y);
                for (i = 0u; i < sizeof geology / sizeof geology[0]; ++i)
                    if (geology[i].kind == terrain) break;
                if (i == sizeof geology / sizeof geology[0]) {
                    assert(tiles[x] == ART_ROCK_A || tiles[x] == ART_GALLERY_LAMP);
                    continue;
                }
                assert(tiles[x] == geology[i].role && (attrs[x] & 7u) == geology[i].palette);
                ++seen[i];
                if (terrain == TERRAIN_CAVERN && !lamp) {
                    assert(world_place(x, y + 1u, B_LAMP, 0u) == P_OK);
                    draw_row(y, tiles, attrs);
                    assert(tiles[x] == ART_GALLERY_LAMP);
                    lamp = 1u;
                }
                if ((terrain == TERRAIN_ORE_FOXFIRE || terrain == TERRAIN_ORE_CLEAVABLE) &&
                    !(exhausted & (1u << i))) {
                    depleted(x, y, geology[i].role);
                    exhausted |= 1u << i;
                }
            }
        }
    }
    assert(lamp && exhausted == ((1u << 4u) | (1u << 5u)));
    for (seed = 0; seed < sizeof geology / sizeof geology[0]; ++seed) assert(seen[seed]);
    printf("512 claims: hard %u, cavern %u, coal %u, water %u, copper %u, foxfire %u.\n",
           seen[0], seen[1], seen[2], seen[3], seen[4], seen[5]);
    puts("Lamp art survived; copper and foxfire glints vanished after actual ore exhaustion.");
}

int main(void)
{
    overview_cycle();
    generated_claims();
    return 0;
}
