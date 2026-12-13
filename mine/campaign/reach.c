/* The Reach is an odd-r hexagon survey. Its 35 original addresses live in
 * the centre, with four rows to the north and south and five columns on
 * either shore. The other 186 addresses follow in reading order. */
#include "reach.h"

static uint8_t cell(uint8_t x,uint8_t y)
{
    if (y<4u) return HEXES+y*17u+x;
    if (y>=9u) return y*17u+x;
    if (x>=5u && x<12u) return (y-4u)*7u+x-5u;
    return 103u+(y-4u)*10u+x-(x>=12u ? 7u : 0u);
}

static uint8_t column(uint8_t h)
{
    if (h<HEXES) return 5u+h%7u;
    if (h<103u) return (uint8_t)(h-HEXES)%17u;
    if (h>=153u) return h%17u;
    uint8_t x=(uint8_t)(h-103u)%10u;
    return x<5u ? x : x+7u;
}

static uint8_t latitude(uint8_t h)
{
    if (h<HEXES) return 4u+h/7u;
    if (h<103u) return (uint8_t)(h-HEXES)/17u;
    if (h>=153u) return h/17u;
    return 4u+(uint8_t)(h-103u)/10u;
}

uint8_t reach_cell(uint8_t x,uint8_t y) MINE_BANKED
{
    return x<ATLAS_COLS && y<ATLAS_ROWS ? cell(x,y) : NONE;
}

uint8_t reach_x(uint8_t h) MINE_BANKED
{
    return h<ATLAS_SIZE ? column(h) : NONE;
}

uint8_t reach_y(uint8_t h) MINE_BANKED
{
    return h<ATLAS_SIZE ? latitude(h) : NONE;
}

/* The Surveyor General assigns each outlying enterprise its own corridor.
 * Striding by five permutes twelve districts and is its own inverse. The
 * address is calculated both ways without a table in working memory. */
static uint8_t offset(void)
{
    return (uint8_t)(R.seed^(R.seed>>8))%12u;
}

static uint8_t remote_hex(uint8_t zone)
{
    uint16_t draw=(uint16_t)((R.seed+29u+zone*53u)*40503u);
    draw^=draw>>7;
    uint8_t dx=1u+(uint8_t)draw%3u;
    uint8_t dy=(uint8_t)(draw>>8);
    if (zone<4u) return cell(4u*zone+dx,1u+dy%3u);
    if (zone>=8u) return cell(4u*(zone-8u)+dx,9u+dy%3u);
    return cell((zone&1u) ? 12u+dx : dx,(zone<6u ? 4u : 7u)+(dy&1u));
}

uint8_t reach_hex(uint8_t n) MINE_BANKED
{
    if (n<PLACES) return R.posts[n];
    if (n>=STATIONS) return NONE;
    return remote_hex((uint8_t)((n-PLACES)*5u+offset())%12u);
}

uint8_t reach_node(uint8_t h) MINE_BANKED
{
    if (h<HEXES) return campaign_at(h);
    if (h>=ATLAS_SIZE) return NONE;
    uint8_t y=latitude(h),x=column(h),zone;
    if (y<4u || y>=9u) {
        if (x==16u) return NONE;
        zone=(x>>2)+(y>=9u ? 8u : 0u);
    } else zone=(y<6u ? 4u : 6u)+(x>=12u);
    if (remote_hex(zone)!=h) return NONE;
    return PLACES+(uint8_t)((12u+zone-offset())*5u)%12u;
}

/* Twelve successive choices keep the Orra in contact with the next
 * hex downstream. The headwater has six hexes of spare ground on each
 * side, so even an unbroken bend stays inside the paper. */
static uint8_t water(uint16_t draw,uint8_t y)
{
    static const uint8_t bits[]={0,1,1,2,1,2,2,3,1,2,2,3,2,3,3,4};
    uint8_t x=6u+(uint8_t)(draw>>12)%5u;
    draw&=(1u<<y)-1u;
    return x+bits[draw&15u]+bits[(draw>>4)&15u]+bits[draw>>8]-((y+1u)>>1);
}

uint8_t reach_terrain(uint8_t h) MINE_BANKED
{
    if (h>=ATLAS_SIZE) return NONE;
    uint8_t x=column(h),y=latitude(h);
    uint16_t draw=(uint16_t)((R.seed^0x316bu)*25173u+13849u);
    uint8_t river=water(draw,y);
    if (x==river) return RIVER;
    uint8_t salt=(uint8_t)((draw>>8)^draw);
    /* Wide veins make continuous ridges, estuary marshes and pine woods.
     * An independent fine grain leaves an occasional hamlet or fissure. */
    uint16_t part=(uint16_t)((h+1u)*40503u+draw);
    part^=part>>7;
    part=(uint16_t)(part*25173u);
    uint8_t grit=(uint8_t)(part^(part>>8));
    /* The high pit and the river parish survive even a very sparse
     * roll. Keep both on dry ground, within the edges of the paper. */
    if (y==1u+(draw&3u) && x==(river>8u ? river-5u : river+5u)) return RIFT;
    if (y==8u+((draw>>8)&3u) && x==(river>8u ? river-1u : river+1u)) return HAMLET;
    if ((grit&31u)==3u) return RIFT;
    if (!(grit&15u)) return HAMLET;
    if (y>=7u && (x+1u==river || x==river+1u)) return FEN;
    if (y<=1u && (grit&3u)) return CRAG;
    uint8_t strata=(uint8_t)((x+(salt&3u))>>2)+(uint8_t)((y+((salt>>2)&3u))>>2)*7u;
    static const uint8_t kinds[]={MOOR,CRAG,WOOD,ASHFIELD,WOOD,MOOR,FEN,CRAG};
    if (!(grit&7u)) return MOOR;
    return kinds[(strata*3u+(draw>>7)+(strata>>2))&7u];
}

uint8_t reach_seen(uint8_t h) MINE_BANKED
{
    if (h>=ATLAS_SIZE) return 0;
    const uint8_t *bits=R.found;
    if (h>=HEXES) { h-=HEXES; bits=R.outer; }
    return !!(bits[h>>3]&(1u<<(h&7u)));
}

uint8_t reach_charter(uint8_t station) MINE_BANKED
{
    if (station<PLACES || station>=STATIONS) return 0;
    station-=PLACES;
    return !!(R.contracts[station>>3]&(1u<<(station&7u)));
}

uint8_t reach_sane(void) MINE_BANKED
{
    if ((R.freight[0]&~R.contracts[0]) || (R.freight[1]&~R.contracts[1])) return 0;
    if ((R.contracts[1]&0xf0u) || (R.outer[23]&0xfcu)) return 0;
    for (uint8_t i=PLACES;i<STATIONS;++i)
        if (reach_charter(i) && !reach_seen(reach_hex(i))) return 0;
    return 1;
}
