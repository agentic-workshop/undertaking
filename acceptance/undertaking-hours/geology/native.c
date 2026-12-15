/* Small native ROM for the world model and its cross-bank geology calls. */
#include <stdint.h>
#include <gb/gb.h>
#include "hours/engineering.h"
#include "hours/geology.h"
#include "minerals.h"

#ifdef GEOLOGY_DRAINAGE_BANK
extern uint8_t geology_test_drainage;

uint8_t hours_field_level(uint8_t tech) MINE_BANKED
{
    return tech == HX_DRAINAGE ? geology_test_drainage : 0u;
}
#else
volatile uint8_t geology_test_result;
uint8_t geology_test_drainage;

static uint8_t probe(uint16_t seed)
{
    world_init(seed);
    if (world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) != 48u) return 1u;
    if (world_ore_kind(WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y) != TERRAIN_ORE1) return 2u;
    if (!hours_coal(seed, 8u, 12u) || world_ore_kind(8u, 12u) != TERRAIN_ORE_COAL) return 3u;
    if (world_place(SHAFT_X, 8u, B_SINK, 0u) != P_OK ||
        world_place(9u, 12u, B_TUNNEL, 0u) != P_OK ||
        world_place(8u, 12u, B_TUNNEL, 0u) != P_OK ||
        world_place(9u, 12u, B_LAMP, 0u) != P_OK ||
        world_place(9u, 12u, B_RAIL, 0u) != P_OK ||
        world_place(8u, 12u, B_DRILL, 0u) != P_OK) return 4u;
    if (!world_ore_take(8u, 12u, 127u) || world_ore_kind(8u, 12u) != TERRAIN_ROCK) return 5u;

    uint16_t seam = hours_cavern_seam(seed, 0u);
    uint8_t x = (uint8_t)seam, y = seam >> 8u;
    uint8_t wet = x < SHAFT_X ? SHAFT_X + 1u : SHAFT_X - 1u;
    uint8_t hard = x < SHAFT_X ? SHAFT_X - 1u : SHAFT_X + 1u;
    uint8_t hard_y = y == HOURS_FIRST_CAVERN_LEVEL ? y + WORLD_SHALLOW_OFFSET :
                      HOURS_FIRST_CAVERN_LEVEL;
    while (world_shaft_bottom() < y || world_shaft_bottom() < hard_y) {
        if (world_place(SHAFT_X, world_shaft_bottom(), B_SINK, 0u) != P_OK) return 6u;
    }
    if (world_terrain(x, y - 1u) != TERRAIN_CAVERN ||
        world_ore_kind(x, y) != TERRAIN_ORE_CLEAVABLE) return 7u;
    if (world_place(wet, y, B_TUNNEL, 0u) != P_WATER ||
        world_place(hard, hard_y, B_TUNNEL, 0u) != P_HARD_ROCK) return 8u;
    geology_test_drainage = 1u;
    if (world_place(wet, y, B_TUNNEL, 0u) != P_OK ||
        world_place(hard, hard_y, B_TUNNEL, 0u) != P_HARD_ROCK) return 9u;
    geology_test_drainage = 0u;
    if (!world_is_gallery_pad(wet, y) || world_terrain(wet, y - 1u) != TERRAIN_AIR) return 10u;
    return 0u;
}

void main(void)
{
    uint8_t result = probe(0x51a7u);
    if (!result) result = probe(0x0000u);
    if (!result) result = probe(0xffffu);
    geology_test_result = result ? result : 0x7fu;
    for (;;) wait_vbl_done();
}
#endif
