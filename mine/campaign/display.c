#include <string.h>
#include <gb/gb.h>
#include "album.h"
#include "codex/reader/reader.h"
#include "codex/specimens/plates.h"
#include "codex/engraving/engraving.h"
#include "transfer.h"
#include "hal.h"
#include "face.h"
#define v house_video
#include "letterpress.h"

enum { ETCH=1, GOLD, PAPER };

static const uint16_t enamel[]={0,0x1022,0x36ff,0x6bff};
static const uint16_t signal[]={0,0x1022,0x53a0,0x77f9};
static const uint16_t danger[]={0,0x1022,0x20b9,0x4dff};
static const uint8_t pins[]={
    0x3c,0,0x66,0x18,0xc3,0x3c,0xdb,0x3c,0x66,0x18,0x24,0x18,0x18,0,0,0,
    0x18,0,0x24,0x18,0x5a,0x3c,0xa5,0x7e,0x5a,0x3c,0x24,0x18,0x18,0,0,0,
    0x3c,0,0x7e,0x18,0x7e,0x18,0x66,0x18,0x3c,0,0x7e,0x18,0x3c,0,0,0
};

/* The title covers the window. A paused mine uses its shutter on the
 * alternate map. Compose the stamp on the hidden map before showing it. */
void codex_curtain(void) MINE_BANKED
{
    static const uint8_t dark[16]={0};
    static const uint8_t row[20]={95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95};
    static const uint8_t attr[20]={8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    static const uint8_t seal[8]={87,88,89,90,91,92,93,94};
    hal_sky_disable();
    hal_hold_sprites();
    for (uint8_t i=0;i<40u;++i) hal_hide_sprite(i);
    house_marks();
    hal_zoom_bg_pattern(1u,87u,8u,house_seal);
    hal_zoom_bg_pattern(1u,95u,1u,dark);
    for (uint8_t i=0;i<18u;++i) hal_bg_row(0,i,20,row,attr);
    hal_bg_row(8,8,4,seal,attr);
    hal_bg_row(8,9,4,seal+4,attr);
    /* The overview latch enables objects in VBlank, while all are hidden. */
    hal_zoom_overview_view(0,144,0,0);
    hal_vsync();
    hal_bg_palettes(1u,house_brass);
}

/* The packer measures each label independently. On LCD row 11 a leading
 * X byte and a separator let four labelled instruments share one line. */
static void captions(char *s)
{
    while (*s) {
        uint8_t x=(uint8_t)*s++;
        char *end=s;
        while (*end && *end!=1) ++end;
        if (!*end) { print(x,s,PAPER); return; }
        *end=0;
        print(x,s,PAPER);
        *end=1;
        s=end+1;
    }
}

/* A five-row engraving can use up to 128 tiles. The window is signed
 * 8800 addressing. The last 160 text tiles live in VRAM bank one. */
static void print_line(uint8_t y,uint8_t map)
{
    const char *s=U.line[y];
    uint8_t style=U.style[y];
    uint8_t x=style==5 ? 25u : style==4 ? 14u : 5u,w=style==CAPTION_ROW ? 0 : measure(s);
    uint8_t color=style==2 || style==3 ? GOLD : PAPER;
    uint8_t tile=y>=10u ? 96u+(y-10u)*20u : 20u*y+(U.start==5u ? 28u : 0u);
    uint8_t bank=y>=10u;
    if (map) {
        uint8_t ids[20],attr[20];
        for (uint8_t i=0;i<20u;++i) { ids[i]=tile+i; attr[i]=bank<<3; }
        hal_window_row(0,y,20,ids,attr);
    }
    memset(v.line,0,sizeof v.line);
    if (style==3 || y==17u) x=(160u-w)>>1;
    if (w>159u || x+w>159u) {
        if (!U.invalid) U.invalid=y+1u;
        x=0;
    }
    if (style==3 && x>7u) {
        for (uint8_t i=2u;i+5u<x;++i) {
            uint8_t c=i>4u && i<10u ? GOLD : ETCH;
            ink(i,3,c); ink(159u-i,3,c);
        }
        for (uint8_t side=0;side<2u;++side) {
            uint8_t tip=side ? 159u-(x-4u) : x-4u;
            ink(tip,2,GOLD); ink(tip-1u,3,GOLD); ink(tip+1u,3,GOLD); ink(tip,4,GOLD);
        }
    }
    if (style==4) {
        ink(6,3,ETCH); ink(7,2,ETCH); ink(8,3,ETCH); ink(7,4,ETCH);
    }
    if (style==CAPTION_ROW) captions(U.line[y]);
    else print(x,s,color);
    if (v.invalid && !U.invalid) U.invalid=y+1u;
    hal_zoom_bg_pattern(bank,tile,20,v.line);
}

static uint8_t hx(uint8_t pos)
{
    return 15u+20u*(pos%7u)+10u*((pos/7u)&1u);
}
static uint8_t hy(uint8_t pos)
{
    return 15u+20u*(pos/7u);
}
static uint8_t street_y(uint8_t cell)
{
    return cell<3 ? 21 : cell<6 ? 58 : 90;
}
static void mark(uint8_t n,uint8_t x,uint8_t y,uint8_t f)
{
    hal_sprite(n,x+11u,y+18u,f ? 12u : 11u,f ? 2u : 1u);
}

void page_point(void) MINE_BANKED
{
    if (U.page==PG_WORLD || U.page==PG_TOWN) {
        uint8_t city=U.page==PG_TOWN;
        uint8_t x=city ? 27u+52u*(U.city%3u) : hx(R.focus);
        uint8_t y=city ? street_y(U.city) : hy(R.focus);
        uint8_t r=(city ? 15u : 9u)+((U.frame>>5)&1u);
        hal_sprite(0,x+8u-r,y+16u-r,0,0);
        hal_sprite(1,x+r,y+16u-r,0,0x20);
        hal_sprite(2,x+8u-r,y+8u+r,0,0x40);
        hal_sprite(3,x+r,y+8u+r,0,0x60);
        if (!city) hal_sprite(4,hx(R.home)+4u,hy(R.home)+1u+((U.frame>>4)&1u),10u,0u);
    } else if (U.choices) hal_sprite(0,11u,16u+8u*U.row[U.cursor],1u,0u);
    else hal_hide_sprite(0);
    if (U.art==I_PIPES)
        works_mark(0,U.ref,(R.research<1u ? 32u : 0u)|(R.research<2u ? 64u : 0u),U.frame);
    if (U.art==I_SOCKET) {
        uint8_t focus=U.page==PG_SOCKET ? U.cursor : U.mark ? 2u : 3u;
        works_mark(1u+U.ref,focus,(R.press>>(2u*U.ref))&3u,U.mark ? U.tint : U.frame);
    }
}

static void flags(void)
{
    if (U.page==PG_WORLD) {
        for (uint8_t i=0;i<DISTRICT;++i) {
            if (R.site[i].owned) mark(5u+i,hx(R.posts[i]),hy(R.posts[i]),R.site[i].known.fault);
        }
    }
    if (U.page==PG_TOWN) {
        for (uint8_t i=0;i<9;++i) {
            uint8_t id=campaign_street(i)+DISTRICT;
            if (id<TITLES && R.site[id].owned)
                mark(5u+i,32u+52u*(i%3u),street_y(i)+4u,R.site[id].known.fault);
        }
    }
}

void passage_start(uint8_t type) MINE_BANKED
{
    const char *label=U.line[5];
    if (type==TO_FILE) label="Signing";
    else if (type==FROM_FILE) label="Reopening";
    uint8_t width=measure(label);
    if (width>80u) { label="Night mail"; width=measure(label); }
    uint8_t left=(80u-width)>>1;
    memset(v.line,0,160u);
    print(left,label,PAPER);
    if (left>=7u) {
        for (uint8_t i=1;i+4u<left;++i) {
            ink(i,4,i==2u ? GOLD : ETCH);
            ink(79u-i,4,i==2u ? GOLD : ETCH);
        }
    }
    hal_hold_sprites();
    hal_extra_obj(46u,10u,v.line);
    passage_picture(type==BY_RAIL);
    U.in_transit=1;
    hal_view(0,144,0);
    hal_vsync();
}

void page_render(uint8_t partial) MINE_BANKED
{
    uint8_t same=U.initialized && U.start==U.last_start && U.art==U.last_art;
    /* Keeping a book open during a transaction preserves its portrait
     * animation. No loading card for a new price or another shift. */
    uint8_t reader=U.page==PG_CODEX;
    uint8_t changing=reader || U.last_page==PG_CODEX;
    if (U.in_transit || changing) partial=0;
    else if (same && U.page==U.last_page) partial=1;
    if (!partial) {
        /* Hold the previous OAM through the upload. Map flags and the
         * new cursor must never peek through the curtain. */
        hal_hold_sprites();
        for (uint8_t i=0;i<(changing || U.in_transit || U.last_art==I_PIPES || U.last_art==I_SOCKET ? 40u : 14u);++i) hal_hide_sprite(i);
        if (!U.in_transit) {
            hal_view(0,144,0);
            hal_vsync();
            hal_hold_sprites();
        }
        if (!U.initialized) {
            hal_obj_palette(0,enamel);
            hal_obj_palette(1,signal);
            hal_obj_palette(2,danger);
            hal_extra_obj(10,3,pins);
            U.initialized=1;
        }
        v.count=v.invalid=U.mask=U.frame=0;
        switch (U.art) {
        case I_NONE: hal_bg_palettes(1u,house_brass); break;
        case I_BANK: load_director(); break;
        case I_CLUB: load_broker(); break;
        case I_MASTER: load_master(); break;
        case I_WELL: load_veil(); break;
        case I_RIDER: load_rider(); break;
        case I_DISTRICT: case I_ATLAS: codex_engrave(U.art); break;
        case I_PIPES: works_load(0); break;
        case I_SOCKET: works_load(1u+U.ref); break;
        default: paint_scene(U.art); break;
        }
        flags();
        if (reader) {
            if (reading.plate) {
                codex_load(reading.plate);
                codex_point(reading.plate,0);
            } else if (reading.list) {
                codex_list(U.opcode,U.choices,U.cursor|(reading.list&DIRECTORY_ASIDE ? 0x80u : 0));
            }
        }
    }
    page_point();
    for (uint8_t y=U.start;y<18;++y) {
        /* Pattern addresses are constant for every row below the banner
         * if the illustration height hasn't changed. The last eight rows
         * are always in bank one, above the art and the loading card. */
        uint8_t mapped=U.last_page && (U.start==U.last_start ||
                                      (y>=10u && y>=U.last_start));
        if (mapped && U.style[y]==U.old_style[y] && !strcmp(U.line[y],U.printed[y])) continue;
        print_line(y,!mapped);
        strcpy(U.printed[y],U.line[y]);
        U.old_style[y]=U.style[y];
    }
    U.last_start=U.start;
    U.last_page=U.page;
    U.last_art=U.art;
    if (!partial) { hal_show_objects(1); hal_view(0,0,0); }
    if (U.in_transit) {
        hal_vsync();
        passage_end();
        U.in_transit=0;
    }
}

void page_motion(void) MINE_BANKED
{
    uint8_t f=U.frame,mask;
    if ((U.art>=I_BANK && U.art<=I_MASTER && U.art!=I_WELL) || (U.art>=I_FACE0 && U.art<=I_FACE5)) {
        mask=(f>=93u && f<100u) || (f>=203u && f<208u);
        if ((f>=10u && f<18u) || (f>=23u && f<30u) ||
            (f>=39u && f<50u) || (f>=61u && f<67u)) mask|=2;
        if ((U.art==I_MASTER || (U.art>=I_FACE0 && U.art<=I_FACE5)) && (f&16u)) mask|=4;
    } else if (U.art>=I_BELL && U.art<=I_MOTH) {
        /* Eyes close briefly. The two constellations stay out of phase. */
        mask=((f>>3)&6u) | (f>=91u && f<100u) | (f>=205u && f<210u);
    } else mask=(f>>3)&7;
    if (mask!=U.mask) {
        for (uint8_t i=0;i<v.count;++i) {
            const HousePatch *p=v.patch+i;
            if ((mask^U.mask)&p->group)
                hal_window_row(p->x,p->y,1,(mask&p->group) ? &p->alt : &p->base,0);
        }
        U.mask=mask;
    }
    if (U.mark && U.tint<40u) {
        if (!(++U.tint&3u)) page_point();
    } else if (!(f&15u)) page_point();
    ++U.frame;
    page_music();
}
