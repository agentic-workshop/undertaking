/* ONO-112. Run both production atlas banks against a small host display.
 * All assertions use the published tiles, object table and rail geometry.
 * No read of the renderer's private camera or work buffers is needed. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "atlas.h"
#include "cityscape.h"
#include "hal.h"
#include "rail.h"
#include "reach.h"
#define ATLAS_PLATES
#include "atlas_ink.inc"

Album album;
HouseVideo house_video;
volatile uint8_t mine_view_pending;

enum { WIDTH=20, HEIGHT=14, FLIP=32, VBK=8, INK=7, WALK=2, CHANGE=3 };
typedef struct {
    uint8_t tile[HEIGHT][WIDTH],attr[HEIGHT][WIDTH];
} Window;
typedef struct {
    uint8_t x,y,tile,attr;
} Sprite;
static Sprite oam[40];
static Window screen;
static uint8_t patterns[512][16],loaded[512],visible[2*RAIL_PATH];
static uint8_t post[ATLAS_SIZE],stop[STATIONS],track[ATLAS_SIZE],proposal[ATLAS_SIZE];
static int left,top,partial;
static unsigned views,overlaps,pins,rings,passing,peak,total,flags;

/* Reserve bank-one pattern 87 onwards for the loading seal and type.
 * A live quote must stay untouched until the whole next one is ready. */
void hal_zoom_bg_pattern(uint8_t bank,uint8_t first,uint8_t n,const uint8_t *bytes)
{
    unsigned at=bank*256u+first;
    assert(n && bank<=1 && first+n<=(bank ? 87 : 256));
    if (bank && U.overlay) {
        assert(n==1 && first<sizeof visible);
        assert(!partial || !visible[first]);
    } else {
        assert(!partial);
        const uint8_t *book=U.overlay ? survey_fold : survey_face;
        unsigned length=U.overlay ? sizeof survey_fold : sizeof survey_face;
        assert((at+n)*16u<=length);
        assert(!memcmp(bytes,book+at*16u,n*16u));
    }
    memcpy(patterns[at],bytes,n*16u);
    memset(loaded+at,1,n);
}

void hal_bg_palettes(uint8_t n,const uint16_t *ink)
{
    assert(n==8 && !memcmp(ink,survey_inks,sizeof survey_inks));
}

void hal_obj_palette(uint8_t id,const uint16_t *ink)
{
    assert(id>=3 && id<=5 && !memcmp(ink,survey_lamps+(id-3)*4,8));
}

void hal_extra_obj(uint8_t first,uint8_t n,const uint8_t *bytes)
{
    assert(first==16 && n*16u==sizeof survey_objects && first+n<=128);
    assert(!memcmp(bytes,survey_objects,sizeof survey_objects));
}

void hal_sprite(uint8_t i,uint8_t x,uint8_t y,uint8_t tile,uint8_t attr)
{
    assert(i<40 && x<168 && y<=120 && !(attr&0x88u));
    assert(!tile || (tile>=16 && tile<16+sizeof survey_objects/16));
    oam[i]=(Sprite){x,y,tile,attr};
}

void hal_hide_sprite(uint8_t i)
{
    assert(i<40);
    oam[i].y=0;
}

void hal_hold_sprites(void) {}
void hal_view(uint8_t x,uint8_t y,uint8_t phase) { assert(!x && !y && !phase); }

void hal_window_row(uint8_t x,uint8_t y,uint8_t n,const uint8_t *tile,const uint8_t *attr)
{
    assert(x+n<=WIDTH && y<HEIGHT && tile);
    memcpy(screen.tile[y]+x,tile,n);
    if (attr) memcpy(screen.attr[y]+x,attr,n);
}

void map_window_paint(void)
{
    for (int y=0;y<HEIGHT;++y) {
        uint8_t *r=(uint8_t *)U.line[y];
        hal_window_row(0,y,WIDTH,r,r+WIDTH);
        r[0]=0;
    }
}

static unsigned tile(int x,int y)
{
    assert(x>=0 && x<WIDTH && y>=0 && y<HEIGHT);
    uint8_t a=screen.attr[y][x];
    unsigned id=screen.tile[y][x]+(a&VBK ? 256u : 0u);
    assert(!(a&0x90u) && loaded[id]);
    return id;
}

/* Build an independent picture of connections by walking each quoted
 * path in both directions. The six bits use odd-row screen directions. */
static unsigned imprint(uint8_t *plan,int from,int to)
{
    static const uint8_t arm[3][2]={{1,2},{4,8},{16,32}};
    uint8_t x[RAIL_PATH],y[RAIL_PATH];
    int length=rail_trace(from,to,x,y);
    assert(length>=2 && length<=RAIL_PATH);
    for (int i=0;i<length;++i) {
        assert(x[i]<ATLAS_COLS && y[i]<ATLAS_ROWS);
        for (int j=i-1;j<=i+1;j+=2) {
            if (j<0 || j>=length) continue;
            int east=2*x[j]+y[j]%2>2*x[i]+y[i]%2;
            int row=1+y[j]-y[i];
            assert(row>=0 && row<3);
            plan[y[i]*ATLAS_COLS+x[i]]|=arm[row][east];
        }
    }
    return length;
}

static void fixture(unsigned sample)
{
    memset(&U,0,sizeof U);
    memset(post,NONE,sizeof post);
    memset(stop,0,sizeof stop);
    memset(track,0,sizeof track);
    sim_init((uint16_t)(0x51a7u^(sample*2471u)));
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    assert(R.ready && !rail_count());
    for (int b=0;b<STATIONS;++b) {
        unsigned h=reach_hex(b);
        post[reach_y(h)*ATLAS_COLS+reach_x(h)]=b;
        for (int a=0;a<b;++a) {
            unsigned pair=rail_pair(a,b);
            int build=sample%4==1 || (sample%4==2 && b%7==0) ||
                      (sample%4==3 && (pair+sample)%23==0);
            if (!build) continue;
            R.cash=4096;
            assert(campaign_act(ACT_CONNECT,pair)==OKAY);
            stop[a]=stop[b]=1;
            imprint(track,a,b);
        }
    }
    assert(rail_sane());
    /* The last report can differ from the real fault. The colours
     * should follow only the information known to the House. */
    for (int i=0;i<DISTRICT;++i) {
        R.site[i].owned=!i || (i+sample)%3!=1;
        R.site[i].known.fault=(i+sample)%3==2 ? RAID : CLEAR;
        R.site[i].fault=R.site[i].known.fault ? CLEAR : RAID;
    }
    if (sample&1) {
        memset(R.found,255,sizeof R.found);
        memset(R.outer,255,sizeof R.outer);
        R.found[4]=7;
        R.outer[23]=3;
        R.contracts[0]=255;
        R.contracts[1]=15;
    }
}

static void sprites(int cx,int cy)
{
    unsigned count[HEIGHT*8]={0},on=0;
    for (int i=0;i<40;++i) {
        if (!oam[i].y) continue;
        int top_pixel=oam[i].y-16;
        assert(top_pixel>=8 && top_pixel+8<=HEIGHT*8);
        ++on;
        for (int j=top_pixel;j<top_pixel+8;++j) {
            ++count[j];
            if (peak<count[j]) peak=count[j];
        }
    }
    if (total<on) total=on;
    assert(peak<=10 && total<=40);
    if (U.overlay) {
        assert(oam[0].x==cx+4 && oam[0].y==cy+12);
        assert(oam[0].tile==16 || oam[0].tile==17);
        for (int i=1;i<4;++i) assert(!oam[i].y);
    } else {
        assert(oam[0].x+oam[1].x==2*cx+8 && oam[0].y+oam[2].y==2*cy+24);
        for (int i=0;i<4;++i) assert(!oam[i].tile && oam[i].attr==i*32);
    }
}

static void folded(unsigned length)
{
    unsigned printed=0;
    for (int i=0;i<ATLAS_SIZE;++i) {
        int row=i/ATLAS_COLS;
        int x=1+i%ATLAS_COLS+row%2,y=1+row;
        unsigned id=tile(x,y),attr=screen.attr[y][x],n=post[i];
        assert(!!(attr&FLIP)==!(row%2));
        if (!track[i] && !proposal[i]) {
            assert(id<AT_GRID);
            if (n<STATIONS) assert(id>=AT_STATION && id<AT_STATION+10u);
            continue;
        }
        /* Reflection changes the tile mask, never the actual hex. */
        unsigned paid=0,plan=0;
        for (int b=0;b<6;++b) {
            unsigned dir=1u<<(b^(!(row%2)));
            if (track[i]&(1u<<b)) paid|=dir;
            if (proposal[i]&(1u<<b)) plan|=dir;
        }
        if (plan) {
            assert(id>=256 && id<256+sizeof visible && (attr&7)==INK);
            assert(!visible[id-256]);
            visible[id-256]=1;
            ++printed;
            /* Read the actual 2bpp output. A pin must land on the
             * quoted path even over a six-way crossing. */
            const uint8_t *path=survey_fold+16*(AT_GRID+plan);
            unsigned lit=0;
            for (int j=0;j<16;j+=2) {
                unsigned cyan=patterns[id][j]&patterns[id][j+1];
                /* Crossing legs must never light up as false spurs. */
                if (n==NONE) assert(!(patterns[id][j+1]&~path[j+1]));
                lit|=cyan&path[j+1];
            }
            assert(lit);
            ++pins;
        } else {
            unsigned symbol=AT_GRID+paid;
            if (n<STATIONS) {
                if (stop[n]) { symbol+=64; ++rings; }
                else { symbol+=128; ++passing; }
            }
            assert(id==symbol);
            /* Unrelated track recedes when reviewing a quote. Before
             * that, a plotted origin singles out its direct neighbours. */
            int indirect=n<STATIONS && stop[n] && U.anchor<STATIONS &&
                         n!=U.anchor && !rail_linked(U.anchor,n);
            assert((attr&7)==(length || indirect ? 3 : INK));
        }
    }
    assert(printed==length);
}

static unsigned flag(int i,int x,int y,unsigned count)
{
    unsigned n=post[i],glyph=0,palette=0;
    int served=n<STATIONS && stop[n];
    int owned=n<DISTRICT ? R.site[n].owned : n<STATIONS && reach_charter(n);
    if (owned) {
        if (n<DISTRICT && R.site[n].known.fault) {
            glyph=served ? 29 : 20;
            palette=5;
        } else {
            glyph=served ? 28 : 19;
            palette=4;
        }
    } else if (served) {
        glyph=27;
        palette=3;
    } else if (reach_seen(reach_cell(i%ATLAS_COLS,i/ATLAS_COLS))) {
        glyph=21;
        palette=3;
    } else return count;
    assert(count<20);
    Sprite s=oam[7+count];
    assert(s.x==x+11 && s.y==y+17 && s.tile==glyph && s.attr==palette);
    ++flags;
    return count+1;
}

/* A stamp can show paid track, a preview, or both on one span. Check
 * the plate number, orientation, colour, and published cyan pixels. */
static unsigned state(int i,unsigned bit)
{
    return !!(track[i]&bit)+2u*!!(proposal[i]&bit);
}

static void span(int x,int y,unsigned pattern,unsigned flip,unsigned line,unsigned length)
{
    unsigned id=tile(x,y);
    assert(id==pattern && (screen.attr[y][x]&96u)==flip);
    assert((screen.attr[y][x]&7u)==(!length || (line&2u) ? INK : 3u));
    if (line&2u) {
        unsigned lit=0;
        for (int j=0;j<16;j+=2) lit|=patterns[id][j]&patterns[id][j+1];
        assert(lit);
        ++pins;
    }
}

static void detail(unsigned length)
{
    unsigned count=0;
    for (int y=top;y<top+4;++y) for (int x=0;x<ATLAS_COLS;++x) {
        int half=2*x+y%2-left;
        if (half<0 || half>8) continue;
        int i=y*ATLAS_COLS+x,tx=half*2,ty=2+3*(y-top);
        unsigned n=post[i],kind=reach_terrain(reach_cell(x,y));
        count=flag(i,(half+1)*16,(y-top+1)*24,count);
        for (unsigned j=0;j<4;++j) {
            unsigned east=j%2,south=j/2,flip=32u*!east+64u*south;
            unsigned across=state(i,east ? 8 : 4);
            unsigned turn=state(i,1u<<(east+4u*south));
            if (across) {
                unsigned id=AT_RAIL_END+2u*(across-1u)+south;
                span(tx+3*east,ty+south,id,east*32u,across,length);
            }
            if (turn && !south) {
                unsigned id=AT_RAIL_CAP+2u*(turn-1u);
                /* A diagonal joins across the two shared cap tiles. */
                assert(tile(tx+2*east,ty-1)==id+!east);
                assert(tile(tx+2*east+1,ty-1)==id+east);
            }
            unsigned center=tile(tx+1+east,ty+south);
            if (n<STATIONS) assert(center==AT_STOP+n*4u+j);
            else if (track[i] || proposal[i]) {
                unsigned id=AT_RAIL_EYE+across+4u*turn;
                span(tx+1+east,ty+south,id,flip,across|turn,length);
            } else {
                unsigned first=AT_LAND+16*kind;
                assert((center>=first && center<first+16u) ||
                       (center>=AT_CAMEO && center<sizeof survey_face/16));
            }
        }
    }
    for (unsigned i=count;i<20;++i) assert(!oam[7+i].y);
}

static int clamp(int n,int lo,int hi)
{
    return n<lo ? lo : n>hi ? hi : n;
}

static void draw(uint8_t focus,uint8_t lens,uint8_t origin,uint8_t mode)
{
    uint8_t previous=U.overlay;
    U.page=PG_WORLD;
    U.overlay=lens;
    U.anchor=origin;
    U.first=mode;
    U.frame+=4;
    R.focus=focus;
    Realm before;
    memcpy(&before,&R,sizeof R);
    int x=reach_x(focus),y=reach_y(focus),u=2*x+y%2;
    unsigned n=reach_node(focus),length=0;
    memset(proposal,0,sizeof proposal);
    if (origin<STATIONS && n<STATIONS && n!=origin)
        length=imprint(proposal,origin,n);
    Window old=screen;
    int old_left=left,old_top=top;
    partial=mode==WALK;
    if (!partial) {
        memset(oam,0,sizeof oam);
        memset(&screen,255,sizeof screen);
        left=clamp(u-4,0,25);
        top=clamp(y-1,0,9);
        if (mode!=CHANGE) memset(U.printed,0xa5,sizeof U.printed);
        if (mode!=CHANGE || lens!=previous)
            memset(loaded,0,sizeof loaded);
    } else if (!lens) {
        left=clamp(left,u-8,u);
        top=clamp(top,y-3,y);
    }
    memset(U.line,0xa5,sizeof U.line);
    atlas_draw(partial);
    atlas_point();
    U.last_page=PG_WORLD;
    assert(!memcmp(&before,&R,sizeof R));
    for (int j=10;j<18;++j) for (int k=0;k<40;++k) {
        assert((uint8_t)U.printed[j][k]==0xa5);
        if (j>=14) assert((uint8_t)U.line[j][k]==0xa5);
    }
    assert(tile(1,0)==10u+y && 10*tile(2,0)+tile(3,0)==1u+x);
    assert(left>=0 && left<=25 && top>=0 && top<=9);
    for (int j=1;j<HEIGHT;++j) for (int k=0;k<WIDTH;++k) {
        (void)tile(k,j);
        if (!partial || origin!=NONE) continue;
        int old_x=k+2*(left-old_left),old_y=j+3*(top-old_top);
        if (old_x<0 || old_x>=WIDTH || old_y<1 || old_y>=HEIGHT) continue;
        assert(old.tile[old_y][old_x]==screen.tile[j][k]);
        assert(old.attr[old_y][old_x]==screen.attr[j][k]);
        ++overlaps;
    }
    memset(visible,0,sizeof visible);
    if (length || !rail_count()) assert(!oam[6].y);
    if (lens) {
        if (!length && rail_count()) assert(oam[6].y && oam[6].tile==26);
        sprites(14+8*x+4*(y%2),12+8*y);
        folded(length);
    } else {
        sprites((u-left+1)*16,(y-top+1)*24);
        detail(length);
    }
    ++views;
}

int main(void)
{
    uint16_t amber=survey_inks[INK*4+2],cyan=survey_inks[INK*4+3];
    assert((amber&31u)>=28u && amber>>10<16u);
    assert((cyan&31u)<20u && ((cyan>>5)&31u)>=28u && cyan>>10>=22u);
    for (unsigned sample=0;sample<80;++sample) {
        fixture(sample);
        for (unsigned lens=0;lens<2;++lens) {
            /* Travel to both margins of every row, then reverse. */
            for (int k=0;k<2*ATLAS_SIZE-1;++k) {
                int pos=k<ATLAS_SIZE ? k : 2*ATLAS_SIZE-2-k;
                int x=pos%ATLAS_COLS,y=pos/ATLAS_COLS;
                if (y%2) x=ATLAS_COLS-1-x;
                draw(reach_cell(x,y),lens,NONE,k ? WALK : 1);
            }
            /* Each source sees every target including itself. */
            for (int a=0;a<STATIONS;++a)
                for (int b=0;b<STATIONS;++b)
                    draw(reach_hex(b),lens,a,b ? WALK : 1);
            /* A+B preserves the chosen line. A cached lens swap and
             * cancellation must match a completely fresh chart. */
            uint8_t last=reach_hex(17);
            draw(last,lens,18,1);
            draw(last,!lens,18,CHANGE);
            draw(last,lens,18,CHANGE);
            Window old=screen;
            draw(last,lens,18,1);
            assert(!memcmp(&old,&screen,sizeof old));
            draw(last,lens,NONE,CHANGE);
            old=screen;
            draw(last,lens,NONE,1);
            assert(!memcmp(&old,&screen,sizeof old));
        }
    }
    assert(views && overlaps && pins && rings && passing && flags);
    printf("Atlas: 80 seeds, %u views, %u stable overlapping tiles, %u preview tiles, "
           "%u stop rings, %u stations passed, %u flags, peak %u objects / %u per line\n",
           views,overlaps,pins,rings,passing,flags,total,peak);
    return 0;
}
