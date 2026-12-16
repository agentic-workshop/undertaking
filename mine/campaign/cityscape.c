/* Saint Orra from the gasworks balloon. The city remains still while the
 * owner reads the map. A page change invalidates all cached street plates. */
#include <string.h>
#include "album.h"
#include "hal.h"
#include "streets.h"
#include "cityscape.h"
#include "cityplates.h"
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
#include "hours/shift_dial.h"
#define STREET_DIAL
#endif
#if defined(MINE_BANKED_ROM) && !defined(MINE_HOST)
#include <gb/gb.h>
/* HAL's fixed-bank copy checks STAT immediately before each store. */
void paint_panel_bytes(uint8_t count,uint8_t *target,const uint8_t *source);
#endif

enum { WIDTH=7, HEIGHT=5, TILE=8, PITCH=24, PICTURE=14,
       LOT_MASK=63, OWN=16, HALTED=32, SERVICE=64, RIVAL=128 };

/* On this 14-row plate the letterpress uses only lines 14..17. Share
 * the first ten printed rows with the current survey. The first byte
 * of each working line returns to zero before the compositor resumes. */
#define FRONTS ((uint8_t *)(void *)&U.printed)
#define EDGES (FRONTS+STREET_CELLS)
#define MARKS (EDGES+STREET_CELLS)
#define ORIGIN (MARKS[WIDTH*HEIGHT])
#define POSE (MARKS[WIDTH*HEIGHT+1u])
#define ROW(y) ((uint8_t *)(void *)&U.line+(uint16_t)(y)*40u)
#define ROUTE (*(StreetRoute *)(void *)(MARKS+WIDTH*HEIGHT+2))
typedef char FitsSurvey[2*STREET_CELLS+WIDTH*HEIGHT+2+sizeof(StreetRoute)<=10*sizeof(U.printed[0]) ? 1 : -1];
typedef char FitsView[STREET_COLS==13 && STREET_ROWS==11 && sizeof(U.line[0])==40 ? 1 : -1];

/* A visual lot uses six bits. The two remaining bits carry its dynasty.
 * EDGES keeps the compass mask and four independent properties. */
static void survey(uint8_t c)
{
    static const uint8_t kinds[]={
        0,0,0,LOT_PARK0,LOT_MARSH0,LOT_TERRACE0,LOT_GUILD0,
        LOT_MARKET0,LOT_WATCH0,LOT_QUAY0,LOT_EAST0
    };
    static const uint8_t bends[]={0,0,0,2,0,0,3,0,0,5,1,0,4,0,0,0};
    StreetTile t;
    street_tile(c,&t);
    uint8_t face;
    if (t.kind==ST_HALL) face=t.id;
    else if (t.kind==ST_CANAL) face=LOT_CANAL0+bends[t.river];
    else if (t.kind==ST_BRIDGE) face=LOT_BRIDGE0+(t.variant&1u);
    else if ((t.kind==ST_QUAY || t.kind==ST_AVENUE) && (t.roads&ST_E) &&
             (t.roads&(ST_N|ST_S)))
        face=t.roads==15u ? LOT_SQUARE : t.roads&ST_N ? LOT_NTURN : LOT_STURN;
    else if (t.kind==ST_QUAY && (t.roads&ST_E)) face=LOT_PORT0+t.variant;
    else if (t.kind==ST_QUAY && t.roads) face=LOT_WATERFRONT;
    else if (t.kind==ST_QUAY && t.variant==2u) {
        uint8_t quay=(c^(c>>1)^t.ward)%3u;
        face=quay==0 ? LOT_SLIP : quay==1u ? LOT_BOATHOUSE : LOT_QUAY2;
    } else if (t.kind==ST_AVENUE && !(t.roads&ST_E)) face=LOT_NORTH0+t.variant;
    else face=kinds[t.kind]+t.variant;
    /* Civic offices can confer a privilege but never host a service.
     * Use the same display bit for these mutually exclusive marks. */
    uint8_t active=face>=LOT_EXCHANGE && face<LOT_CANAL0 ? street_privilege(face) : t.active;
    FRONTS[c]=face|(t.ward<<6);
    EDGES[c]=t.roads|(t.held?OWN:0)|(t.stalled?HALTED:0)|
             (active?SERVICE:0)|(t.contested?RIVAL:0);
}

static uint8_t held_sides(uint8_t c)
{
    uint8_t rim=0;
    if (c<STREET_COLS || !(EDGES[c-STREET_COLS]&OWN)) rim|=ST_N;
    if (c%STREET_COLS==STREET_COLS-1 || !(EDGES[c+1u]&OWN)) rim|=ST_E;
    if (c>=STREET_CELLS-STREET_COLS || !(EDGES[c+STREET_COLS]&OWN)) rim|=ST_S;
    if (!(c%STREET_COLS) || !(EDGES[c-1u]&OWN)) rim|=ST_W;
    return rim;
}

/* Survey signs are temporary. The usual plan stays underneath and the
 * route is recalculated on every return from a deed or controller menu. */
static uint8_t towards(uint8_t here,uint8_t next)
{
    if (next+1u==here) return ST_W;
    if (here+1u==next) return ST_E;
    return here<next ? ST_S : ST_N;
}

static void plot(void)
{
    uint8_t last=ROUTE.from;
    for (uint8_t i=0;i<ROUTE.count;++i) {
        uint8_t c=ROUTE.lots[i],symbol=PLAN_GOAL;
        if (i+1u<ROUTE.count)
            symbol=PLAN_ROUTE0+(towards(c,last)|towards(c,ROUTE.lots[i+1u]));
        uint8_t *cell=ROW(1u+c/STREET_COLS)+1u+c%STREET_COLS;
        cell[0]=plan_ink[symbol][0];
        cell[20]=plan_ink[symbol][1];
        last=c;
    }
}

static void plan(uint8_t left)
{
    static const uint8_t ramp[]={6,4,3,2};
    uint8_t c=0;
    for (;c<STREET_CELLS;++c) survey(c);
    c=0;
    for (uint8_t y=0;y<STREET_ROWS;++y) {
        uint8_t *row=ROW(y+1u)+left;
        for (uint8_t x=0;x<STREET_COLS;++x,++c) {
            uint8_t n=FRONTS[c]&LOT_MASK,e=EDGES[c],symbol,ground=0;
            if (e&OWN) {
                symbol=(e&HALTED ? PLAN_STALLED0 : e&SERVICE ? PLAN_SERVICE0 :
                        n<WARDS ? PLAN_BASE0 : PLAN_HELD0)+held_sides(c);
            }
#ifdef MINE_HOURS
            else if (n==LOT_BANK) symbol=e&SERVICE ? PLAN_BANK_LIT : PLAN_BANK;
            else if (n==LOT_CLUB) symbol=e&SERVICE ? PLAN_CLUB_LIT : PLAN_CLUB;
#endif
            else if (e&SERVICE) symbol=PLAN_PRIVILEGE;
            else if (e&RIVAL) symbol=PLAN_BID;
            else if (n<WARDS) symbol=PLAN_WORKS;
            else if (n==LOT_EXCHANGE) symbol=PLAN_MART;
            else if (n<LOT_CANAL0) symbol=PLAN_CIVIC;
            else if (n<LOT_BRIDGE0) {
                symbol=PLAN_BEND0+n-LOT_CANAL0;
#ifdef MINE_HOURS
                if (c==ST_WELL_CELL) symbol=n==LOT_CANAL3 ? PLAN_WELL_E : PLAN_WELL_W;
                if (c==ST_CENTRAL_CELL) symbol=n==LOT_CANAL2 ? PLAN_CENTRAL_E : PLAN_CENTRAL_W;
#endif
            }
            else if (n<LOT_PARK0) symbol=PLAN_BRIDGE;
            else if (n>=LOT_MARSH0 && n<LOT_TERRACE0) symbol=PLAN_MARSH;
            else {
                ground=ramp[FRONTS[c]>>6];
                symbol=(e&15u) ? PLAN_ROAD0+(e&15u) : n<LOT_MARSH0 ? PLAN_BOWER :
                       n>=LOT_QUAY0 && n<LOT_EAST0 ? PLAN_QUAY : PLAN_COURT;
            }
            const uint8_t *ink=plan_ink[symbol];
            row[x]=ink[0];
            row[x+20u]=ground ? (ink[1]&8u)|ground : ink[1];
        }
    }
}

#ifdef MINE_HOURS
void cityscape_opening(void) MINE_BANKED
{
    cityscape_load(1u);
    plan(3u);
    const uint8_t *blank=plan_ink[PLAN_BLANK];
    for (uint8_t y=0;y<PICTURE;++y) {
        uint8_t *row=ROW(y);
        uint8_t edge=y && y<=STREET_ROWS ? 3u+STREET_COLS : 0u;
        memset(row,blank[0],3u);
        memset(row+20u,blank[1],3u);
        memset(row+edge,blank[0],20u-edge);
        memset(row+20u+edge,blank[1],20u-edge);
    }
    map_window_paint();
}
#endif

/* Sew adjoining channels, tram lines and House boundaries across the
 * alleys between blocks. The channel has no overland right of way. */
static uint8_t water(uint8_t n)
{
    static const uint8_t course[]={ST_N|ST_S,ST_E|ST_W,ST_N|ST_E,ST_E|ST_S,ST_S|ST_W,ST_W|ST_N,
                                   ST_N|ST_S,ST_N|ST_S};
    if (n==LOT_EXCHANGE) return ST_N|ST_S;
    return n>=LOT_CANAL0 && n<LOT_PARK0 ? course[n-LOT_CANAL0] : 0u;
}

static uint8_t lane(uint8_t c,uint8_t next,uint8_t side)
{
    uint8_t a=EDGES[c],b=EDGES[next],n=FRONTS[c]&LOT_MASK,m=FRONTS[next]&LOT_MASK;
    uint8_t canal=water(n)&side;
    if ((a^b)&OWN) {
        uint8_t gate=canal ? LANE_EW_WEIR0 : a&side ? LANE_EW_GATE0 : LANE_EW_BORDER0;
        return gate+!(a&OWN);
    }
    if (canal) return LANE_EW_RIVER;
    if (a&side) return LANE_EW_ROAD;
    if (water(n) || water(m)) return LANE_EW_QUAY;
    if (n>=LOT_MARSH0 && n<LOT_TERRACE0 && m>=LOT_MARSH0 && m<LOT_TERRACE0) return LANE_EW_PARK;
    if ((n>=LOT_PARK0 && n<LOT_TERRACE0) || (m>=LOT_PARK0 && m<LOT_TERRACE0)) return LANE_EW_TREE;
    return (n+m+c)&3u;
}

static uint8_t cross(uint8_t c)
{
    uint8_t n=(EDGES[c]&OWN ? 1u : 0u)|(EDGES[c+1u]&OWN ? 2u : 0u)|
              (EDGES[c+STREET_COLS+1u]&OWN ? 4u : 0u)|(EDGES[c+STREET_COLS]&OWN ? 8u : 0u);
    if (n) return n==15u ? CROSS_LIGHT : CROSS_JOIN0+n;
    uint8_t block=FRONTS[c]&LOT_MASK;
    if (block>=LOT_PARK0 && block<LOT_TERRACE0) return CROSS_POND;
    return (c+block)%5u;
}

/* One optional mark per lot, with room for a pair of sights on either
 * scanline. No action, timer or random draw is hidden in these ornaments. */
static uint8_t ornament(uint8_t c,uint8_t n)
{
#ifdef MINE_HOURS
    if (c==ST_WELL_CELL || c==ST_CENTRAL_CELL) return 0;
#endif
    uint8_t state=EDGES[c];
    if (state&HALTED) return PLATE_PAUSED;
    if (state&SERVICE) return state&OWN ? PLATE_SERVICE0 : PLATE_PRIVILEGE;
    if (state&OWN) return PLATE_FLAG0;
    if (state&RIVAL) return PLATE_BID;
    if (n<LOT_CANAL0) return PLATE_SEAL;
    if (n==LOT_CANAL0 && (c&1u)) return PLATE_BARGE;
    if (n<LOT_BRIDGE0) return PLATE_GLINT0;
    if (n>=LOT_GUILD0 && n<LOT_MARKET0) return PLATE_HAZE0;
    if (n>=LOT_EAST0 && (EDGES[c]&ST_E)) {
        if ((c&7u)==4u) return PLATE_TRAM;
        if ((c&3u)==1u) return PLATE_COAT0;
    }
    return 0;
}

static void detail(uint8_t origin)
{
    uint8_t c=origin;
    for (uint8_t y=0;y<HEIGHT;++y,c+=STREET_COLS-WIDTH) {
        for (uint8_t x=0;x<WIDTH;++x,++c)
            if (FRONTS[c]==NONE) survey(c);
    }
    c=origin;
    uint8_t slot=0;
    for (uint8_t y=0;y<HEIGHT;++y,c+=STREET_COLS-WIDTH) {
        uint8_t *t=ROW(y*3u);
        for (uint8_t x=0;x<WIDTH;++x,++c,t+=3) {
            uint8_t n=FRONTS[c]&LOT_MASK;
            const uint8_t *p=lot_ink[n];
#ifdef MINE_HOURS
            if (c==ST_WELL_CELL)
                p=shore_ink[n==LOT_CANAL3 ? SHORE_WELL_E : SHORE_WELL_W];
            if (c==ST_CENTRAL_CELL)
                p=shore_ink[n==LOT_CANAL2 ? SHORE_CENTRAL_E : SHORE_CENTRAL_W];
#endif
            t[0]=p[0];t[1]=p[1];t[40]=p[2];t[41]=p[3];
            t[20]=p[4];t[21]=p[5];t[60]=p[6];t[61]=p[7];
            MARKS[slot++]=ornament(c,n);
            if (x!=WIDTH-1) {
                p=lane_ink[lane(c,c+1u,ST_E)];
                t[2]=p[0];t[42]=p[1];t[22]=p[2];t[62]=p[3];
            }
            if (y!=HEIGHT-1) {
                p=lane_ink[LANE_NS_YARD+lane(c,c+STREET_COLS,ST_S)];
                t[80]=p[0];t[81]=p[1];t[100]=p[2];t[101]=p[3];
                if (x!=WIDTH-1) {
                    p=cross_ink[cross(c)];
                    t[82]=p[0];t[102]=p[1];
                }
            }
        }
    }
    for (uint8_t i=0;i<ROUTE.count;++i) {
        c=ROUTE.lots[i];
        uint8_t x=c%STREET_COLS-origin%STREET_COLS;
        uint8_t y=c/STREET_COLS-origin/STREET_COLS;
        if (x<WIDTH && y<HEIGHT)
            MARKS[y*WIDTH+x]=i+1u==ROUTE.count ? PLATE_FINIAL0 : PLATE_TACK0;
    }
}

static uint8_t start(uint8_t pos,uint8_t half)
{
    if (pos<=half) return 0;
    return pos>6u+half ? 6u : pos-half;
}

static void decorate(uint8_t beat)
{
    uint8_t i=0;
    for (uint8_t y=0;y<HEIGHT;++y) {
        for (uint8_t x=0;x<WIDTH;++x,++i) {
            uint8_t plate=MARKS[i];
            if (!plate) { hal_hide_sprite(4u+i); continue; }
            uint8_t sx=x*PITCH,sy=y*PITCH,phase=(beat+i)&1u;
            if (plate==PLATE_TACK0 || plate==PLATE_FINIAL0) {
                sx+=4u;
                sy+=3u;
                if (phase) plate+=PLATE_TACK1-PLATE_TACK0;
            } else if (plate==PLATE_HAZE0) {
                sx+=6u;
                if (y) sy-=6u;
                plate+=phase;
            } else if (plate==PLATE_BARGE) {
                sx+=4u; sy+=phase ? 4u : 5u;
            } else if (plate==PLATE_GLINT0) {
                sx+=4u; sy+=4u; plate+=phase;
            } else if (plate==PLATE_TRAM) {
                sx+=4u;
                sy+=3u;
            } else if (plate==PLATE_COAT0) {
                uint8_t shift=(beat+i)&7u;
                sx+=shift<4u ? shift*3u : 21u-shift*3u;
                sy+=1u;
                plate+=phase;
            } else {
                /* Put active marks between the sights. Seal and flag finials
                 * ride higher on the corner of the roof. */
                sx+=plate==PLATE_FLAG0 || plate==PLATE_SEAL ? (x==WIDTH-1 ? 7u : 11u) : 5u;
                if (y) sy-=3u;
                if (plate==PLATE_FLAG0 || plate==PLATE_SERVICE0) plate+=phase;
            }
#ifdef STREET_DIAL
            if (sy<24u && (ORIGIN&128u ? sx<24u : sx>128u)) {
                hal_hide_sprite(4u+i);
                continue;
            }
#endif
            hal_sprite(4u+i,sx+8u,sy+16u,plate,plate_palette[plate-PLATE_SIGHT0]);
        }
    }
}

void cityscape_point(void) MINE_BANKED
{
    uint8_t x=U.city%STREET_COLS,y=U.city/STREET_COLS,beat=U.frame>>4;
    uint8_t r=U.overlay ? 7 : 10,tile=PLATE_SIGHT0+(beat&1u);
    if (U.overlay) {
        x=x*TILE+12u; y=y*TILE+12u;
    } else {
        x=(x-start(x,3))*PITCH+8u;
        y=(y-start(y,2))*PITCH+8u;
        if (POSE!=beat) {
            POSE=beat;
            decorate(beat);
        }
    }
    hal_sprite(0,x+8u-r,y+16u-r,tile,1u);
    hal_sprite(1,x+r,y+16u-r,tile,1u|0x20u);
    hal_sprite(2,x+8u-r,y+8u+r,tile,1u|0x40u);
    hal_sprite(3,x+r,y+8u+r,tile,1u|0x60u);
}

void cityscape_draw(uint8_t partial) MINE_BANKED
{
    if (partial && U.overlay) return;
    uint8_t left=start(U.city%STREET_COLS,3),top=start(U.city/STREET_COLS,2);
    uint8_t origin=left+top*STREET_COLS;
#ifdef STREET_DIAL
    /* The plan reserves the upper right in its legend. On the street
     * plate a corner lot can be selected, so move to the opposite side.
     * The greatest legal origin is 84. The high bit tags the corner. */
    uint8_t aside=!U.overlay && U.city%STREET_COLS-left==6u && U.city/STREET_COLS==top;
    uint8_t tag=origin|(aside ? 128u : 0u);
    if (partial && tag==ORIGIN) return;
#else
    if (partial && origin==ORIGIN) return;
#endif
    if (!partial) {
        cityscape_load(U.overlay);
        memset(FRONTS,NONE,STREET_CELLS);
        ROUTE.count=0;
        if (U.depth && U.back[U.depth-1u].page==PG_APPROACH)
            street_approach(U.back[U.depth-1u].ref,&ROUTE);
    }
#ifdef STREET_DIAL
    ORIGIN=tag;
#else
    ORIGIN=origin;
#endif
    POSE=NONE;
    if (U.overlay) {
        plan(1u);
        plot();
    } else detail(origin);
#ifdef STREET_DIAL
    shift_dial_map(aside ? 0u : DIAL_COLUMN);
#endif
    if (partial) {
        /* Publish the pointer and the first visible row together. The
         * rendered rows are complete before touching either map plane. */
        hal_hold_sprites();
        cityscape_point();
        hal_view(0,0,0);
        while (mine_view_pending) { }
    }
    map_window_paint();
}

/* Both maps are fixed 20-column windows. Starting in VBlank, copy each
 * pair of planes in succession, always ahead of its first visible line.
 * A series of general set_win_tiles calls can overtake the raster. */
void map_window_paint(void) MINE_BANKED
{
    uint8_t *r=ROW(0);
#if defined(MINE_BANKED_ROM) && !defined(MINE_HOST)
    uint8_t *out=(uint8_t *)0x9c00u;
    uint8_t bank=VBK_REG;
    for (uint8_t y=0;y<PICTURE;++y,r+=40u,out+=32u) {
        VBK_REG=1;
        paint_panel_bytes(20u,out,r+20u);
        VBK_REG=0;
        paint_panel_bytes(20u,out,r);
        r[0]=0;
    }
    VBK_REG=bank;
#else
    for (uint8_t y=0;y<PICTURE;++y,r+=40u) {
        hal_window_row(0,y,20u,r,r+20u);
        r[0]=0;
    }
#endif
}
