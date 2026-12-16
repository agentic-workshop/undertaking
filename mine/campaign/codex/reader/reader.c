#include <string.h>
#include <gb/gb.h>
#include "album.h"
#include "hal.h"
#include "game.h"
#include "title.h"
#include "codex_pages.h"
#include "codex/reader/reader.h"
#include "codex/specimens/plates.h"

__at (0xdc40) Reading reading;
typedef char ReadingFits[sizeof(Reading)<=0x40 ? 1 : -1];

#ifdef MINE_HOURS
#include "menu/input.h"

/* The title book has no campaign permissions. It shares the exact
 * readable pages, scrolling, link focus and Back handler with the
 * Journal instead of maintaining a second set of navigation rules. */
static void book_loop(uint8_t lesson)
{
    menu_attach();
    MN.intended=lesson ? 2u : 1u;
    U.page=lesson ? PG_LESSON : PG_CODEX;
    U.ref=lesson;
    U.cursor=U.leaf=U.depth=U.tab=U.ready=U.mark=0;
    U.first=1;
    menu_listen();
    while (U.page!=PG_NONE) {
        if (U.first) {
            page_build();
            page_render(0);
            U.first=MN.restoring=0;
        } else if (!U.ready) page_point();
        U.ready=1;
        hal_vsync();
        page_motion();
        menu_poll();
    }
    menu_silence();
    U.ready=0;
}

void menu_opening(uint8_t id) MINE_BANKED
{
    /* The early deed and street run in the field bank. Own the same
     * scratch space as the title book only for this silent interlude. */
    U.last_page=U.last_art=U.initialized=0;
    house_video.invalid=house_video.count=0;
    book_loop(id);
    hal_hold_sprites();
    for (uint8_t i=0;i<40u;++i) hal_hide_sprite(i);
    hal_view(0,144,0);
    hal_vsync();
    U.last_page=U.last_art=U.initialized=0;
}

static uint8_t browse(uint8_t known)
{
    (void)known;
    book_loop(0);
    return TRAIL_BACK;
}
#else
/* A long engraving upload can outlast a quick Back. The reader owns this
 * one-contact latch only during a page turn. Never buffer a purchase,
 * a direction, an exit, a repeat of the opening press or a lens chord.
 * The ISR must be in fixed ROM even when a picture bank is mapped. */
enum { IGNORE, RELEASE, LISTEN, BACK_DOWN, BACK_TAP };
static volatile uint8_t back_latch;
static void sample_back(void) NONBANKED
{
    if (back_latch==IGNORE || back_latch==BACK_TAP) return;
    uint8_t pad=joypad();
    if (pad&UI_A) back_latch=RELEASE;
    else if (!(pad&UI_B)) back_latch=back_latch==BACK_DOWN ? BACK_TAP : LISTEN;
    else if (back_latch==LISTEN) back_latch=BACK_DOWN;
}

/* Register before the pause shutter and the bank change. The pad is in
 * fixed hardware and back_latch is in fixed WRAM. Do not sample the
 * banked trail until the page is ready. */
static void listen(void)
{
    back_latch=RELEASE;
    CRITICAL { add_VBL(sample_back); }
}

static void present(uint8_t known)
{
    U.page=PG_CODEX;
    U.ref=reading.trail.id;
    U.leaf=reading.trail.leaf;
    U.cursor=reading.trail.cursor;
    U.invalid=0;
    memset(U.style,0,sizeof U.style);
    for (uint8_t i=0;i<18u;++i) U.line[i][0]=0;
    read_leaf(U.ref,U.leaf,known);
#ifdef MINE_HOURS
    U.bar=U.leaves>1u;
    U.first_row=U.scroll=U.marker=0;
    if (U.bar) {
        /* Start under the heading and folio. A specimen's captions are
         * part of its plate and can reach the right edge of the text. */
        U.first_row=8u*(U.style[11]==CAPTION_ROW ? 12u : U.start+2u);
        if (R.ready && U.first_row<24u) U.first_row=24u;
        uint8_t track=17u*8u-U.first_row;
        U.scroll=U.first_row+(uint16_t)track*U.leaf/U.leaves;
        U.marker=U.first_row+(uint16_t)track*(U.leaf+1u)/U.leaves;
    }
    codex_trail_arrive(&reading.trail,U.choices);
    U.cursor=reading.trail.cursor;
#endif
    page_render(0);
    hal_vsync();
    uint8_t back=back_latch;
    back_latch=IGNORE;
    if (back==BACK_DOWN || back==BACK_TAP) {
        /* Re-enter through the ordinary button debounce. A held B still
         * fires once, and an overlapping A cancels the pending action. */
        CodexTrail *t=&reading.trail;
        codex_trail_key(t,0,U.leaves,U.choices,U.param,CODEX_RECORDS);
        codex_trail_key(t,UI_B,U.leaves,U.choices,U.param,CODEX_RECORDS);
    }
}

/* This private input loop can't file an order, read a pending letter, or
 * advance a shift. All pages use the same 16-stop trail, even at the title. */
static uint8_t browse(uint8_t known)
{
    CodexTrail *t=&reading.trail;
    codex_trail_open(t);
    present(known);
    for (;;) {
        U.ready=1;
        hal_vsync();
        uint8_t event=codex_trail_key(t,hal_pad(),U.leaves,U.choices,U.param,CODEX_RECORDS);
        if (event==TRAIL_NONE) {
            if (reading.plate && !(++U.frame&15u)) codex_point(reading.plate,U.frame);
            continue;
        }
        U.ready=0;
        if (event==TRAIL_EXIT || event==TRAIL_BACK) {
            CRITICAL { remove_VBL(sample_back); }
            return event;
        }
        if (event==TRAIL_REDRAW) {
            back_latch=(t->held&(UI_A|UI_B)) ? RELEASE : LISTEN;
            present(known);
        } else {
            U.cursor=t->cursor;
            hal_hold_sprites();
            if (reading.list&DIRECTORY_ASIDE) codex_list(U.opcode,U.choices,U.cursor|0xc0u);
            page_point();
            hal_view(0,0,0);
            hal_vsync();
        }
    }
}

/* House caller. Preserve the existing bookmark stack, map coordinates,
 * officer and order fields. Only the Journal needs to be set again. */
void codex_journal(void) MINE_BANKED
{
    uint8_t cursor=U.cursor,leaf=U.leaf,ref=U.ref;
    listen();
    browse(R.ready && R.crisis);
    U.page=PG_GUIDE;
    U.ref=ref;
    U.cursor=cursor;
    U.leaf=leaf;
    U.first=1;
}

#endif

/* At title or pause the book occupies the same workspace as the House
 * menus. The caller's simulation, current lens and panel stay in bank 1. */
void codex_visit(uint8_t title) MINE_BANKED
{
    uint8_t routing=NR51_REG;
#ifndef MINE_HOURS
    listen();
#endif
    NR51_REG=0;
    if (!title) {
        hal_zoom_prepare_transition();
        hal_zoom_transition();
        hal_vsync();
    }
    campaign_bank(BOOK_BANK,0);
    memset(&U,0,sizeof U);
    house_video.invalid=house_video.count=0;
    codex_curtain();
    uint8_t exit=browse(!title && house.condition==WORKING && R.ready && R.crisis);
    U.page=PG_NONE;
    hal_hold_sprites();
    for (uint8_t i=0;i<40u;++i) hal_hide_sprite(i);
    hal_view(0,144,0);
    hal_vsync();
    if (title) hal_show_objects(0);
    campaign_bank(FIELD_BANK,0);
    ui_input(exit==TRAIL_EXIT ? UI_START : UI_B);
    if (title) {
        title_render(1);
        hal_view(0,0,0);
        hal_vsync();
    } else house_resume_view();
    NR51_REG=routing;
    mine_pad_sample=hal_pad();
}
