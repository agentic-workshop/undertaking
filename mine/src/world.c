#include "world_internal.h"

#include <string.h>

#ifdef MINE_HOURS
#include "hours/geology.h"
#endif

/* Linker-visible world state for read-only cartridge observations. */
uint8_t world_terrain_cells[WORLD_H][WORLD_W];
uint8_t world_shaft_depth;
static uint8_t render_revision, row_revisions[WORLD_H];

static bool in_bounds(uint8_t x, uint8_t y)
{
    return x < WORLD_W && y < WORLD_H;
}

static bool gallery_column(uint8_t x)
{
    return x >= WORLD_GALLERY_LEFT && x <= WORLD_GALLERY_RIGHT && x != SHAFT_X;
}

static bool gallery_floor(uint8_t cell)
{
    return (cell & WORLD_CELL_TAG) == WORLD_CELL_FLOOR;
}

static bool rock(uint8_t cell)
{
    return cell < WORLD_CELL_FLOOR;
}

bool world_is_gallery_pad(uint8_t x, uint8_t y)
{
    return in_bounds(x, y) && gallery_floor(world_terrain_cells[y][x]);
}

bool world_gallery_open(uint8_t y)
{
    return world_is_gallery_pad(SHAFT_X - 1u, y) ||
           world_is_gallery_pad(SHAFT_X + 1u, y);
}

uint8_t world_pad_flags(uint8_t x, uint8_t y)
{
    return world_is_gallery_pad(x, y) ? world_terrain_cells[y][x] & WORLD_CELL_FLAGS : 0u;
}

void world_set_pad_flags(uint8_t x, uint8_t y, uint8_t flags)
{
    world_terrain_cells[y][x] = WORLD_CELL_FLOOR | flags;
}

uint8_t world_shaft_bottom(void)
{
    return world_shaft_depth;
}

bool world_shaft_frontier(uint8_t x, uint8_t y)
{
    return x == SHAFT_X && (y == world_shaft_depth || y == world_shaft_depth + 1u);
}

uint8_t world_recovery_y(void)
{
    if (world_is_gallery_pad(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y + 1u)) {
        return WORLD_FIRST_LEVEL_Y + 1u;
    }
    if (world_is_gallery_pad(SHAFT_X + 1u, WORLD_FIRST_LEVEL_Y + 2u)) {
        return WORLD_FIRST_LEVEL_Y + 2u;
    }
    return WORLD_FIRST_LEVEL_Y;
}

static bool joins_gallery(uint8_t x, uint8_t y)
{
    uint8_t inward = x < SHAFT_X ? x + 1u : x - 1u;
    uint8_t cell = world_terrain_cells[y][inward];
    return cell == WORLD_CELL_SHAFT || gallery_floor(cell);
}

bool world_tunnel_face(uint8_t x, uint8_t y)
{
    return gallery_column(x) && y >= WORLD_FIRST_LEVEL_Y && y <= world_shaft_depth &&
           rock(world_terrain_cells[y][x]) && joins_gallery(x, y);
}

PlacementReason world_tunnel_reason(uint8_t x, uint8_t y)
{
    if (x < WORLD_GALLERY_LEFT || x > WORLD_GALLERY_RIGHT || y >= WORLD_H) {
        return P_BOUNDS;
    }
    if (x == SHAFT_X) {
        return P_SHAFT;
    }
    if (y < WORLD_FIRST_LEVEL_Y) {
        return P_SPACE;
    }
    if (!rock(world_terrain_cells[y][x])) {
        return P_OCCUPIED;
    }
    if (y > world_shaft_depth || !joins_gallery(x, y)) {
        return P_FRONTIER;
    }
    if (!rock(world_terrain_cells[y - 2u][x])) {
        return P_TUNNEL_ROOF;
    }
    if (!rock(world_terrain_cells[y + 1u][x])) {
        return P_TUNNEL_FLOOR;
    }
    if (!rock(world_terrain_cells[y - 1u][x])) {
        return P_SPACE;
    }
#ifdef MINE_HOURS
    if (y >= HOURS_FIRST_CAVERN_LEVEL - 1u) return hours_cut_reason(world_geology_seed, x, y);
#endif
    return P_OK;
}

bool world_tunnel_frontier(uint8_t x, uint8_t y)
{
    return world_tunnel_reason(x, y) == P_OK;
}

void world_revise_rows(uint8_t first, uint8_t last)
{
    uint8_t y;
    for (y = first; y <= last; ++y) {
        ++row_revisions[y];
    }
}

void world_revise_render(void)
{
    ++render_revision;
}

static void open_drift_cell(uint8_t x, uint8_t y)
{
    world_terrain_cells[y - 1u][x] = WORLD_CELL_HEADROOM;
    world_terrain_cells[y][x] = WORLD_CELL_FLOOR;
}

void world_init(uint16_t seed)
{
    uint8_t x, y;

    memset(world_terrain_cells, 0, sizeof world_terrain_cells);
    for (y = 0; y <= WORLD_SURFACE_Y; ++y) {
        memset(world_terrain_cells[y], WORLD_CELL_SKY, WORLD_W);
    }
    memset(world_terrain_cells[WORLD_SURFACE_Y + 1u], WORLD_CELL_SURFACE, WORLD_W);
    world_shaft_depth = WORLD_FIRST_LEVEL_Y;
    for (y = 0; y <= world_shaft_depth; ++y) {
        world_terrain_cells[y][SHAFT_X] = WORLD_CELL_SHAFT;
    }
    for (x = WORLD_START_DRILL_X; x < SHAFT_X; ++x) {
        open_drift_cell(x, WORLD_FIRST_LEVEL_Y);
    }
    world_sites_init();
    world_init_ore(seed);
    world_revise_rows(0u, WORLD_H - 1u);
    world_revise_render();
}

static Terrain decode_cell(uint8_t x, uint8_t y, uint8_t cell)
{
#ifdef MINE_HOURS
    if ((cell == 0u || cell == WORLD_CELL_HEADROOM) && hours_rock_row(y)) {
        Terrain feature = hours_rock(world_geology_seed, x, y);
        if (cell == 0u && feature != TERRAIN_CAVERN) return feature;
        if (cell == WORLD_CELL_HEADROOM && feature == TERRAIN_CAVERN) return feature;
    }
#endif
    if (cell == 0u) return TERRAIN_ROCK;
    if (cell < WORLD_CELL_FLOOR) return world_solid_terrain(x, y);
    if (cell == WORLD_CELL_SHAFT) return TERRAIN_SHAFT;
    if (cell == WORLD_CELL_SURFACE) return TERRAIN_SURFACE;
    return TERRAIN_AIR;
}

Terrain world_terrain(uint8_t x, uint8_t y)
{
    return in_bounds(x, y) ? decode_cell(x, y, world_terrain_cells[y][x]) : TERRAIN_ROCK;
}

uint8_t world_render_revision(void)
{
    return render_revision;
}

uint8_t world_row_revision(uint8_t y)
{
    return y < WORLD_H ? row_revisions[y] : 0u;
}

static void sink_shaft(void)
{
    uint8_t y, previous = world_shaft_depth;
    world_shaft_depth += WORLD_SINK_STEP;
    for (y = previous + 1u; y <= world_shaft_depth; ++y) {
        world_terrain_cells[y][SHAFT_X] = WORLD_CELL_SHAFT;
    }
#ifdef MINE_HOURS
    hours_open_cavern(world_geology_seed, world_shaft_depth);
#endif
    world_revise_rows(previous, world_shaft_depth + 1u);
}

PlacementReason world_place(uint8_t x, uint8_t y, BuildingKind kind, uint8_t tech_flags)
{
    PlacementReason reason = world_place_reason(x, y, kind, tech_flags);
    if (reason != P_OK) return reason;

    switch (kind) {
    case B_SINK:
        sink_shaft();
        break;
    case B_TUNNEL:
        open_drift_cell(x, y);
        /* Nearby candidate cuts can gain a face or lose their rock partition. */
        world_revise_rows(y >= WORLD_FIRST_LEVEL_Y + 2u ? y - 2u : y - 1u,
                          y + 2u <= world_shaft_depth ? y + 2u : y + 1u);
        break;
    case B_LAMP:
        world_install_lamp(x, y);
        world_revise_rows(y - 1u, y);
        break;
    default:
        world_install_equipment(x, y, kind);
        world_revise_rows(y, y);
        break;
    }
    world_revise_render();
    return P_OK;
}

void world_remove_drill(uint8_t x, uint8_t y)
{
    BuildingKind kind = world_building(x, y);
    if (kind != B_DRILL && kind != B_HEAVY_DRILL) return;
    world_install_equipment(x, y, B_NONE);
    world_revise_rows(y, y);
    world_revise_render();
}
