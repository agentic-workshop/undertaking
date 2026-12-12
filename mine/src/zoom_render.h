#ifndef MINE_ZOOM_RENDER_H
#define MINE_ZOOM_RENDER_H

#include <stdint.h>

#include "banking.h"
#include "render.h"
#include "sim.h"
#include "world.h"

typedef struct {
    uint8_t x, y; /* Absolute eight-pixel tile origins. */
    uint8_t session;
    uint8_t lift_y;
    uint8_t settlement;
    uint8_t foxfire;
    uint8_t night;
#ifdef MINE_CAMPAIGN
    uint16_t tick;
#endif
} ZoomMapRequest;

typedef enum {
    ZOOM_MAP_READY, ZOOM_MAP_BUILDING, ZOOM_MAP_NEEDS_TRANSITION, ZOOM_MAP_FAILED
} ZoomMapResult;

/* The projected field and a normal entering strip cover at most seven logical rows. */
enum { ZOOM_MAP_ROLE_ROWS = 8u };

typedef struct {
    uint8_t world_y, revision, lift_y;
    uint8_t tiles[WORLD_W], attrs[WORLD_W];
#ifdef MINE_CAMPAIGN
    uint16_t tick;
#endif
} ZoomMapRoles;

#ifdef MINE_CAMPAIGN
void campaign_actors(ZoomMapRoles *row) MINE_BANKED;
uint8_t campaign_objects(const SimState *sim) MINE_BANKED;
#endif

void zoom_map_invalidate(ZoomMapRoles *cache) MINE_BANKED;
ZoomMapResult zoom_map_update(const ZoomMapRequest *request, const PanelBounds *panel,
                              uint8_t field_hidden) MINE_BANKED;
void zoom_map_retire(void) MINE_BANKED;
uint8_t zoom_map_refine_relief(void) MINE_BANKED;
void zoom_map_restore_panel(const PanelBounds *panel) MINE_BANKED;
uint8_t zoom_freight_sprites(const SimState *sim) MINE_BANKED;
void zoom_sprites_begin(const ZoomMapRequest *request, const PanelBounds *panel) MINE_BANKED;
uint8_t zoom_sprite_add(int16_t x, int16_t y, uint8_t role, uint8_t attr) MINE_BANKED;
uint8_t zoom_sprite_add_role(int16_t x, int16_t y, uint8_t art, uint8_t role,
                              uint8_t attr) MINE_BANKED;
void zoom_sprites_cache_roles(uint8_t *roles) MINE_BANKED;
void zoom_sprites_cursor_done(void) MINE_BANKED;
void zoom_sprites_reframe(const PanelBounds *panel, int16_t dx, int16_t dy) MINE_BANKED;
void zoom_sprites_resume(void) MINE_BANKED;
void zoom_sprites_detail(void) MINE_BANKED;
void zoom_sprites_present(void) MINE_BANKED;

enum { ART_CABLE_HEAD = 157u, ART_CABLE_EVEN = 158u, ART_CABLE_ODD = 159u };

/* Select existing logical terrain roles with the given visible lift depth.
 * The detailed atlas provides the settlement sky and skyline roles. */
void render_zoom_roles(uint8_t y, uint8_t lift_y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED;

#endif
