/* One optional, modal field card. The game clock is advanced by the
 * caller, never by this reading loop. Both routes through the first
 * accident use exactly the same journal as the House. */
#include "album.h"
#include "tutorial.h"

typedef char LessonsFit[(TIP_COUNT-1)<=(sizeof(R.tutor)-1u)*8u ? 1 : -1];

static uint8_t bit(uint8_t id)
{
    return 1u<<((id-1u)&7u);
}

uint8_t tutorial_seen(uint8_t id) MINE_BANKED
{
    return R.tutor[1u+((id-1u)>>3)]&bit(id);
}

#ifdef MINE_BANKED_ROM
#include <string.h>
#include "face.h"
#include "hal.h"
#include "score.h"
#include "transfer.h"
#include "tutor_ink.h"
#ifdef MINE_HOURS
#include "hours/shift_dial.h"
#include "menu/layout.h"
#endif
#define v house_video
#include "letterpress.h"

typedef char GuideFits[sizeof(House)<=0x2cu ? 1 : -1];
__at (0xdc3c) uint8_t guide_open;

enum { ETCH=1, GOLD, PAPER };
#define PORTRAIT 228u

/* The engraving occupies tiles 0..127. Five rows of movable type
 * follow it. The clerk and his expressions fit above both in VRAM. */
static void portrait(void)
{
    uint8_t tile=PORTRAIT;
    for (uint8_t row=0;row<5u;++row) {
        uint8_t ids[5];
        for (uint8_t col=0;col<5u;++col) {
            ids[col]=tile+col;
            uint8_t *p=v.line+16u*col;
            for (uint8_t y=0;y<8u;++y) {
                const uint8_t *q=quill[8u*row+y]+2u*col;
                *p++=*q++;
                *p++=*q;
            }
        }
        hal_zoom_bg_pattern(0,tile,5,v.line);
        hal_window_row(0,row,5,ids,quill_ink[row]);
        tile+=5;
    }
    hal_zoom_bg_pattern(0,tile,2,quill_motion);
}

static void motion(uint8_t frame)
{
    uint8_t mask=(frame>>3)&7u;
    if ((frame>=86u && frame<94u) || (frame>=192u && frame<198u)) mask|=8u;
    if ((frame>=6u && frame<14u) || (frame>=20u && frame<27u) ||
        (frame>=38u && frame<51u)) mask|=16u;
    uint8_t changed=mask^v.mask;
    if (!changed) return;
    if (changed&7u) {
        for (uint8_t i=0;i<v.count;++i) {
            const HousePatch *p=&v.patch[i];
#ifdef MINE_HOURS
            if (p->x>=DIAL_COLUMN && p->y<3u) continue;
#endif
            if (p->x>=5u && (changed&p->group))
                hal_window_row(p->x,p->y,1,(mask&p->group) ? &p->alt : &p->base,0);
        }
    }
    if (changed&8u) {
        uint8_t eye=PORTRAIT+((mask&8u) ? 25u : 12u);
        hal_window_row(2,2,1,&eye,0);
    }
    if (changed&16u) {
        uint8_t beak=PORTRAIT+((mask&16u) ? 26u : 18u);
        hal_window_row(3,3,1,&beak,0);
    }
    v.mask=mask;
}

#ifdef MINE_HOURS
void menu_tutor_plate(void) MINE_BANKED
{
    v.mask=0;
    portrait();
}

void menu_tutor(uint8_t frame) MINE_BANKED
{
    motion(frame);
}
#else
static void mirror(uint8_t x,uint8_t y,uint8_t hue)
{
    ink(x,y,hue);
    ink(159u-x,y,hue);
}

static void rule(uint8_t end)
{
    for (uint8_t x=4;x<end;++x) mirror(x,3,x>=8u && x<14u ? GOLD : ETCH);
    mirror(end,2,GOLD); mirror(end,4,GOLD);
    mirror(end+1u,3,GOLD); mirror(end,3,PAPER);
}

static void panel(uint8_t y)
{
    uint8_t tile=y<10u ? 128u+(y-5u)*20u : 96u+(y-10u)*20u;
    uint8_t ids[20],attrs[20];
    for (uint8_t i=0;i<20u;++i) { ids[i]=tile+i; attrs[i]=y<10u ? 0u : 8u; }
    memset(v.line,0,sizeof v.line);
    for (uint8_t r=0;r<8u;++r) {
        if ((y!=5u || r>=3u) && (y!=17u || r<=3u)) mirror(2,r,ETCH);
    }
    if (y==5u || y==17u || y==15u) {
        rule(76);
        if (y!=15u) {
            for (uint8_t i=0;i<4u;++i) {
                mirror(3u+i,y==5u ? 7u-i : i,GOLD);
                mirror(8u+i,y==5u ? 7u : 0u,ETCH);
            }
        }
    } else if (y!=7u && y!=11u) {
        const char *s=U.line[y];
        uint8_t width=measure(s),x=(160u-width)>>1;
        if (width>142u) { U.invalid=y+1u; return; }
        if (y==6u || y==12u) rule(x-5u);
        print(x,s,(y==6u || y==12u || y==16u) ? GOLD : PAPER);
    }
    hal_zoom_bg_pattern(y>=10u,tile,20,v.line);
    hal_window_row(0,y,20,ids,attrs);
}

/* A held signature, an order or a zoom chord must never dismiss a new
 * card. Likewise wait for release before returning the pad to the game.
 * Leave all forty objects hidden until the next complete scene is ready. */
static void present(uint8_t id,uint8_t review)
{
    U.ready=0;
    hal_hold_sprites();
    for (uint8_t n=0;n<40u;++n) hal_hide_sprite(n);
    hal_view(0,144,0);
    hal_vsync();
    if (U.in_transit) { passage_end(); U.in_transit=0; }
    v.count=v.mask=v.invalid=0;
    paint_scene(tutorial_lesson(id,review));
    portrait();
    for (uint8_t y=5;y<18u;++y) panel(y);
#ifdef MINE_HOURS
    shift_dial_book(DIAL_CURTAIN);
#endif
    hal_view(0,0,0);
    hal_vsync();
    U.quiet=id;
    uint8_t armed=!hal_pad(),closing=0,frame=0;
    for (;;) {
        hal_vsync();
        motion(frame++);
        if (house.page==H_CAMPAIGN) page_music(); else score_opening();
        uint8_t pad=hal_pad();
        if (!pad) {
            if (closing) break;
            armed=1;
        } else if (armed && !closing) {
            if (pad&(UI_A|UI_B)) closing=1;
            else if (!review && (pad&UI_START)) {
                R.tutor[0]=0;
                closing=1;
            }
        }
    }
    U.quiet=0;
    hal_view(0,144,0);
    hal_vsync();
    /* The popup reused the window map, portrait and type cache. */
    U.last_page=U.last_art=U.initialized=0;
}

#endif

static uint8_t offer(uint8_t id)
{
    if (!id || !R.tutor[0] || tutorial_seen(id)) return 0;
    R.tutor[1u+((id-1u)>>3)]|=bit(id);
#ifdef MINE_HOURS
    if (house.page==H_CAMPAIGN) return id;
    menu_opening(id);
#else
    present(id,0);
#endif
    return 1;
}

/* Only transition on information that has reached the player. In
 * particular, CABLE_SNAPPED is indistinguishable from a working lift
 * in Saint Orra until Inez delivers her dispatch. */
static uint8_t first_lesson(void)
{
    switch (house.page) {
    case H_DEED: return TIP_DEED;
    case H_TOWN:
        if (house.condition<NEWS_RECEIVED) return TIP_RIDER;
        return house.loan ? TIP_NONE : TIP_CREDIT;
    case H_OFFER:
        if (house.offer==GROWTH_NOTE) return TIP_AUDIT;
        return house.offer==TITHES ? TIP_TITHE : TIP_NOTE;
    case H_FIELD:
        if (house.condition<NEWS_RECEIVED) return TIP_DRILL;
        return house.loan ? TIP_FIT : TIP_BILL;
    case H_TUTOR: return TIP_FREIGHT;
    default: return TIP_NONE;
    }
}

uint8_t tutorial_opening(void) MINE_BANKED
{
    uint8_t id=first_lesson();
    if (!id) return 0;
    uint8_t old=campaign_bank(BOOK_BANK,0);
    uint8_t shown=offer(id);
    guide_open=R.tutor[0];
    if (house.page==H_TUTOR) {
        house.page=H_FIELD;
        guide_open=0;
    }
    campaign_bank(old,0);
    if (shown) v.art=v.ready=0;
    return shown;
}

uint8_t tutorial_house(void) MINE_BANKED
{
    if (!R.ready || R.ending) return 0;
    switch (U.page) {
#ifdef MINE_HOURS
    case PG_CABINET: return offer(TIP_HOUSE);
    case PG_PLANS: case PG_CREWS: case PG_SUPPLY: return offer(TIP_WORKS);
    case PG_CANDIDATES: case PG_OFFICE: return offer(TIP_HIRE);
    case PG_RISK: case PG_SECURITY: return offer(TIP_UPKEEP);
    case PG_CASES: return offer(TIP_RANGE);
    case PG_HOURS_MARKET: return offer(TIP_MARKET);
    case PG_SCIENCE: return offer(TIP_STUDY);
#endif
    case PG_INTRO: case PG_DESK: return offer(TIP_HOUSE);
    case PG_WORKS: return offer(TIP_WORKS);
    case PG_SHIFT: return offer(TIP_SHIFT);
    case PG_BOOK: return offer(TIP_BOOK);
    case PG_GOAL: return offer(TIP_GOAL);
    case PG_LETTERS: return offer(TIP_MAIL);
    case PG_OFFICERS: return offer(TIP_HIRE);
    case PG_UPKEEP: return offer(TIP_UPKEEP);
    case PG_WORLD: return offer(TIP_WORLD);
    case PG_RIDE: return offer(TIP_RIDE);
    case PG_LAND: return U.ref<DISTRICT && !R.site[U.ref].owned ? offer(TIP_CLAIM) : 0;
    case PG_RANGE: return offer(TIP_RANGE);
    case PG_ROLL: case PG_SERVICE: return offer(TIP_CHARTER);
    case PG_LINES: return offer(TIP_LINES);
    case PG_LINK: return offer(TIP_LINK);
    case PG_TOWN: return offer(TIP_TOWN);
    case PG_WARD: return offer(TIP_WARD);
    case PG_BLOCK: return offer(TIP_BLOCK);
    case PG_PRECINCT: return offer(TIP_PRECINCT);
    case PG_COUNCIL: return offer(TIP_COUNCIL);
    case PG_LOANS: return offer(TIP_LOANS);
    case PG_NOTEBOOK: return offer(TIP_LEND);
    case PG_MARKET: return offer(TIP_MARKET);
    case PG_RECIPES: return offer(TIP_RECIPES);
    case PG_MILL: return offer(TIP_MILL);
    case PG_SOCKET: return offer(TIP_SOCKET);
    case PG_LAB: return offer(TIP_STUDY);
    case PG_CHAPEL: return !R.pact ? offer(TIP_CHAPEL) : 0;
    case PG_MOUNT: return R.victory ? offer(TIP_MOUNT) : 0;
    case PG_CLASH: return offer(TIP_CLASH);
    default: return 0;
    }
}
#endif

void tutorial_option(uint8_t id) MINE_BANKED
{
    if (!id) R.tutor[0]^=1u;
#if defined(MINE_BANKED_ROM) && !defined(MINE_HOURS)
    else if (id<TIP_COUNT) present(id,1);
#endif
}
