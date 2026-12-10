#ifndef MINE_WORLD_INTERNAL_H
#define MINE_WORLD_INTERNAL_H

#include "world.h"

enum {
    WORLD_CELL_FLAGS = 0x3fu,
    WORLD_CELL_TAG = 0xc0u,
    WORLD_CELL_FLOOR = 0x80u,
    WORLD_CELL_HEADROOM = 0xc0u,
    WORLD_CELL_SHAFT = 0xc1u,
    WORLD_CELL_SURFACE = 0xc2u,
    WORLD_CELL_SKY = 0xc3u
};

enum {
    WORLD_PAD_STRUCTURE = 7u,
    WORLD_PAD_TRACK = 3u << 3,
    WORLD_PAD_RAIL = 1u << 3,
    WORLD_PAD_FAST = 2u << 3,
    WORLD_PAD_LAMP = 1u << 5
};

/* Solid cells store the remaining ore, with zero for ordinary rock. */
extern uint8_t world_terrain_cells[WORLD_H][WORLD_W];

uint8_t world_pad_flags(uint8_t x, uint8_t y);
void world_set_pad_flags(uint8_t x, uint8_t y, uint8_t flags);
void world_sites_init(void);
void world_install_lamp(uint8_t x, uint8_t y);
void world_install_equipment(uint8_t x, uint8_t y, BuildingKind kind);
void world_init_ore(uint16_t seed);
Terrain world_solid_terrain(uint8_t x, uint8_t y);
PlacementReason world_tunnel_reason(uint8_t x, uint8_t y);
void world_revise_rows(uint8_t first, uint8_t last);
void world_revise_render(void);

#endif
