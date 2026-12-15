#include "giants.h"

#ifdef MINE_HOURS
#include <string.h>

#include "art_assets.h"
#include "beasts.h"
#include "hal.h"
#include "settlement.h"
#include "world.h"
#include "zoom_render.h"

enum { MIRROR_X = 0x20u, MAX_BODY_PIECES = 16u };

typedef struct { uint8_t first, count; } ActorStamp;
typedef struct { uint8_t overview; ActorStamp full, narrow; } ActorPose;
typedef struct { uint8_t palette; ActorPose poses[3]; } ActorCut;

#include "hours_actors.h"

#define ACTOR_CELS (sizeof hours_actor_tiles / sizeof hours_actor_tiles[0])

typedef char ActorTilesFit[(ART_OBJ_COUNT + ACTOR_CELS <= SETTLEMENT_SUN) ? 1 : -1];

static uint8_t faces_left(const SimEnemy *enemy, uint8_t bearing)
{
    if (bearing == BEAST_LEFT) return 1u;
    if (bearing == BEAST_RIGHT) return 0u;
    return enemy->x > SHAFT_X;
}

static uint8_t pose(const SimState *s, const SimEnemy *enemy, uint8_t large, uint8_t *left)
{
    uint8_t windup = large ? hours_beast_windup(enemy) : 0u;
    *left = faces_left(enemy, windup ? windup : hours_beast_facing(enemy));
    if (windup) return 2u;
    return (uint8_t)((s->tick + enemy->x + enemy->y) & 1u);
}

static void spread(const SimState *s, uint8_t slot, uint8_t span, int16_t *x, int16_t *y)
{
    const SimEnemy *e = &s->enemies[slot];
    uint8_t prior = 0u, same = 0u;
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *other = &s->enemies[i];
        if (other->kind && other->x == e->x && other->y == e->y) {
            ++same;
            if (i < slot) ++prior;
        }
    }
    if (same == 3u && prior == 2u) *y -= span;
    else if (same > 1u) {
        if (prior) *x += span;
        else *x -= span;
    }
}

void hours_overview_actor_load(void) MINE_BANKED
{
    hal_extra_obj(ART_OBJ_COUNT, ACTOR_CELS, hours_actor_tiles[0]);
}

uint8_t hours_overview_objects(const SimState *s) MINE_BANKED
{
    uint8_t count = 0u;
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        const SimEnemy *enemy = &s->enemies[i];
        if (!enemy->kind) continue;
        ++count;

        uint8_t left, tile[4], attrs[4], pieces = 1u;
        uint8_t frame = s->tick & 1u;
        int16_t x = (int16_t)enemy->x * 8, y = (int16_t)enemy->y * 8;
        if (enemy->phase == MINE_THREAT_DESTROYED) {
            tile[0] = ART_S_ENEMY_HIT;
            attrs[0] = ART_O_CORAL;
        } else if (enemy->kind >= SIM_THREAT_BELL_MITE) {
            uint8_t large = enemy->kind >= SIM_THREAT_GIANT_FUNGUS;
            frame = pose(s, enemy, large, &left);
            const ActorCut *cut = &hours_actor_cuts[enemy->kind - SIM_THREAT_BELL_MITE];
            uint8_t start = ART_OBJ_COUNT + cut->poses[frame].overview;
            attrs[0] = cut->palette | (left ? MIRROR_X : 0u);
            tile[0] = start + (large && left ? 1u : 0u);
            if (large) {
                pieces = 4u;
                x -= 4;
                y -= 8;
                tile[1] = start + (left ? 0u : 1u);
                tile[2] = tile[0] + 2u;
                tile[3] = tile[1] + 2u;
                attrs[1] = attrs[2] = attrs[3] = attrs[0];
            }
            spread(s, i, 3u, &x, &y);
        } else {
            left = enemy->x > SHAFT_X;
            if (enemy->kind == SIM_THREAT_VINE) {
                tile[0] = ART_S_VINE0 + frame;
                attrs[0] = ART_O_MINT | (left ? MIRROR_X : 0u);
            } else if (enemy->kind == SIM_THREAT_OOZE) {
                tile[0] = ART_S_OOZE0 + frame;
                attrs[0] = ART_O_ICE | (left ? MIRROR_X : 0u);
            } else {
                tile[0] = (left ? ART_S_ENEMY_L0 : ART_S_ENEMY_R0) + frame;
                attrs[0] = ART_O_CORAL;
            }
        }
        hours_overview_stamp(x, y, tile, attrs, pieces);
    }
    return count;
}

static uint8_t detail_stamp(int16_t x, int16_t y, uint8_t art, const ActorStamp *stamp,
                            uint8_t left, uint8_t width, uint8_t height)
{
    ZoomObjPiece pieces[MAX_BODY_PIECES];
    /* Keep the selected ROM bank local. Only pass WRAM coordinates to the
     * banked renderer, which may switch again to upload tile patterns. */
    memcpy(pieces, &hours_actor_pieces[stamp->first], stamp->count * sizeof pieces[0]);
    return zoom_sprite_add_wide(x, y, art, pieces, stamp->count,
                                left ? MIRROR_X : 0u, width, height);
}

void hours_detail_beast(const SimState *s, uint8_t slot, uint8_t crowded) MINE_BANKED
{
    const SimEnemy *enemy = &s->enemies[slot];
    int16_t x = (int16_t)enemy->x * 24, y = (int16_t)enemy->y * 24;
    if (enemy->phase == MINE_THREAT_DESTROYED) {
        zoom_sprite_add_role(x, y, ART_S_ENEMY_HIT, PROFILE_HIT, 0u);
        return;
    }
    uint8_t left, large = enemy->kind >= SIM_THREAT_GIANT_FUNGUS;
    uint8_t frame = pose(s, enemy, large, &left);
    uint8_t index = enemy->kind - SIM_THREAT_BELL_MITE;
    uint8_t art = ART_OBJ_COUNT + index;
    const ActorPose *cel = &hours_actor_cuts[index].poses[frame];
    spread(s, slot, 6u, &x, &y);
    if (large) {
        /* Both cuts are full bodies. In a three-threat scene the two-column
         * cut leaves line and OAM room for the reticle, freight and impacts. */
        if (!crowded && detail_stamp(x - 4, y - 8, art, &cel->full, left, 32u, 32u)) return;
        detail_stamp(x + 4, y - 8, art, &cel->narrow, left, 16u, 32u);
    } else {
        detail_stamp(x + 4, y, art, &cel->full, left, 16u, 24u);
    }
}
#endif
