#include "house.h"
#ifdef MINE_CAMPAIGN
#include "campaign.h"
#include "score.h"
#include "controls.h"
#include "tutorial.h"
#ifdef MINE_HOURS
#include "hours/field.h"
#include "hours/shift_dial.h"
#include "menu/arrival.h"
#include "menu/overture.h"
#include "menu/layout.h"
#endif
#endif
#include "face.h"
#include "hal.h"
#include "game.h"
#include "sim.h"
#include "ui.h"
#include <string.h>

__at (0xda40) HouseVideo house_video;
typedef char HouseScratchFits[sizeof(HouseVideo) <= 0x200u ? 1 : -1];

#define v house_video
enum { ETCH = 1, GOLD, PAPER };
enum { INK_FIRST = 96, ART_TOWN = 1, ART_RIDER, ART_BANK, ART_CLUB, ART_MASTER, ART_WELL, ART_BOOK };

#ifdef MINE_HOURS
#define HOUSE_LETTERPRESS_MARKS
#endif
#include "letterpress.h"

/* The lower page is double buffered over the spare portrait slots. The
 * dividing rule and button legend stay put. The long ledger uses both
 * banks as one page. IDs are signed on the hardware. */
static uint8_t text_slot(uint8_t row)
{
    if (row < 10u) return row * 20u;
    if (v.alternate && row < 12u) return 216u + (row - 10u) * 20u;
#ifdef MINE_HOURS
    /* The two alternate choice rows have an empty eight-pixel gutter.
     * Both reuse the blank under the cursor to keep 78..86 free. */
    if (v.alternate && (row==15u || row==16u)) return row==15u ? 39u : 58u;
#endif
    if (v.alternate && row < 17u && row != 14u)
        return (row - (row < 14u ? 12u : 13u)) * 20u;
    return INK_FIRST + (row - 10u) * 20u;
}

static uint8_t text_bank(uint8_t row)
{
    return row >= (v.alternate ? 12u : 10u);
}

#ifdef MINE_HOURS
void house_ink(uint8_t row) MINE_BANKED
#else
static void flush(uint8_t row)
#endif
{
#ifdef MINE_HOURS
    if (v.alternate && (row==15u || row==16u))
        hal_zoom_bg_pattern(1u,text_slot(row)+1u,19u,v.line+16u);
    else
#endif
    hal_zoom_bg_pattern(text_bank(row), text_slot(row), 20, v.line);
    memset(v.line, 0, sizeof v.line);
}

#ifdef MINE_HOURS
void house_button_price(const char *label, const char *value, uint8_t selected) MINE_BANKED
{
    memset(v.line,0,sizeof v.line);
    uint8_t width = measure(label);
    uint8_t limit = value ? 145u-measure(value) : 146u;
    uint8_t wide = !value && width > 122u;
    uint8_t x = wide ? (160u-width)/2u : 24u;
    if (width > 146u || (!wide && width+x > limit)) { v.invalid = 4; return; }
    if (!wide && selected) print(13u,"A",PAPER);
    else if (!wide) {
        ink(15u,2u,GOLD); ink(14u,3u,GOLD); ink(16u,3u,GOLD); ink(15u,4u,GOLD);
    }
    print(x,label,PAPER);
    if (value) print(146u-measure(value),value,PAPER);

    /* Longer captions use the edge tiles. The opening layout can retain
     * its two spare gutters while the compact reading rows use the width. */
    static const uint8_t left[] = {0x1fu,0x3fu,0x7fu,0x7fu,0x7fu,0x7fu,0x3fu,0x1fu};
    static const uint8_t right[] = {0xf8u,0xfcu,0xfeu,0xfeu,0xfeu,0xfeu,0xfcu,0xf8u};
    uint8_t first = wide ? 0u : 1u, last = wide ? 19u : 18u;
    for (uint8_t tile=first; tile<=last; ++tile) {
        uint8_t *p = v.line+tile*16u;
        for (uint8_t y=0; y<8u; ++y,p+=2) {
            uint8_t fill = tile==first ? left[y] : tile==last ? right[y] : 0xffu;
            if (selected) {
                p[1] = fill & (uint8_t)~p[0];
                p[0] = 0;
            } else if (!y || y==7u) p[0] |= fill;
            else if (tile==first) p[0] |= fill & (uint8_t)~(fill>>1);
            else if (tile==last) p[0] |= fill & (uint8_t)~(fill<<1);
        }
    }
}

void house_button(const char *label, uint8_t selected) MINE_BANKED
{
    house_button_price(label,0,selected);
}

#else
#include "dialogue.inc"
#endif

// Four corners occupy only two objects on any scanline. A dark outside
// stroke keeps the reticle legible on lit windows as well as dark doors.
static const uint16_t enamel[] = {0,0x1022,0x36ff,0x6bff};
static const uint16_t leather[] = {0,0x1022,0x2116,0x475f};
static const uint16_t dust[] = {0,0x2974,0x2e1e,0x475f};
static const uint8_t marks[] = {
    0xfe,0, 0x82,0x7c, 0xba,0x44, 0xa0,0x40, 0xa0,0x40, 0xa0,0x40, 0xe0,0, 0,0,
    0x60,0, 0xd0,0x60, 0xe8,0x70, 0xf4,0x78, 0xe8,0x70, 0xd0,0x60, 0x60,0, 0,0
};

#ifdef MINE_CAMPAIGN
/* The title and the pause menu can open the Field Codex without ever
 * visiting Saint Orra. Both must install the same door and line marks. */
void house_marks(void) MINE_BANKED
{
    hal_load_obj(2,marks);
}
#endif

static void point(void)
{
    if (house.page == H_TOWN) {
#ifdef MINE_HOURS
        hours_opening_city_focus(house.site);
#else
        static const uint8_t xs[] = {31,129,34,131}, ys[] = {44,48,89,82};
        uint8_t x=xs[house.site], y=ys[house.site], r=10u+((v.frame>>5)&1u);
        if (house.ward & 1u) x = 159u - x;
        hal_sprite(0,x+8u-r,y+16u-r,0,0);
        hal_sprite(1,x+r,y+16u-r,0,0x20);
        hal_sprite(2,x+8u-r,y+8u+r,0,0x40);
        hal_sprite(3,x+r,y+8u+r,0,0x60);
#endif
    }
#ifndef MINE_HOURS
    else if (v.choices) {
        hal_sprite(0,11u,16u+8u*(v.focus+house.cursor),1u,0u);
    }
#endif
}

#ifndef MINE_HOURS
#include "station_street.h"
#endif

static void animation(void)
{
    uint8_t mask;
    if (v.art == ART_TOWN || v.art == ART_WELL)
        mask = ((v.frame & 8u) ? 1u : 0u) | ((v.frame & 16u) ? 2u : 0u) | ((v.frame & 32u) ? 4u : 0u);
    else if (v.art == ART_BOOK) mask = 0;
    else {
        /* A short blink followed by an irregular pair of syllables. */
        mask = (v.frame >= 93u && v.frame < 100u) || (v.frame >= 203u && v.frame < 208u) ? 1u : 0u;
        if (house.page != H_OFFER && house.page != H_SIGNED &&
            ((v.frame >= 10u && v.frame < 18u) || (v.frame >= 23u && v.frame < 30u) ||
             (v.frame >= 39u && v.frame < 50u) || (v.frame >= 61u && v.frame < 67u))) mask |= 2u;
        if (v.art == ART_MASTER && (v.frame & 16u)) mask |= 4u;
    }
    if (mask != v.mask) {
        for (uint8_t i=0; i<v.count; ++i) {
            const HousePatch *p = &v.patch[i];
#ifdef MINE_HOURS
            if (p->x>=DIAL_COLUMN && p->y<3u) continue;
#endif
            if ((mask ^ v.mask) & p->group)
                hal_window_row(p->x,p->y,1,(mask & p->group) ? &p->alt : &p->base,0);
        }
        v.mask = mask;
    }
#ifndef MINE_HOURS
    if (!(v.frame & 31u)) point();
    if (v.art == ART_TOWN && !(v.frame & 1u)) station_street();
#endif
    ++v.frame;
}

static uint8_t illustration(void)
{
    static const uint8_t site_art[] = {ART_BANK,ART_CLUB,ART_RIDER,ART_WELL};
    switch (house.page) {
    case H_TOWN: return ART_TOWN;
    case H_RETURN: return ART_MASTER;
    case H_BOOK: return ART_BOOK;
    case H_OFFER: case H_SIGNED: case H_ENCOUNTER:
    case H_BROKER: case H_TELLER: case H_SHRINE: return site_art[house.site];
    default: return ART_RIDER;
    }
}

static void text_map(uint8_t first, uint8_t repeat)
{
    static const uint8_t palette[] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    static const uint8_t blank[20] = {0};
    uint8_t ids[20];
    for (uint8_t y=first; y<18u; ++y) {
        if (repeat && (y == 14u || y == 17u)) continue;
        uint8_t tile = text_slot(y);
        for (uint8_t x=0; x<20u; ++x) ids[x]=tile++;
#ifdef MINE_HOURS
        if (v.alternate && (y==15u || y==16u)) ids[0]=95u;
#endif
        hal_window_row(0,y,20,ids,text_bank(y) ? palette : blank);
    }
}

/* The map beneath the window belongs to the field camera. It can hold a
 * dark interleaf while its replacement illustration is uploaded. Turning
 * the LCD off here would flash white on every visit. */
static void interleaf(void)
{
    static const uint16_t dark[32] = {
        4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,
        4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130
    };
    static const uint8_t paper[16] = {0};
    static const uint8_t tiles[20] = {95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95};
    static const uint8_t attrs[20] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    hal_sky_disable();
    hal_vsync();
    hal_show_objects(0u);
    hal_bg_palettes(8u,dark);
    hal_view(0,144,0);
    hal_vsync();
    for (uint8_t i=0;i!=40u;++i) hal_hide_sprite(i);
    hal_obj_palette(0,enamel);
    hal_obj_palette(1,leather);
    hal_obj_palette(2,dust);
    hal_load_obj(2,marks);
    hal_extra_obj(2u,8u,street_objects);
    hal_zoom_bg_pattern(1u,87u,8u,house_seal);
    hal_zoom_bg_pattern(1u,95u,1u,paper);
    for (uint8_t y=0;y<18u;++y) hal_bg_row(0,y,20,tiles,attrs);
    static const uint8_t seal[] = {87,88,89,90,91,92,93,94};
    hal_bg_row(8u,8u,4u,seal,attrs);
    hal_bg_row(8u,9u,4u,seal+4,attrs);
    hal_bg_palettes(1u,house_brass);
}

static void draw(void)
{
    uint8_t art = illustration();
    v.ready = 0;
    if (v.art == ART_TOWN) house.street_frame = v.frame;
    v.frame = art == ART_TOWN ? house.street_frame : 0;
    v.choices = 0;
    if (v.art == art && art >= ART_RIDER && art <= ART_WELL) {
        v.alternate ^= 1u;
        v.mask = 0xffu;
        hal_hide_sprite(0);
#ifdef MINE_HOURS
        overture_dialogue();
#else
        dialogue();
#endif
        hal_vsync();
        text_map(10u,1u);
        point();
        v.ready = 1u;
        return;
    }
    if (!v.art) interleaf();
    else {
        hal_view(0,144,0);
        for (uint8_t i=0; i<10u; ++i) hal_hide_sprite(i);
        hal_vsync();
    }
    v.art = art;
    v.mask = v.alternate = 0u;
    switch (v.art) {
    case ART_BOOK:
        v.count=0;
        hal_bg_palettes(1u,house_brass);
        break;
    case ART_TOWN:
#ifdef MINE_HOURS
        hours_opening_city();
#else
        if (house.ward & 2u) load_foundry();
        else load_orra();
#endif
        break;
    case ART_BANK: load_director(); break;
    case ART_CLUB: load_broker(); break;
    case ART_MASTER: load_master(); break;
    case ART_WELL: load_veil(); break;
    default: load_rider(); break;
    }
    text_map(art == ART_TOWN ? 14u : art == ART_BOOK ? 0u : 10u,0u);
#ifdef MINE_HOURS
    if (v.art == ART_TOWN) overture_town();
    else overture_dialogue();
#else
    if (v.art == ART_TOWN) { town_panel(); station_street(); }
    else dialogue();
#endif
#ifdef MINE_HOURS
    shift_dial_book(DIAL_CURTAIN);
    memset(v.line,0,144u);
#endif
    point();
    hal_show_objects(1u);
    hal_view(0,0,0);
    v.ready = 1u;
}

#ifdef MINE_HOURS
typedef struct {
    uint8_t scene, site, row, frame, back;
} OpeningNavigation;

static void restore_ledger(OpeningNavigation *nav)
{
    house.page = nav->scene;
    house.site = nav->site;
    house.cursor = nav->row;
    v.frame = nav->frame;
    v.ledger_visit = 0;
}

static uint8_t opening_input(OpeningNavigation *nav, uint8_t pad, uint8_t pressed)
{
    uint8_t page = house.page;
    if (pressed & (UI_SELECT|UI_START)) {
        if (pressed!=pad || (pad!=UI_SELECT && pad!=UI_START)) return 0;
        uint8_t frame = v.frame, site = house.site, row = house.cursor;
        uint8_t offer = house.offer, lender = house.return_page;
        if (page==H_TOWN) house.street_frame = frame;
        uint8_t result = hours_opening_shortcut(pad);
        if (result) {
            nav->back = 0;
            house.page = page;
            house.site = site;
            house.cursor = row;
            house.offer = offer;
            house.return_page = lender;
            if (result==2u && page!=H_BOOK) {
                nav->scene = page;
                nav->site = site;
                nav->row = row;
                nav->frame = frame;
                house.page = H_BOOK;
                house.cursor = 0;
                v.ledger_visit = 1;
            }
            v.frame = frame;
            return 1;
        }
        return 0;
    }

    /* These pages have no lens to switch. A combined press must never
     * accept a contract or leave an unsigned offer behind. */
    if ((pad & (UI_A|UI_B)) == (UI_A|UI_B)) { nav->back = 0; return 0; }
    if (pad & UI_B) {
        if (page==H_DEED) return 0;
        if (page==H_TOWN) {
            if (pressed & UI_B) house_act(UI_B);
            return 0;
        }
        if (pressed & UI_B) nav->back = 1;
        else if (nav->back && ++nav->back > HOLD_EXIT_FRAMES) {
            nav->back = 0;
            if (v.ledger_visit && nav->scene==H_DEED) {
                restore_ledger(nav);
                return 1;
            }
            v.ledger_visit = 0;
            house.page = house.away ? H_TOWN : H_FIELD;
            house.cursor = 0;
        }
        return 0;
    }

    if ((pressed & UI_A) && pad!=UI_A) return 0;
    if (nav->back || ((pressed & UI_A) && v.ledger_visit)) {
        nav->back = 0;
        if (v.ledger_visit) { restore_ledger(nav); return 1; }
        house_act(UI_B);
        return 0;
    }
    if (pressed) house_act(pressed);
    return 0;
}
#endif

void house_play(void) MINE_BANKED
{
    uint8_t previous = hal_pad(), timer = 0;
    v.invalid = v.art = v.ready = 0;
#ifdef MINE_HOURS
    OpeningNavigation opening = {0};
    v.ledger_visit = 0;
#endif
    memset(v.line,0,sizeof v.line);
#ifdef MINE_CAMPAIGN
    if (house.page == H_AT_MINE) ui_find_lift();
    if (house.page == H_CAMPAIGN) {
        campaign_bank(BOOK_BANK,0);
        v.ready = v.art = v.invalid = 0;
        interleaf();
        campaign_play();
        guide_open = house.page == H_DEED ? R.tutor[0] : 0;
        campaign_bank(FIELD_BANK,0);
        v.ready = v.art = 0;
        memset(v.line,0,sizeof v.line);
    }
    if (guide_open) {
        if (house.page == H_TUTOR) interleaf();
        if (tutorial_opening()) previous = hal_pad();
    }
    if (!house.page) {
        house_resume_view();
        return;
    }
#endif
    draw();
#ifdef MINE_HOURS
    previous = hal_pad();
#endif
    while (house.page) {
        hal_vsync();
        animation();
#ifdef MINE_CAMPAIGN
        score_opening();
#endif
        uint8_t pad = hal_pad(), pressed = pad & (uint8_t)~previous;
        uint8_t page = house.page, site = house.site, row = house.cursor;
        previous = pad;
#ifdef MINE_HOURS
        if (opening_input(&opening,pad,pressed)) {
            uint8_t frame = v.frame;
            v.art = v.ready = v.invalid = 0;
            memset(v.line,0,sizeof v.line);
            draw();
            v.frame = frame;
            previous = hal_pad();
            continue;
        }
#else
        if (pressed) house_act(pressed);
#endif
        if (page == H_TOWN && house.page == H_TOWN && ++timer == MINE_FRAMES_PER_TICK) {
            timer=0;
            house_tick();
#ifdef MINE_HOURS
            if (house.condition<NEWS_RECEIVED) station_post();
#endif
        }
#ifdef MINE_CAMPAIGN
        if (guide_open && page != house.page && tutorial_opening()) previous = hal_pad();
#endif
        if (!house.page) break;
        if (page != house.page) {
#ifdef MINE_HOURS
            if (house.page == H_AT_MINE) ui_find_lift();
#endif
            draw();
#ifdef MINE_HOURS
            previous = hal_pad();
#endif
        } else if (site != house.site) {
            point();
#ifdef MINE_HOURS
            overture_place();
#else
            site_panel();
#endif
        } else if (row != house.cursor) {
#ifdef MINE_HOURS
            overture_repaint(row);
#else
            point();
#endif
        }
    }
    v.ready = 0;
    house_resume_view();
}
