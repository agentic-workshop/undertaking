#include <string.h>
#include <gb/gb.h>
#include "album.h"
#include "atlas.h"
#include "cityscape.h"
#include "codex/reader/reader.h"
#include "codex/specimens/plates.h"
#include "codex/engraving/engraving.h"
#include "transfer.h"
#include "hal.h"
#include "face.h"
#define v house_video
#ifdef MINE_HOURS
#define HOUSE_LETTERPRESS_MARKS
#include "hours/shift_dial.h"
#include "score.h"
#include "menu/layout.h"
void hours_scroll_controls(void) MINE_BANKED;
#endif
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

#ifdef MINE_HOURS
enum { TAB_ROW=7u, TRACK_LEFT=155u, TRACK_X=157u, TRACK_BOTTOM=136u, FOCUSED=0x80u, SCROLLING=0x40u };

static uint8_t map_page(uint8_t page)
{
    return page==PG_WORLD || page==PG_TRACE || page==PG_TOWN;
}

static uint8_t selection(void)
{
    if (MN.paint) return U.choices ? U.cursor+1u : 0;
    return U.choices && !map_page(U.page) && U.page!=PG_CODEX ? U.row[U.cursor]+1u : 0u;
}

static void scroll_track(uint8_t y)
{
    for (uint8_t r=0,pos=y*8u;r<8u;++r,++pos) {
        if (pos<U.first_row || pos>=TRACK_BOTTOM) continue;
        if (pos>=U.scroll && pos<U.marker) {
            if (pos>U.scroll && pos+1u<U.marker) {
                ink(TRACK_LEFT+1u,r,GOLD);
                ink(TRACK_LEFT+3u,r,GOLD);
            }
            ink(TRACK_X,r,PAPER);
        } else {
            ink(TRACK_X,r,ETCH);
            if (pos==U.first_row || pos+1u==TRACK_BOTTOM) {
                ink(TRACK_LEFT+1u,r,ETCH);
                ink(TRACK_LEFT+3u,r,ETCH);
            }
        }
    }
}

static void tab_line(uint8_t x,char *s)
{
    char *open=s;
    while (*open && *open!='[') ++open;
    if (!*open) { print(x,s,PAPER); return; }
    char *close=open+1;
    while (*close && *close!=']') ++close;
    if (!*close) { print(x,s,PAPER); return; }
    if (open!=s) {
        *open=0;
        print(x,s,PAPER);
        x+=measure(s)+1u;
        *open='[';
    }
    char *after=close+1;
    char next=*after;
    *after=0;
    uint8_t width=measure(open);
    print(x,open,GOLD);
    for (uint8_t i=0;i<width;++i) ink(x+i,7u,GOLD);
    *after=next;
    if (next) print(x+width+1u,after,PAPER);
}
#endif

/* A five-row engraving can use up to 128 tiles. The window is signed
 * 8800 addressing. The last 160 text tiles live in VRAM bank one. */
#ifdef MINE_HOURS
static void print_line(uint8_t y,uint8_t map,uint8_t focused)
#else
static void print_line(uint8_t y,uint8_t map)
#endif
{
#ifdef MINE_HOURS
    if (MN.paint==MENU_LIST || MN.paint==MENU_FORM ||
        (MN.paint==MENU_READING && MN.details && MC.tabs_y!=NONE &&
         (y==MC.tabs_y || y==MC.tabs_y+1u))) { menu_row(y,map); return; }
#endif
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
#ifdef MINE_HOURS
    uint8_t edge=159u;
    uint8_t track=U.bar && y<17u && y*8u+7u>=U.first_row;
    uint8_t center=style==3u || style==TAB_ROW || y==17u;
    uint8_t marks=1;
    /* Codex copy already allows for a three-pixel rail at the LCD edge. */
    if (track && U.page!=PG_CODEX) edge=152u;
    if (MN.paint==MENU_PLATE && y>=1u && y<=6u) x=63u;
    /* A deed, receipt or illustrated story can own its text positions
     * while sharing the very same button and focus as the opening. */
    if (style==4u && !MN.paint && y>=3u && *s && w<=146u) {
        house_button(s,focused);
        if (track) scroll_track(y);
        if (v.invalid && !U.invalid) U.invalid=y+1u;
        hal_zoom_bg_pattern(bank,tile,20,v.line);
        return;
    }
    if (R.ready && y<3u) edge=133u;
    if ((uint16_t)w+(center ? 0u : x)>edge) {
        w=measure_run(s,0u);
        marks=0;
    }
    if (center && w<=edge) x=(edge+1u-w)>>1;
    if (focused && style==4u) color=GOLD;
    if (w>edge || x+w>edge) {
#else
    if (style==3 || y==17u) x=(160u-w)>>1;
    if (w>159u || x+w>159u) {
#endif
        if (!U.invalid) U.invalid=y+1u;
        x=0;
    }
    if (style==3 && x>7u) {
        for (uint8_t i=2u;i+5u<x;++i) {
            uint8_t c=i>4u && i<10u ? GOLD : ETCH;
#ifdef MINE_HOURS
            ink(i,3,c); ink(edge-i,3,c);
#else
            ink(i,3,c); ink(159u-i,3,c);
#endif
        }
        for (uint8_t side=0;side<2u;++side) {
#ifdef MINE_HOURS
            uint8_t tip=side ? edge-(x-4u) : x-4u;
#else
            uint8_t tip=side ? 159u-(x-4u) : x-4u;
#endif
            ink(tip,2,GOLD); ink(tip-1u,3,GOLD); ink(tip+1u,3,GOLD); ink(tip,4,GOLD);
        }
    }
    if (style==4) {
#ifdef MINE_HOURS
        if (U.page==PG_CODEX) {
            ink(6,3,ETCH); ink(7,2,ETCH); ink(8,3,ETCH); ink(7,4,ETCH);
        } else if (focused) {
            ink(10,3,GOLD); ink(10,4,GOLD);
        } else {
            ink(5,3,ETCH); ink(6,2,GOLD); ink(7,3,PAPER);
            ink(6,4,GOLD); ink(8,3,ETCH);
        }
#else
        ink(6,3,ETCH); ink(7,2,ETCH); ink(8,3,ETCH); ink(7,4,ETCH);
#endif
    }
    if (style==CAPTION_ROW) captions(U.line[y]);
#ifdef MINE_HOURS
    else if (style==TAB_ROW) tab_line(x,U.line[y]);
    else print_run(x,s,color,marks);
    if (style==8u) {
        for (uint8_t i=0;i<U.choices;++i) if (U.row[i]==y) {
            uint8_t left=MC.x[i],top=U.cursor==i;
            /* A one-pixel underline is easy to miss on the handheld.
             * Give the whole selected word the same brass fill as a
             * button. The inactive links keep their small gold [i].
             * Process one tile at a time, including partial edge tiles. */
            uint8_t end=left+(top ? MC.width[i] : 8u);
            if (left>=160u || end<=left || end>160u) { U.invalid=y+1u; break; }
            uint8_t mask=255u>>(left&7u);
            for (uint8_t xx=left&248u;xx<end;xx+=8u) {
                if (end-xx<8u) mask&=255u<<(8u-(end-xx));
                uint8_t *p=v.line+(uint16_t)xx*2u;
                for (uint8_t r=0;r<8u;++r,p+=2) {
                    if (top) p[1]^=mask;
                    p[0]&=~mask;
                }
                mask=255u;
            }
        }
    }
    if (track) scroll_track(y);
#else
    else print(x,s,color);
#endif
    if (v.invalid && !U.invalid) U.invalid=y+1u;
    hal_zoom_bg_pattern(bank,tile,20,v.line);
}

#ifdef MINE_HOURS
static void point(void)
#else
void page_point(void) MINE_BANKED
#endif
{
#ifdef MINE_HOURS
    if (MN.paint==MENU_LIST || MN.paint==MENU_READING || MN.paint==MENU_PLATE || MN.paint==MENU_FORM) {
        hal_hide_sprite(0);
        if (U.art!=I_SOCKET) return;
    } else
#endif
    if (U.page==PG_WORLD || U.page==PG_TRACE) atlas_point();
    else if (U.page==PG_TOWN) cityscape_point();
#ifdef MINE_HOURS
    else if (U.choices && !MN.paint && U.row[U.cursor]>=3u &&
             U.style[U.row[U.cursor]]==4u) hal_hide_sprite(0);
#endif
    else if (U.choices) hal_sprite(0,11u,16u+8u*U.row[U.cursor],1u,0u);
    else hal_hide_sprite(0);
    if (U.art==I_PIPES)
        works_mark(0,U.ref,(R.research<1u ? 32u : 0u)|(R.research<2u ? 64u : 0u),U.frame);
    if (U.art==I_SOCKET) {
        uint8_t focus=U.page==PG_SOCKET ? U.cursor : U.mark ? 2u : 3u;
        works_mark(1u+U.ref,focus,(R.press>>(2u*U.ref))&3u,U.mark ? U.tint : U.frame);
    }
}

#ifdef MINE_HOURS
void page_point(void) MINE_BANKED
{
    uint8_t now=selection();
    if (MN.paint) {
        if (MN.paint==MENU_LIST) menu_repaint();
        else if (MN.paint==MENU_FORM) menu_form_focus();
        else if (MN.paint==MENU_LIBRARY) {
            if (now!=U.active_card && reading.list&DIRECTORY_ASIDE)
                codex_list(U.opcode,U.choices,U.cursor|0xc0u);
        } else if (now!=U.active_card) {
            if (U.active_card && U.active_card<=U.choices)
                print_line(U.row[U.active_card-1u],0,0);
            if (U.choices) print_line(U.row[U.cursor],0,1);
        }
        U.active_card=now;
        point();
        return;
    }
    if (now!=U.active_card) {
        if (U.active_card) print_line(U.active_card-1u,0u,0u);
        if (now) print_line(now-1u,0u,1u);
        if (U.active_card>=9u) U.old_style[U.active_card-9u]&=(uint8_t)~FOCUSED;
        if (now>=9u) U.old_style[now-9u]|=FOCUSED;
        U.active_card=now;
        if (now) {
            hours_scroll_controls();
            if ((U.old_style[9]&~SCROLLING)!=U.style[17] || strcmp(U.printed[9],U.line[17])) {
                print_line(17u,0u,0u);
                U.old_style[9]=U.style[17]|(U.bar ? SCROLLING : 0u);
                strcpy(U.printed[9],U.line[17]);
            }
        }
    }
    point();
}
#endif

void passage_start(uint8_t type) MINE_BANKED
{
    const char *label=U.line[5];
    if (type==TO_FILE) label="Signing";
    else if (type==FROM_FILE) label="Reopening";
    uint8_t width=measure(label);
    if (width>80u) {
        label=type==BY_ROAD ? "By coach" : "Night mail";
        width=measure(label);
    }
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
    passage_picture(type);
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
    uint8_t map=U.page==PG_WORLD || U.page==PG_TRACE || U.page==PG_TOWN;
    uint8_t leaving=U.last_page==PG_WORLD || U.last_page==PG_TRACE || U.last_page==PG_TOWN;
#ifdef MINE_HOURS
    uint8_t previous_menu=MN.was_list;
    if (previous_menu!=MN.paint) changing=1;
    MN.was_list=MN.paint;
    MN.tab_wave=(MN.turn && (MN.paint==MENU_LIST || MN.paint==MENU_FORM ||
        (MN.paint==MENU_READING && MN.details)) && MC.tabs_y!=NONE) ? 6u : 0;
#endif
    if (U.in_transit || changing || U.first==3u || !same) partial=0;
    else if (same && U.page==U.last_page) partial=1;
    if (!partial) {
        /* Hold the previous OAM through the upload. Map flags and the
         * new cursor must never peek through the curtain. */
        hal_hold_sprites();
        for (uint8_t i=0;i<(map || leaving || changing || U.in_transit || U.last_art==I_PIPES || U.last_art==I_SOCKET ? 40u : 14u);++i) hal_hide_sprite(i);
        if (!U.in_transit) {
            hal_view(0,144,0);
            hal_vsync();
            hal_hold_sprites();
        }
        if (!U.initialized || leaving) {
            hal_obj_palette(0,enamel);
            hal_obj_palette(1,signal);
            hal_obj_palette(2,danger);
            hal_extra_obj(10,3,pins);
            U.initialized=1;
        }
        v.count=v.invalid=U.mask=U.frame=0;
#ifdef MINE_HOURS
        if (MN.paint==MENU_PLATE) hal_bg_palettes(1u,house_brass);
        else if (U.art>=CARD_SCENE && U.art<CARD_SCENE+6u) {
            uint8_t id=U.art-CARD_SCENE,half=U.start==10u;
            if (id<2u) menu_banner_0(id,half);
            else if (id<4u) menu_banner_1(id,half);
            else menu_banner_2(id,half);
        } else if (U.art>=I_HOURS_FACE && U.art<=I_HOURS_SEAL) hours_portrait(U.art-I_HOURS_FACE);
        else
#endif
        switch (U.art) {
        case I_NONE: hal_bg_palettes(1u,house_brass); break;
        case I_MAP: case I_CITY: break;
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
#ifdef MINE_HOURS
        if (U.page==PG_LESSON && U.start) menu_tutor_plate();
#endif
        if (reader) {
            if (reading.plate) {
                codex_load(reading.plate);
                codex_point(reading.plate,0);
            } else if (reading.list) {
                codex_list(U.opcode,U.choices,U.cursor|(reading.list&DIRECTORY_ASIDE ? 0x80u : 0));
            }
        }
    }
    /* The map banks own the 14 rows above the labels. Keep the text
     * cache below them. A pan changes only the viewport and its legend. */
    if (U.page==PG_WORLD || U.page==PG_TRACE) atlas_draw(partial);
    else if (U.page==PG_TOWN) cityscape_draw(partial);
#ifdef MINE_HOURS
    point();
    uint8_t selected=selection();
#else
    page_point();
#endif
    for (uint8_t y=U.start;y<18;++y) {
        /* Pattern addresses are constant for every row below the banner
         * if the illustration height hasn't changed. The last eight rows
         * are always in bank one, above the art and the loading card. */
        uint8_t mapped=U.last_page && (U.start==U.last_start ||
                                      (y>=10u && y>=U.last_start));
#ifdef MINE_HOURS
        /* The same 400 bytes hold the active map survey. A text page
         * can only trust cached lines from another text page. */
        /* A creature plate remaps the upper-left Window to picture
         * tiles. Remap them to text on the next spread, including a
         * continuation with the same start row and a linked article. */
        if (previous_menu==MENU_PLATE && y>=1u && y<=6u) mapped=0;
        uint8_t cache=y>=8u && !map && !MN.paint;
        uint8_t focused=y+1u==selected;
        uint8_t stamp=U.style[y]|(focused ? FOCUSED : 0u)|(U.bar ? SCROLLING : 0u);
        if (cache && !previous_menu && !leaving && mapped && !U.bar && stamp==U.old_style[y-8u] &&
            !strcmp(U.line[y],U.printed[y-8u])) continue;
        print_line(y,!mapped,focused);
        if (cache) {
            strcpy(U.printed[y-8u],U.line[y]);
            U.old_style[y-8u]=stamp;
        }
#else
        if (mapped && U.style[y]==U.old_style[y] && !strcmp(U.line[y],U.printed[y])) continue;
        print_line(y,!mapped);
        strcpy(U.printed[y],U.line[y]);
        U.old_style[y]=U.style[y];
#endif
    }
#ifdef MINE_HOURS
    if (MN.paint==MENU_PLATE) menu_creature_picture(U.art-CREATURE_ART);
    U.active_card=selected;
    if (R.ready && (!map || !partial)) {
        uint8_t flags=map ? DIAL_MAP : 0;
        if (!U.last_page || U.last_page==PG_ORIGIN || U.last_page==PG_RESUME)
            flags|=DIAL_CURTAIN;
        shift_dial_book(flags);
    }
#endif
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
#ifdef MINE_HOURS
    if (U.page==PG_LESSON && U.start) {
        menu_tutor(f);
        if (!(f&15u) || U.active_card!=selection()) page_point();
        ++U.frame;
        if (MN.intended==2u) score_opening(); else page_music();
        return;
    }
    if (MN.tab_wave) menu_turn();
    if (U.page==PG_CODEX && reading.plate && !(f&15u)) codex_point(reading.plate,f);
#endif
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
#ifdef MINE_HOURS
            if (R.ready && p->x>=DIAL_COLUMN && p->y<3u) continue;
#endif
            if ((mask^U.mask)&p->group)
                hal_window_row(p->x,p->y,1,(mask&p->group) ? &p->alt : &p->base,0);
        }
        U.mask=mask;
    }
    if (U.mark && U.tint<40u) {
        if (!(++U.tint&3u)) page_point();
    } else if (
#ifdef MINE_HOURS
               U.active_card!=selection() ||
#endif
               !(f&((U.page==PG_WORLD || U.page==PG_TRACE) ? 3u : 15u))) page_point();
    ++U.frame;
#ifdef MINE_HOURS
    if (MN.intended==2u) { score_opening(); return; }
#endif
    page_music();
}
