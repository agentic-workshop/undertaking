#ifndef MINE_WORLD_H
#define MINE_WORLD_H

#include <stdbool.h>
#include <stdint.h>

#define WORLD_W 20u
#define WORLD_H 64u
#define SHAFT_X 10u
#define WORLD_WIDTH WORLD_W
#define WORLD_HEIGHT WORLD_H
#define WORLD_SHAFT_X SHAFT_X
#define WORLD_GALLERY_LEFT 2u
#define WORLD_GALLERY_RIGHT 18u
#define WORLD_SURFACE_Y 4u
#define WORLD_FIRST_LEVEL_Y 8u
#define WORLD_LEVEL_STRIDE 16u
#define WORLD_LEVEL_COUNT 4u
#define WORLD_LAST_LEVEL_Y (WORLD_FIRST_LEVEL_Y + (WORLD_LEVEL_COUNT - 1u) * WORLD_LEVEL_STRIDE)
#define WORLD_SHALLOW_OFFSET 4u
#define WORLD_SINK_STEP 4u
#define WORLD_LAMP_RADIUS 2u
#define WORLD_START_DRILL_X 7u
#define WORLD_BACKUP_DRILL_X 12u
#define WORLD_START_BOILER_X 8u
#define WORLD_START_CRANE_X 11u
#define WORLD_TRUCK_X 16u

typedef uint8_t Terrain;
enum {
    TERRAIN_AIR, TERRAIN_ROCK, TERRAIN_ORE1, TERRAIN_ORE2, TERRAIN_ORE3,
    TERRAIN_SHAFT, TERRAIN_SURFACE, TERRAIN_ORE_CLEAVABLE, TERRAIN_ORE_FOXFIRE,
#ifdef MINE_HOURS
    TERRAIN_HARD_ROCK, TERRAIN_WATER, TERRAIN_CAVERN, TERRAIN_ORE_COAL,
#endif
    TERRAIN_COUNT
};

typedef uint8_t BuildingKind;
enum {
    B_NONE, B_DRILL, B_RAIL, B_BOILER, B_TURRET, B_CRANE, B_HEAVY_DRILL,
    B_ARC, B_FAST_CART, B_ARMOURED_LIFT, B_SINK, B_TUNNEL, B_LAMP, B_COUNT,
    B_ARC_CAPACITOR = 0xff  /* Read-only footprint cell, outside the build menu. */
};

enum {
    TECH_HEAVY_DRILL = 1u << 0,
    TECH_ARC = 1u << 1,
    TECH_FAST_CART = 1u << 2,
    TECH_ARMOURED_LIFT = 1u << 3
};

typedef uint8_t PlacementReason;
enum {
    P_OK, P_BOUNDS, P_KIND, P_LOCKED, P_SHAFT, P_OCCUPIED, P_SPACE,
    P_SUPPORT, P_ORE, P_TIER, P_ROUTE, P_UPGRADE, P_FUNDS, P_LIMIT, P_RESERVED,
    P_DARK, P_FRONTIER, P_BEDROCK, P_TUNNEL_ROOF, P_TUNNEL_FLOOR,
    P_ORE_REMAINS, P_FREIGHT_PENDING
#ifdef MINE_HOURS
    , P_HARD_ROCK, P_WATER
#endif
};

void world_init(uint16_t seed);
Terrain world_terrain(uint8_t x, uint8_t y);
BuildingKind world_building(uint8_t x, uint8_t y);
uint8_t world_render_revision(void);
uint8_t world_row_revision(uint8_t y);

/* The lower cell of each two-cell gallery holds the working pad. */
bool world_is_gallery_pad(uint8_t x, uint8_t y);
bool world_gallery_open(uint8_t y);
uint8_t world_shaft_bottom(void);
bool world_shaft_frontier(uint8_t x, uint8_t y);
bool world_tunnel_face(uint8_t x, uint8_t y);
bool world_tunnel_frontier(uint8_t x, uint8_t y);
uint8_t world_recovery_y(void);
bool world_has_lamp(uint8_t x, uint8_t y);
bool world_is_lit(uint8_t x, uint8_t y);

/* Ore queries take the candidate coordinate above a deposit, even in solid rock. */
uint8_t world_ore_tier(uint8_t x, uint8_t y);
uint8_t world_ore_remaining(uint8_t x, uint8_t y);
uint8_t world_ore_take(uint8_t x, uint8_t y, uint8_t amount);

BuildingKind world_rail_kind(uint8_t x, uint8_t y);
bool world_rail_connected(uint8_t x, uint8_t y);
bool world_drill_connected(uint8_t x, uint8_t y);
/* The capacitor is placed away from the shaft. Check bounds before indexing. */
uint8_t world_arc_capacitor_x(uint8_t anchor_x);
PlacementReason world_place_reason(uint8_t x, uint8_t y, BuildingKind kind,
                                  uint8_t tech_flags);
PlacementReason world_place(uint8_t x, uint8_t y, BuildingKind kind,
                            uint8_t tech_flags);
void world_remove_drill(uint8_t x, uint8_t y);
const char *world_reason_text(PlacementReason reason);

#endif
