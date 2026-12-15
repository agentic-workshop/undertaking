/* Equipment, the attendant and freight all move in whole world cells.
 * Merge them into the role cache before projecting any of the nine tiles.
 * The cursor, creatures and effects remain independent hardware objects. */
#include "actors.h"
#include "world_internal.h"
#include "zoom_render.h"

enum { MIRROR=0x20u, HOOK_X=15u };
typedef char TrackGroups[(BODY_PLANT_DRILL_OBJ_TRACK-BODY_PLANT_DRILL_OBJ==16u &&
                         BODY_PLANT_DRILL_OBJ_FAST-BODY_PLANT_DRILL_OBJ==32u) ? 1 : -1];

static void sit(ZoomMapRoles *r, uint8_t x, uint8_t tile, uint8_t mirror)
{
    r->tiles[x]=tile;
    r->attrs[x]=mirror;
}

static void station(ZoomMapRoles *r, const SimState *s, const SimMachine *m)
{
    uint8_t x=m->x, body, mirror=x>SHAFT_X ? MIRROR : 0u;
    switch(m->kind) {
    case B_DRILL: case B_HEAVY_DRILL:
        body=m->kind==B_DRILL ? BODY_PLANT_DRILL_OBJ : BODY_PLANT_HEAVY_DRILL_OBJ;
        if (m->phase==MINE_DRILL_RUNNING)
            body+=1u+(s->tick&1u);
        else if (m->phase==MINE_DRILL_IDLE) body+=3u;
        break;
    case B_TURRET: case B_ARC:
        body=m->kind==B_TURRET ? BODY_PLANT_TURRET : BODY_PLANT_ARC;
        if (m->connected && m->hp) {
            uint8_t target=m->phase==MINE_DEFENCE_IMPACT ?
                m->connected>>SIM_DEFENCE_CONTACT_SHIFT : s->enemies[m->connected-1u].x;
            if (target!=x) mirror=target<x ? MIRROR : 0u;
            body+=m->phase==MINE_DEFENCE_RISING ? 1u : m->phase==MINE_DEFENCE_IMPACT ? 3u : 2u;
        }
        break;
    case B_CRANE:
        sit(r,x,BODY_WORKER_0+(m->powered && s->crane_load && (s->tick&1u)),mirror);
        return;
    default: return;
    }
    if (r->world_y>WORLD_SURFACE_Y) {
        uint8_t rail=world_terrain_cells[r->world_y][x]&WORLD_PAD_TRACK;
        if (rail) body+=rail==WORLD_PAD_FAST ? 32u : 16u;
    }
    sit(r,x,body,mirror);
}

void campaign_actors(ZoomMapRoles *r) MINE_BANKED
{
    const SimState *s=sim_state();
    uint8_t y=r->world_y;
    if (y<WORLD_SURFACE_Y) return;
    if (y==WORLD_SURFACE_Y || y>=WORLD_FIRST_LEVEL_Y) {
        const SimMachine *m=s->machines;
        for (uint8_t i=0;i<s->machine_count;++i,++m)
            if (m->y==y) station(r,s,m);
    }
    if (y==WORLD_SURFACE_Y) {
        if (s->crane_load) sit(r,HOOK_X,BODY_CRANE_EMPTY+s->crane_tier,0);
        if (s->truck_away==MINE_TRUCK_DOCKED)
            sit(r,WORLD_TRUCK_X,BODY_TRUCK_EMPTY+(s->truck_load ? s->truck_tier : 0u),0);
    } else if (y>=WORLD_FIRST_LEVEL_Y) {
        for (uint8_t i=0;i<SIM_CART_COUNT;++i) {
            const SimCart *cart=s->carts+i;
            if (cart->y!=y) continue;
            uint8_t x=cart->x;
            uint8_t rail=world_terrain_cells[y][x]&WORLD_PAD_TRACK;
            uint8_t base=rail==WORLD_PAD_FAST ? BODY_CART_FAST_EMPTY : BODY_CART_EMPTY;
            sit(r,x,base+(cart->load ? cart->tier : 0u),0);
        }
    }
    if (y==s->lift.y && y<=world_shaft_bottom()) {
        uint8_t base=s->lift.hp ? BODY_CAGE_EMPTY : BODY_CAGE_DISABLED;
        if (s->lift.max_hp>20u) base+=BODY_CAGE_ARMOURED_EMPTY-BODY_CAGE_EMPTY;
        sit(r,SHAFT_X,base+(s->lift.load ? s->lift.tier : 0u),0);
    }
}

#include "art_assets.h"
#include "zoom_assets.h"
#ifdef MINE_HOURS
#include "hours/giants.h"
#endif

static void apparition(const SimState *s,uint8_t i
#ifdef MINE_HOURS
                       ,uint8_t crowded
#endif
)
{
    const SimEnemy *e=&s->enemies[i];
    uint8_t turn=e->x>SHAFT_X ? MIRROR : 0u;
    uint8_t pose=s->tick&1u, tile, side;
    if (e->phase==MINE_THREAT_DESTROYED) {
        tile=ART_S_ENEMY_HIT;
        side=PROFILE_HIT;
    } else if (e->kind==SIM_THREAT_VINE) {
        tile=ART_S_VINE0+pose;
        side=PROFILE_VINE_0+pose;
    } else if (e->kind==SIM_THREAT_OOZE) {
        tile=ART_S_OOZE0+pose;
        side=PROFILE_OOZE_0+pose;
    } else {
        tile=(turn ? ART_S_ENEMY_L0 : ART_S_ENEMY_R0)+pose;
        side=PROFILE_FUNGUS_0+pose;
    }
    /* At most three creatures. Keep their world positions intact. On
     * one pad spread the bodies so a later arrival is not hidden behind
     * the first one. Three abreast use 3+3+2 OBJ per line plus 2 cursor. */
    uint8_t prior=0, same=0, together=0;
    for (uint8_t j=0;j<SIM_ENEMY_CAPACITY;++j) {
        const SimEnemy *other=&s->enemies[j];
        if (!other->kind || e->y!=other->y) continue;
        ++together;
        if (e->x==other->x) { ++same; if (j<i) ++prior; }
    }
    int16_t x=e->x*24u,y=e->y*24u;
    if (same==3u && prior==2u) y-=10;
    else if (same>1u) {
        if (prior) { x+=6; y-=4; }
        else x-=6;
    }
    if (
#ifdef MINE_HOURS
        crowded ||
#endif
        (together==3u && i==2u))
        zoom_sprite_add_role(x,y,tile,side,turn);
    else zoom_sprite_add(x,y,tile,tile>=ART_S_VINE0 ? turn : 0u);
}

uint8_t campaign_objects(const SimState *s) MINE_BANKED
{
    uint8_t count=0;
#ifdef MINE_HOURS
    uint8_t crowded;
    for (uint8_t i=0;i<SIM_ENEMY_CAPACITY;++i) count += s->enemies[i].kind != SIM_THREAT_NONE;
    crowded = count == SIM_ENEMY_CAPACITY;
#endif
    for (uint8_t i=0;i<SIM_ENEMY_CAPACITY;++i) {
        if (!s->enemies[i].kind) continue;
#ifdef MINE_HOURS
        if (s->enemies[i].kind >= SIM_THREAT_BELL_MITE) hours_detail_beast(s,i,crowded);
        else apparition(s,i,crowded);
#else
        apparition(s,i);
        ++count;
#endif
    }
    /* The foreground enamel stays cyan when the background sky turns
     * gold. These pieces are highlights only. The full haul stays on
     * the map, including when the moving objects exhaust a scanline. */
    if (s->lift.load && s->lift.tier==3u && s->lift.hp && s->lift.y<11u)
        zoom_sprite_add_role(SHAFT_X*24u,s->lift.y*24u,ART_S_CARGO,GLINT_CAGE,0u);
    if (s->crane_load && s->crane_tier==3u)
        zoom_sprite_add_role(HOOK_X*24u,WORLD_SURFACE_Y*24u,ART_S_CARGO,GLINT_CRANE,0u);
    if (s->truck_load && s->truck_tier==3u && s->truck_away==MINE_TRUCK_DOCKED)
        zoom_sprite_add_role(WORLD_TRUCK_X*24u,WORLD_SURFACE_Y*24u,ART_S_CARGO,GLINT_TRUCK,0u);
    return count;
}
