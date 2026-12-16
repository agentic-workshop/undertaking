/* Two plates of one odd-row survey. No display-space coordinates
 * enter the signed deed. Pixels are all laid down in the native
 * tile map. A pan moves tile references, never the pattern books. */
#include <string.h>
#include "album.h"
#include "atlas.h"
#include "cityscape.h"
#include "reach.h"
#include "rail.h"
#include "hal.h"
#include "atlas_ink.inc"
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
#include "hours/shift_dial.h"
#define CHART_DIAL
static uint8_t map_x(uint8_t x,uint8_t y);
static uint8_t map_y(uint8_t y);
#endif

enum {
    NW=1, NE=2, WEST=4, EAST=8, SW=16, SE=32, TRACK=63,
    TERMINAL=64, EXPLORED=128, FLIP_X=32, FLIP_Y=64,
    COPPER=7, BANK_ONE=8, CURSOR=16, ANCHOR=18, OWNED=19, ALARM=20,
    CHECK=21, HERE=22, ENGINE=23, BEAD=25, HALT=27, FIRST_FLAG=7
};

/* Printed text for rows 0..9 has no live characters while the atlas
 * covers 14 rows. Reuse those bytes for the rail marks, two terrain
 * nibbles per byte and the location of the night train. The first
 * two bytes are the horizontal origin in half-hexes and top course. */
typedef struct {
    uint8_t left,top,x,y,home,anchor,target,front,flags,total;
    uint8_t length,reverse,step,frame,phase;
    uint8_t station[STATIONS],rails[ATLAS_SIZE],ground[(ATLAS_SIZE+1)/2],train[RAIL_PATH];
    uint8_t stops[(STATIONS+7)/8],lens;
#ifdef CHART_DIAL
    uint8_t dial;
#endif
} Chart;
#define C (*(Chart *)(void *)U.printed)
#define draft (house_video.line)
typedef char StampFits[sizeof(Chart)<=10u*sizeof U.printed[0] &&
    sizeof U.line[0]==40u && sizeof house_video.line>=ATLAS_SIZE &&
    ATLAS_COLS==17 && ATLAS_ROWS==13 && STATIONS==20 &&
    2*RAIL_PATH<=87 ? 1 : -1];
#ifdef CHART_DIAL
typedef char ChartDialFits[2*RAIL_PATH<=DIAL_TILE && AT_CAMEO<=256u+DIAL_TILE ? 1 : -1];
static uint8_t behind_clock(uint8_t x,uint8_t y)
{
    return y<28u && (C.dial ? x>132u : x<28u);
}
#endif

/* Record marks in row order, independently of the historic addresses
 * in the old survey. The actual terrain is always the same one used
 * by the surveyor and quoted by the railway contractor. */
static uint8_t spot(uint8_t h)
{
    return 17u*reach_y(h)+reach_x(h);
}

static uint8_t ground(uint8_t pos)
{
    uint8_t *n=C.ground+(pos>>1);
    uint8_t type=pos&1u ? *n>>4 : *n&15u;
    if (!type) {
        uint8_t h=reach_cell(pos%17u,pos/17u);
        if (reach_seen(h)) C.rails[pos]|=EXPLORED;
        type=1u+reach_terrain(h);
        *n|=(pos&1u ? type<<4 : type);
    }
    return type-1u;
}

static uint8_t station(uint8_t pos)
{
    if (C.rails[pos]&TERMINAL)
        for (uint8_t i=0;i<STATIONS;++i) if (C.station[i]==pos) return i;
    return NONE;
}

static uint8_t shown(uint8_t x,uint8_t y)
{
    uint8_t u=2u*x+(y&1u)-C.left;
    uint8_t v=y-C.top;
    return u<9u && v<4u;
}

/* Each edge is printed at both ends. A through train may cross other
 * lines, but the renderer never invents a connecting station. Follow
 * a complete purchased route with preference for a line in view. */
static uint8_t trace(uint8_t a,uint8_t b,uint8_t preview,uint8_t best)
{
    uint8_t x[RAIL_PATH],y[RAIL_PATH],score=0;
    uint8_t n=rail_trace(a,b,x,y);
    uint8_t *map=preview ? draft : C.rails;
    for (uint8_t i=0;i<n;++i) {
        if (!preview && shown(x[i],y[i])) ++score;
        if (i) {
            uint8_t from=17u*y[i-1u]+x[i-1u],to=17u*y[i]+x[i];
            uint8_t east=2u*x[i]+(y[i]&1u)>2u*x[i-1u]+(y[i-1u]&1u);
            if (y[i]==y[i-1u]) {
                map[from]|=east ? EAST : WEST;
                map[to]|=east ? WEST : EAST;
            } else if (y[i]>y[i-1u]) {
                map[from]|=east ? SE : SW;
                map[to]|=east ? NW : NE;
            } else {
                map[from]|=east ? NE : NW;
                map[to]|=east ? SW : SE;
            }
        }
    }
    if (preview && U.page==PG_TRACE) {
        /* The terrain survey always starts at the lower station number.
         * Send a light from the named departure, even on a reverse leg. */
        for (uint8_t i=0;i<n;++i) {
            uint8_t j=a<b ? i : n-1u-i;
            C.train[i]=17u*y[j]+x[j];
        }
        C.length=n;
        C.step=C.phase=C.reverse=0;
    } else if (!preview && (score>best || !C.length)) {
        for (uint8_t i=0;i<n;++i) C.train[i]=17u*y[i]+x[i];
        C.length=n;
        return score;
    }
    return best;
}

static void survey(void)
{
    memset(C.stops,0,sizeof C.stops);
    for (uint8_t i=0;i<STATIONS;++i) {
        uint8_t pos=spot(reach_hex(i));
        C.station[i]=pos;
        C.rails[pos]=TERMINAL;
    }
    C.home=spot(R.home);
    C.total=rail_count();
    uint8_t remain=C.total,edge=0,score=0;
    for (uint8_t b=1;b<STATIONS && remain;++b) {
        for (uint8_t a=0;a<b;++a,++edge) {
            if (R.rail[edge>>3]&(1u<<(edge&7u))) {
                C.stops[a>>3]|=1u<<(a&7u);
                C.stops[b>>3]|=1u<<(b&7u);
                score=trace(a,b,0,score);
                --remain;
            }
        }
    }
}

static uint8_t halt(uint8_t stop)
{
    return stop<STATIONS && (C.stops[stop>>3]&(1u<<(stop&7u)));
}

/* One area of the open page for each plane of the window. Prepare
 * both completely before showing the next camera position. */
static uint8_t *strip(uint8_t row)
{
    return (uint8_t *)U.line[row];
}

static void etch(uint8_t *row,uint8_t x,uint16_t id,uint8_t ink)
{
    if (x>=20u) return;
    row[x]=(uint8_t)id;
    row[x+20u]=ink|(id>255u ? BANK_ONE : 0u);
}

static void rule(void)
{
    static const uint8_t fig[20]={0,10,10,10,9,1,1,1,3,10,1,1,1,1,9,10,5,10,7,0};
    uint8_t *r=strip(0);
    for (uint8_t i=0;i<20u;++i) {
        r[i]=AT_TOOLS+fig[i];
        r[i+20u]=0;
    }
#ifdef CHART_DIAL
    /* Keep the address, track total and A+B legend between both corners. */
    r[1]=r[2]=AT_TOOLS+1u;
    r[3]=10u+C.y;
    r[4]=(C.x+1u)/10u;
    r[5]=(C.x+1u)%10u;
#else
    r[1]=10u+C.y;
    r[2]=(C.x+1u)/10u;
    r[3]=(C.x+1u)%10u;
#endif
    uint8_t at=C.total>=100u ? 8u : 9u;
    r[at-2u]=AT_TOOLS+2u;
    r[at-1u]=AT_TOOLS+3u;
    if (C.anchor!=NONE) {
        r[at+19u]=6;
        if (U.page!=PG_TRACE && C.target!=NONE && rail_linked(C.anchor,C.target)) {
            r[at-1u]=AT_TOOLS+4u;
            r[at+19u]=5;
        }
    }
    if (C.total>=100u) r[at++]=1;
    if (C.total>=10u) r[at++]=C.total/10u%10u;
    r[at++]=C.total%10u;
    r[at]=AT_TOOLS+2u;
#ifdef CHART_DIAL
    r[13]=10;
    r[14]=AT_TOOLS+5u;
    r[15]=11;
    r[16]=AT_TOOLS+7u+U.overlay;
    r[17]=r[18]=AT_TOOLS+1u;
#else
    r[15]=10;
    r[17]=11;
    if (U.overlay) ++r[18];
#endif
}

/* A single vertical meander. For the lower and upper bend we need
 * only ask whether the river is on the east side of this hex. */
static uint8_t bends(uint8_t pos)
{
    uint8_t r=pos/17u,x=pos%17u;
    uint8_t east=pos+(r&1u);
    if (x==16u && (r&1u)) return 0;
    uint8_t up=!r || ground(east-17u)==RIVER;
    uint8_t down=r==12u || ground(east+17u)==RIVER;
    return up+2u*down;
}

static uint8_t owned(uint8_t node)
{
    if (node<DISTRICT) return R.site[node].owned;
    return node<STATIONS && node>=PLACES && reach_charter(node);
}

static uint8_t froth(uint8_t pos)
{
    return terrain_details[(uint8_t)(pos+R.seed)]^(R.seed>>8);
}

static uint8_t edge(uint8_t pos,uint8_t bit)
{
    return ((C.rails[pos]&bit) ? 1u : 0u) | ((draft[pos]&bit) ? 2u : 0u);
}

/* While comparing two stops, print the rest of the network in slate.
 * The selected line stays legible even with all 190 deeds in force. */
static uint8_t rail_ink(uint8_t state)
{
    return C.target==NONE || (state&2u) ? COPPER : 3u;
}

/* One prow is shared by two hexes. All 10 half-hex segments meet on
 * tile boundaries, including the cut-off cells on the outer margins. */
static const uint8_t tone[8]={1,1,3,4,2,4,2,6};
static void course(uint8_t row,uint8_t *p)
{
    for (uint8_t j=0;j<10u;++j) {
        uint8_t z=C.left+j,east=(row^z)&1u;
        uint8_t col=(uint8_t)(z-(row&1u))>>1;
        uint8_t up=(uint8_t)(z-((row&1u)^1u))>>1;
        uint8_t ink=3,id=AT_BRAE+2u;
        uint8_t pos=row*17u+col;
        if (col<17u && row<13u) {
            uint8_t line=edge(pos,east ? NE : NW);
            uint8_t ground_now=ground(pos);
            if (line) {
                ink=rail_ink(line);
                id=AT_RAIL_CAP+(line-1u)*2u;
            } else if (ground_now==RIVER && (!row ||
                    (up<17u && ground((row-1u)*17u+up)==RIVER))) {
                id=AT_WEIR;
                ink=4;
            } else {
                uint8_t above=(!row || up>=17u) ? NONE : ground((row-1u)*17u+up);
                uint8_t heath=ground_now<2u;
                uint8_t heath_above=above<2u;
                ink=tone[ground_now];
                if (heath || heath_above) {
                    ink=1;
                    id=AT_BRAE+2u*(heath ? (heath_above ? 0u : 3u) : 2u);
                } else if (ground_now==RIVER) ink=tone[above==NONE ? FEN : above];
                else if (froth(pos)&4u) id=AT_BRAE+8u;
            }
        }
        uint8_t ax=2u*j;
        p[ax]=id+!east;
        p[ax+1u]=id+east;
        p[ax+20u]=p[ax+21u]=ink|(east ? 0u : FLIP_X);
    }
}

// Quarter-turns of the same switch tile let an east-west railway
// divide under a mountain pass. The station itself always sits on top.
static void switch_tile(uint8_t *row,uint8_t x,uint8_t line,uint8_t turn,uint8_t flip)
{
    etch(row,x,AT_RAIL_EYE+line+turn*4u,rail_ink(line|turn)|flip);
}

static void slopes(uint8_t *a,uint8_t *b,uint8_t x,uint8_t kind,uint8_t rise,
                   uint8_t crossed,uint8_t mirror)
{
    uint8_t ink=tone[kind],tile=AT_SLOPE+kind*4u+2u*rise;
    if (crossed) {
        tile=AT_RAIL_END+2u*(crossed-1u);
        ink=rail_ink(crossed);
    }
    etch(a,x,tile,ink|mirror);
    etch(b,x,tile+1u,ink|mirror);
}

static void flag(uint8_t cx,uint8_t cy,uint8_t pos,uint8_t stop)
{
#ifdef CHART_DIAL
    if (behind_clock(cx+7u,cy+5u)) return;
#endif
    uint8_t id,pal,stop_here=halt(stop);
    if (owned(stop)) {
        if (stop<DISTRICT && R.site[stop].known.fault) { id=stop_here ? HALT+2u : ALARM; pal=5; }
        else { id=stop_here ? HALT+1u : OWNED; pal=4; }
    } else if (stop_here) {
        id=HALT;
        pal=3;
    } else if (C.rails[pos]&EXPLORED) {
        id=CHECK;
        pal=3;
    } else return;
    hal_sprite(FIRST_FLAG+C.flags,cx+11u,cy+17u,id,pal);
    ++C.flags;
}

static void panorama(uint8_t pos,uint8_t x,uint8_t y)
{
    uint8_t *a=strip(y);
    uint8_t *b=strip(y+1u);
    if (pos==NONE) {
        uint8_t start=x==18u ? 18u : 0u;
        uint8_t ink=x==18u ? FLIP_X : 0;
        for (uint8_t i=0;i<2u;++i) {
            uint8_t stamp=AT_EDGE+((i==0u)==(start==0u));
            etch(a,start+i,stamp,ink);etch(b,start+i,stamp,ink|FLIP_Y);
        }
        return;
    }
    uint8_t kind=ground(pos),v=froth(pos),stop=station(pos);
    uint8_t left=edge(pos,WEST),right=edge(pos,EAST);
    slopes(a,b,x,kind,(v>>3)&1u,left,0);
    slopes(a,b,x+3u,kind,(v>>5)&1u,right,FLIP_X);
    if (stop==NONE && ((C.rails[pos]|draft[pos])&TRACK)) {
        switch_tile(a,x+1u,left,edge(pos,NW),FLIP_X);
        switch_tile(a,x+2u,right,edge(pos,NE),0);
        switch_tile(b,x+1u,left,edge(pos,SW),FLIP_X|FLIP_Y);
        switch_tile(b,x+2u,right,edge(pos,SE),FLIP_Y);
    } else if (stop==NONE) {
        uint8_t variant=kind==RIVER ? bends(pos) : (v&3u);
        uint16_t first=AT_LAND+16u*kind+4u*variant;
        if (!(v&28u) && kind!=RIVER && kind!=HAMLET) {
            static const uint8_t cameo[]={0,4,8,0,12,16,0,20};
#ifdef MINE_HOURS
            first=SURVEY_CAMEOS+cameo[kind];
#else
            first=AT_CAMEO+cameo[kind];
#endif
        }
        uint8_t ink=tone[kind];
        if (kind==HAMLET) ink=3;
        uint8_t flip=kind!=RIVER && (v&128u);
        if (flip) ink|=FLIP_X;
        etch(a,x+1u,first+flip,ink);etch(a,x+2u,first+!flip,ink);
        etch(b,x+1u,first+2u+flip,ink);etch(b,x+2u,first+2u+!flip,ink);
    } else {
        uint8_t at=stop*4u;
        const uint8_t *ink=station_inks+at;
        uint16_t first=AT_STOP+at;
        etch(a,x+1u,first,ink[0]);etch(a,x+2u,first+1u,ink[1]);
        etch(b,x+1u,first+2u,ink[2]);etch(b,x+2u,first+3u,ink[3]);
    }
    if (x<=16u) flag(x*8u+16u,y*8u+8u,pos,stop);
}

static void unfurl(void)
{
    C.flags=0;
    uint8_t sy=1u;
    for (uint8_t dy=0;dy<4u;++dy) {
        uint8_t y=C.top+dy;
        course(y,strip(sy));
        uint8_t z=C.left-(y&1u);
        uint8_t x=z>>1;
        if (z==255u) x=255u;
        uint8_t first=(z&1u) ? 254u : 0u;
        do {
            panorama(x>=17u ? NONE : y*17u+x,first,sy+1u);
            first+=4u;
            ++x;
        } while(first<20u);
        sy+=3u;
    }
    course(C.top+4u,strip(sy));
    for (uint8_t i=C.flags;i<20u;++i) hal_hide_sprite(FIRST_FLAG+i);
}

static uint8_t mirror(uint8_t stroke)
{
    return ((stroke&21u)<<1)|((stroke&42u)>>1);
}

static uint8_t miniature(uint8_t stop)
{
    static const uint8_t small[STATIONS]={0,0,0,1,2,3,4,5,6,6,6,7,7,7,8,8,8,9,9,9};
    return AT_STATION+small[stop];
}

/* The full chart has exactly one tile per hex, alternating a half-
 * tile impression on each side. The neighbouring rows meet at a
 * common rail end even where a line crosses the centre of the river. */
static void fold(void)
{
    C.front=C.front ? 0u : RAIL_PATH;
    uint8_t strike=C.front,pos=0;
    for (uint8_t y=0;y<13u;++y) {
        uint8_t flip=(y&1u) ? 0 : FLIP_X;
        uint8_t *row=strip(y+1u);
        etch(row,0,AT_MARGIN,0);
        etch(row,19u,AT_MARGIN,FLIP_X);
        etch(row,flip ? 18u : 1u,AT_MARGIN+3u,3);
        for (uint8_t x=0;x<17u;++x,++pos) {
            uint8_t kind=ground(pos),id,ink;
            uint8_t line=C.rails[pos]&TRACK,proposal=draft[pos],stop=station(pos);
            if (line || proposal) {
                if (flip) { line=mirror(line); proposal=mirror(proposal); }
                ink=rail_ink(proposal ? 2u : 1u);
                id=AT_GRID+line;
                if (stop<STATIONS) {
                    id+=halt(stop) ? 64u : 128u;
                    if (C.anchor<STATIONS && C.target==NONE && stop!=C.anchor &&
                        halt(stop) && !rail_linked(C.anchor,stop)) ink=3;
                }
                if (proposal) {
                    atlas_project(strike,id,proposal);
                    id=strike++;
                    ink|=BANK_ONE;
                }
            } else if (stop<STATIONS) {
                id=miniature(stop);
                ink=owned(stop) ? 6 : stop==CITY ? 0 : 5;
                if (stop<DISTRICT && R.site[stop].known.fault) ink=2;
            } else if (kind==RIVER) {
                id=AT_LOWLAND+8u+(bends(pos)^(flip ? 3u : 0u));
                ink=4;
            } else {
                ink=tone[kind];
                id=AT_LOWLAND+kind;
                if (C.rails[pos]&EXPLORED) { id=AT_STATION+10u; ink=6; }
            }
            etch(row,x+1u+(y&1u),id,ink|flip);
        }
    }
}

static uint8_t camera(uint8_t partial)
{
    C.x=reach_x(R.focus);
    C.y=reach_y(R.focus);
    uint8_t u=2u*C.x+(C.y&1u),v=C.y;
    if (!partial) {
        C.left=u<4u ? 0u : u>29u ? 25u : u-4u;
        C.top=v<1u ? 0u : v>10u ? 9u : v-1u;
        return 1;
    }
    if (U.overlay || shown(C.x,C.y)) return 0;
    if (u<C.left) C.left=u;
    else if (u>C.left+8u) C.left=u-8u;
    if (v<C.top) C.top=v;
    else if (v>C.top+3u) C.top=v-3u;
    return 1;
}

void atlas_draw(uint8_t partial) MINE_BANKED
{
    uint8_t paint=camera(partial);
    if (!partial) {
        /* A+B changes the lens and B cancels a draft. Neither runs
         * a shift or visits another page. Keep the exact survey and
         * train position instead of tracing up to 190 lines again.
         * Every return from an order book starts a fresh survey. */
        uint8_t same=U.first==3u && (U.last_page==PG_WORLD || U.last_page==PG_TRACE);
        if (!same || C.lens!=U.overlay) atlas_load(U.overlay);
        C.lens=U.overlay;
        C.front=C.frame=C.flags=0;
        if (!same) {
            C.length=C.phase=C.step=C.reverse=0;
            memset(C.rails,0,sizeof C.rails);
            memset(C.ground,0,sizeof C.ground);
            survey();
        }
    }
    uint8_t target=U.anchor<STATIONS ? station(C.y*17u+C.x) : NONE;
    if (target==U.anchor) target=NONE;
    if (U.anchor!=C.anchor || target!=C.target) paint=1;
    C.target=target;
    C.anchor=U.anchor;
#ifdef CHART_DIAL
    uint8_t dial=map_x(C.x,C.y)>=124u && map_y(C.y)<36u ? 0u : DIAL_COLUMN;
    if (C.dial!=dial) { paint=1; C.dial=dial; }
#endif
    rule();
    if (partial) hal_hold_sprites();
    if (paint) {
        memset(draft,0,ATLAS_SIZE);
        if (target!=NONE) trace(C.anchor,target,1,0);
        if (U.overlay) fold();
        else unfurl();
#ifdef CHART_DIAL
        shift_dial_map(C.dial);
#endif
    }
    if (partial) {
        /* Even a cursor-only move changes the first LCD row. Latch
         * the reticle and the address together in the same VBlank. */
        atlas_point();
        hal_view(0,0,0);
        /* An interrupt can already have committed the new objects
         * before hal_view returns. Wait for that exact commit, not a
         * second VBlank with the old map under the new station flags. */
        while (mine_view_pending) { }
    }
    if (paint) {
        map_window_paint();
    } else {
#ifdef CHART_DIAL
        hal_window_row(3,0,3,strip(0)+3u,0);
#else
        hal_window_row(1,0,3,strip(0)+1u,0);
#endif
        U.line[0][0]=0;
    }
}

static uint8_t map_x(uint8_t x,uint8_t y)
{
    return U.overlay ? 14u+8u*x+4u*(y&1u) : 16u*(2u*x+(y&1u)+1u-C.left);
}

static uint8_t map_y(uint8_t y)
{
    return U.overlay ? 12u+8u*y : 24u*(y-C.top+1u);
}

static void pointer(uint8_t pos,uint8_t index,uint8_t id,uint8_t pal)
{
    uint8_t x=pos%17u,y=pos/17u;
#ifdef CHART_DIAL
    if (behind_clock(map_x(x,y),map_y(y)-(U.overlay ? 0u : 10u))) {
        hal_hide_sprite(index);
        return;
    }
#endif
    if (!U.overlay && !shown(x,y)) hal_hide_sprite(index);
    else if (U.overlay) hal_sprite(index,map_x(x,y)+4u,map_y(y)+12u,BEAD,pal);
    else hal_sprite(index,map_x(x,y)+4u,map_y(y)+2u,id,pal);
}

static void express(void)
{
    if (C.length<2u) return;
    uint8_t surveyor=U.page==PG_TRACE;
    if (C.target!=NONE && !surveyor) { hal_hide_sprite(6); return; }
    if (C.frame!=(U.frame>>2)) {
        C.frame=U.frame>>2;
        C.phase+=surveyor ? 4u : 1u;
        if (C.phase>=16u) {
            C.phase=0;
            C.step+=C.reverse ? -1 : 1;
            if (surveyor) {
                if (C.step+1u==C.length) C.step=0;
            } else if (!C.step || C.step+1u==C.length) C.reverse^=1u;
        }
    }
    uint8_t a=C.train[C.step],b=C.train[C.reverse ? C.step-1u : C.step+1u];
    uint8_t y=a/17u,v=b/17u,x=a%17u,u=b%17u;
    if (!U.overlay && !shown(x,y) && !shown(u,v)) { hal_hide_sprite(6); return; }
    uint8_t cx=map_x(x,y),cy=map_y(y);
    int8_t dx=map_x(u,v)-cx,dy=map_y(v)-cy;
    cx+=((int16_t)dx*C.phase)>>4;
    cy+=((int16_t)dy*C.phase)>>4;
    if (cx>=160u || cy<12u || cy>108u) { hal_hide_sprite(6); return; }
#ifdef CHART_DIAL
    if (behind_clock(cx,cy)) { hal_hide_sprite(6); return; }
#endif
    uint8_t tile=U.overlay || surveyor ? BEAD+1u : ENGINE+((U.frame>>3)&1u);
    hal_sprite(6,cx+4u,cy+12u,tile,(dx<0 ? FLIP_X : 0u)|3u);
}

void atlas_point(void) MINE_BANKED
{
    uint8_t x=map_x(C.x,C.y),y=map_y(C.y);
    uint8_t k=(U.frame>>5)&1u;
    if (U.overlay) {
        hal_sprite(0,x+4u,y+12u,CURSOR+k,3);
    } else {
        uint8_t r=11u+k;
        hal_sprite(0,x+8u-r,y+16u-r,0,0);
        hal_sprite(1,x+r,y+16u-r,0,FLIP_X);
        hal_sprite(2,x+8u-r,y+8u+r,0,FLIP_Y);
        hal_sprite(3,x+r,y+8u+r,0,FLIP_X|FLIP_Y);
    }
    if (C.anchor<STATIONS && C.station[C.anchor]==C.home) hal_hide_sprite(4);
    else pointer(C.home,4,HERE,4);
    if (C.anchor<STATIONS) pointer(C.station[C.anchor],5,ANCHOR,3);
    else hal_hide_sprite(5);
    express();
}
