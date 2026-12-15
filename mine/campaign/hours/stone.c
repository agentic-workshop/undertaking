#include "stone.h"
#include "art_assets.h"
#include "geology.h"
#include "hal.h"
#include "world_internal.h"
#include "stone_art.h"

typedef char StoneSlotsFree[(ART_BG_COUNT <= HOURS_STONE_HARD &&
                             HOURS_STONE_END <= 128u) ? 1 : -1];
typedef char StoneArtComplete[(sizeof stone_ink / sizeof stone_ink[0] ==
                               HOURS_STONE_END - HOURS_STONE_HARD) ? 1 : -1];

enum { STONE_FLIP_X = 0x20u };

void hours_stone_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    static const uint8_t palettes[] = {
        ART_P_IRON, ART_P_SHALE, ART_P_SLATE, ART_P_IRON, ART_P_COPPER, ART_P_VIOLET
    };
    static const uint8_t roles[] = {
        HOURS_STONE_HARD, HOURS_STONE_CAVERN, HOURS_STONE_COAL,
        HOURS_STONE_WATER, HOURS_STONE_COPPER, HOURS_STONE_FOXFIRE
    };
    uint8_t x;
    uint8_t rock_row = hours_rock_row(y);
    const uint8_t *terrain = world_terrain_cells[y];
    for (x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x) {
        uint8_t raw = terrain[x], material;
        if (raw == 0u || raw == WORLD_CELL_HEADROOM) {
            if (!rock_row) continue;
        } else if (raw >= WORLD_CELL_FLOOR) {
            continue;
        }
        switch (world_terrain(x, y)) {
        case TERRAIN_HARD_ROCK: material = 0u; break;
        case TERRAIN_CAVERN:
            /* A mounted lamp lights the cavern and keeps its familiar icon. */
            if (tiles[x] == ART_GALLERY_LAMP) continue;
            material = 1u;
            break;
        case TERRAIN_ORE_COAL: material = 2u; break;
        case TERRAIN_WATER: material = 3u; break;
        case TERRAIN_ORE_CLEAVABLE: material = 4u; break;
        case TERRAIN_ORE_FOXFIRE: material = 5u; break;
        default: continue;
        }
        tiles[x] = roles[material];
        attrs[x] = palettes[material];
        if (material != 3u && ((x ^ y) & 1u)) attrs[x] |= STONE_FLIP_X;
    }
}

static void upload(uint8_t tile, uint8_t phase)
{
    uint8_t frame = hours_stone_tile(tile, phase);
    hal_extra_bg(tile, 1u, stone_ink[frame - HOURS_STONE_HARD]);
}

void hours_stone_load(uint8_t phase) MINE_BANKED
{
    hal_extra_bg(HOURS_STONE_HARD, 3u, stone_ink[0]);
    upload(HOURS_STONE_WATER, phase);
    upload(HOURS_STONE_COPPER, phase);
    upload(HOURS_STONE_FOXFIRE, phase);
}

void hours_stone_animate(uint8_t before, uint8_t phase) MINE_BANKED
{
    uint8_t tile;
    for (tile = HOURS_STONE_WATER; tile < HOURS_STONE_END; tile += 3u) {
        if (hours_stone_tile(tile, before) != hours_stone_tile(tile, phase)) upload(tile, phase);
    }
}
