/* Host probe for the Hours actor cels and their production OAM arbiter.
 * The adapters below model the two field-camera entry points. Native LCD
 * and exact compositor results belong to the cartridge replay. */
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "art_assets.h"
#include "hours/giants.h"
#include "settlement.h"
#include "zoom_objects.h"
#include "zoom_render.h"

static ZoomObjectBudget budget;
static ZoomObject oam[ZOOM_OAM_CAPACITY];
static int camera_x, camera_y;
static uint8_t first_tile, tile_count, bearing, windup, rejected;
static uint16_t art_checksum;
static uint8_t last_span, last_pieces, last_art;

static void reset(int x, int y)
{
    memset(&budget, 0, sizeof budget);
    camera_x = x;
    camera_y = y;
    bearing = windup = rejected = 0u;
}

static unsigned peak(void)
{
    unsigned value = 0;
    for (unsigned i=0; i<ZOOM_OAM_FIELD_HEIGHT; ++i)
        if (budget.scanline[i] > value) value = budget.scanline[i];
    return value;
}

static void measure(const char *scene)
{
    assert(peak() <= ZOOM_OAM_LINE_LIMIT && budget.count <= ZOOM_OAM_CAPACITY);
    printf("%s: %u OAM pieces, peak %u per scanline\n",scene,budget.count,peak());
}

void hal_extra_obj(uint8_t first, uint8_t count, const uint8_t *data)
{
    first_tile = first;
    tile_count = count;
    for (unsigned i=0; i<(unsigned)count*16; ++i) art_checksum += data[i];
}

uint8_t hours_beast_windup(const SimEnemy *enemy)
{
    (void)enemy;
    return windup;
}

uint8_t hours_beast_facing(const SimEnemy *enemy)
{
    (void)enemy;
    return bearing;
}

uint8_t zoom_sprite_add_role(int16_t x, int16_t y, uint8_t art, uint8_t role, uint8_t attr)
{
    (void)x; (void)y; (void)art; (void)role; (void)attr;
    assert(0 && "This fixture uses only live Hours actor cuts");
    return 0u;
}

uint8_t hours_overview_stamp(int16_t x, int16_t y, const uint8_t *tiles,
                             const uint8_t *attrs, uint8_t count)
{
    ZoomObjectPiece pieces[4];
    assert(count == 1u || count == 4u);
    for (uint8_t i=0u; i<count; ++i) {
        assert(tiles[i] >= first_tile && tiles[i] < first_tile + tile_count);
        pieces[i] = (ZoomObjectPiece){(i&1u)*8u,(i>>1u)*8u,tiles[i],attrs[i]};
    }
    const ZoomObjectStamp stamp = {x-camera_x,y-camera_y,pieces,count};
    return zoom_object_stamp(&budget,NULL,&stamp,oam);
}

uint8_t zoom_sprite_add_wide(int16_t x, int16_t y, uint8_t art,
                             const ZoomObjPiece *pieces, uint8_t count, uint8_t attr,
                             uint8_t width, uint8_t height)
{
    ZoomObjectPiece resolved[16];
    ZoomObjectBudget prior=budget;
    assert(count <= 16u);
    last_span = width;
    last_pieces = count;
    last_art = art;
    for(uint8_t i=0u; i<count; ++i) {
        const ZoomObjPiece *p=&pieces[i];
        assert(p->x+8u<=width && p->y+8u<=height);
        resolved[i] = (ZoomObjectPiece){attr&0x20u?width-8u-p->x:p->x,p->y,
                                      (uint8_t)p->packed,attr};
    }
    const ZoomObjectStamp stamp = {x-camera_x,y-camera_y,resolved,count};
    uint8_t added=zoom_object_stamp(&budget,NULL,&stamp,oam);
    if (!added) {
        assert(!memcmp(&prior,&budget,sizeof budget));
        ++rejected;
    }
    return added;
}

static void reserve(int16_t x, int16_t y)
{
    const ZoomObjectPiece piece={0,0,0,0};
    const ZoomObjectStamp stamp={x,y,&piece,1u};
    assert(zoom_object_stamp(&budget,NULL,&stamp,oam)==1u);
}

int main(void)
{
    SimState s={0};
    s.enemies[0]=(SimEnemy){.x=2,.y=6,.kind=SIM_THREAT_GIANT_FUNGUS};
    s.enemies[1]=(SimEnemy){.x=4,.y=6,.kind=SIM_THREAT_GIANT_OOZE};
    s.enemies[2]=(SimEnemy){.x=5,.y=6,.kind=SIM_THREAT_BELL_MITE};
    hours_overview_actor_load();
    assert(first_tile==ART_OBJ_COUNT && tile_count==28u && art_checksum>0u);
    assert(first_tile+tile_count<=SETTLEMENT_SUN);
    printf("Overview OBJ lease: %u..%u\n",first_tile,first_tile+tile_count-1u);

    reset(0,0);
    reserve(8,48); /* reticle */
    reserve(24,48); /* cargo */
    windup=2u;
    assert(hours_overview_objects(&s)==3u && budget.count==11u);
    assert(oam[2].x==20u && oam[2].y==56u);
    assert(oam[5].x==28u && oam[5].y==64u);
    uint8_t overview_right_windup=oam[2].tile;
    measure("Overview, two giants with a small creature and two cues");
    reset(0,0);
    windup=4u;
    assert(hours_overview_objects(&s)==3u && budget.count==9u);
    assert(oam[0].tile==overview_right_windup+1u && (oam[0].attr&0x20u));
    reset(0,0);
    bearing=2u;
    ++s.tick;
    assert(hours_overview_objects(&s)==3u);
    assert(oam[0].tile!=overview_right_windup);
    assert(oam[0].x==20u && oam[0].y==56u);

    reset(0,120);
    hours_detail_beast(&s,0u,0u);
    assert(last_span==32u && last_pieces==13u && budget.count==13u);
    assert(last_art==ART_OBJ_COUNT+2u);
    hours_detail_beast(&s,1u,0u);
    assert(last_span==32u && last_pieces==13u && budget.count==26u);
    assert(last_art==ART_OBJ_COUNT+3u);
    measure("Detail, two complete broad bodies");

    reset(0,120);
    reserve(10,24); /* two reticle corners */
    reserve(18,24);
    reserve(26,24); /* moving freight cue */
    for(uint8_t i=0u;i<3u;++i) {
        const uint8_t before=budget.count;
        hours_detail_beast(&s,i,1u);
        assert(last_span==16u && budget.count-before==last_pieces);
        if(i<2u)assert(last_pieces>=7u && last_pieces<=8u);
    }
    assert(rejected==0u);
    measure("Detail, three complete bodies with reticle and freight cues");

    reset(0,120);
    /* Seven entries in the second 8px band of the giant. Its wide cut
     * requires four there, so the transaction must retain zero of them. */
    for(uint8_t i=0u;i<7u;++i)reserve(i*8u,24);
    hours_detail_beast(&s,0u,0u);
    assert(rejected==1u && last_span==16u && budget.count==15u);
    measure("Detail, rollback to a complete narrower cut under line pressure");

    reset(63,120);
    bearing=4u;
    hours_detail_beast(&s,0u,0u);
    assert(last_span==32u && budget.count>0u && budget.count<13u);
    for(uint8_t i=0u;i<budget.count;++i)
        assert(oam[i].x>0u && oam[i].x<25u && (oam[i].attr&0x20u));
    measure("Detail, mirrored body clipped at the left viewport edge");
    return 0;
}
