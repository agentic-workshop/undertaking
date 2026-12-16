#include "giants.h"

#ifdef MINE_HOURS
#include "art_assets.h"
#include "beasts.h"
#include "hal.h"
#include "machinery.h"
#include "response.h"
#include "settlement.h"
#include "world.h"
#include "zoom_render.h"

enum {
    MIRROR_X = 0x20u, MAX_BODY_PIECES = 16u, PALETTE_BITS = 0x3800u,
    BEAST_BRACE_CEL = 2u, BEAST_STRIKE_CEL = 3u, BEAST_BRACE_TICKS = 3u
};

typedef struct { uint16_t first; uint8_t count; } ActorStamp;
typedef struct { uint16_t packed; uint8_t position; } ActorPiece;
typedef struct { uint8_t overview; ActorStamp full[2], narrow[2]; } ActorPose;
typedef struct { uint8_t palette[2]; ActorPose poses[4]; } ActorCut;

#include "hours_actors.h"

#define ACTOR_CELS (sizeof hours_actor_tiles / sizeof hours_actor_tiles[0])

typedef char ActorTilesFit[(ART_OBJ_COUNT + ACTOR_CELS <= SETTLEMENT_SUN) ? 1 : -1];

static uint8_t faces_left(const SimEnemy *enemy, uint8_t bearing)
{
    if (bearing == BEAST_LEFT) return 1u;
    if (bearing == BEAST_RIGHT) return 0u;
    return enemy->x > SHAFT_X;
}

static uint8_t pose(const SimState *s, uint8_t slot, uint8_t *left)
{
    const SimEnemy *enemy = &s->enemies[slot];
    uint8_t impact = hours_plant_impact(slot);
    uint8_t windup = hours_beast_windup(enemy);
    uint8_t bearing = impact ? impact : windup ? windup : hours_beast_facing(enemy);
    *left = faces_left(enemy, bearing);
    if (impact) return BEAST_STRIKE_CEL;
    if (windup || (enemy->phase == MINE_THREAT_ATTACKING && enemy->timer <= BEAST_BRACE_TICKS))
        return BEAST_BRACE_CEL;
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
        int16_t x = (int16_t)enemy->x * 8, y = (int16_t)enemy->y * 8;
        if (enemy->phase == MINE_THREAT_DESTROYED) {
            tile[0] = ART_S_ENEMY_HIT;
            attrs[0] = ART_O_CORAL;
        } else {
            uint8_t large = enemy->kind >= SIM_THREAT_GIANT_FUNGUS;
            uint8_t frame = pose(s, i, &left);
            const ActorCut *cut = &hours_actor_cuts[enemy->kind - SIM_THREAT_FUNGUS];
            uint8_t start = ART_OBJ_COUNT + cut->poses[frame].overview;
            uint8_t chasm = HOURS_CHASM(s->seed, i);
            attrs[0] = (hours_response_hit(i) ? ART_O_ICE : cut->palette[chasm]) | (left ? MIRROR_X : 0u);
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
        }
        hours_overview_stamp(x, y, tile, attrs, pieces);
    }
    return count;
}

static uint8_t detail_stamp(int16_t x, int16_t y, uint8_t art, const ActorStamp *stamp,
                            uint8_t left, uint8_t width, uint8_t height, uint8_t hit)
{
    ZoomObjPiece pieces[MAX_BODY_PIECES];
    const ActorPiece *source = &hours_actor_pieces[stamp->first];
    /* Coordinates occupy four bits on the cell grid. Expand into WRAM
     * before the banked renderer leases the VRAM patterns. */
    for (uint8_t i = 0u; i < stamp->count; ++i, ++source) {
        uint16_t packed = source->packed;
        pieces[i].packed = hit ? (packed & ~PALETTE_BITS) | (ART_O_ICE << 11u) : packed;
        pieces[i].x = (source->position & 3u) << 3u;
        pieces[i].y = (source->position >> 2u) << 3u;
    }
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
    uint8_t frame = pose(s, slot, &left);
    uint8_t index = enemy->kind - SIM_THREAT_FUNGUS;
    uint8_t hit = hours_response_hit(slot);
    uint8_t chasm = HOURS_CHASM(s->seed, slot);
    uint8_t art = ART_OBJ_COUNT + index;
    const ActorPose *cel = &hours_actor_cuts[index].poses[frame];
    const ActorStamp *full = &cel->full[chasm], *narrow = &cel->narrow[chasm];
    spread(s, slot, 6u, &x, &y);
    if (large) {
        /* Both cuts are full bodies. In a three-threat scene the two-column
         * cut leaves line and OAM room for the reticle, freight and impacts. */
        if (!crowded && detail_stamp(x - 4, y - 8, art, full, left, 32u, 32u, hit)) return;
        detail_stamp(x + 4, y - 8, art, narrow, left, 16u, 32u, hit);
    } else if (enemy->kind < SIM_THREAT_BELL_MITE) {
        if (!crowded && detail_stamp(x, y, art, full, left, 24u, 24u, hit)) return;
        detail_stamp(x + 4, y, art, narrow, left, 16u, 24u, hit);
    } else {
        detail_stamp(x + 4, y, art, full, left, 16u, 24u, hit);
    }
}
#endif
