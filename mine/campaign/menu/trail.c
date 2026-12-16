#include <string.h>
#include "menu/layout.h"
#include "hours/field.h"
#include "reach.h"

#ifdef MINE_BANKED_ROM
__at (0xdc80) MenuState menu_state;
#else
MenuState menu_state;
#endif

/* Reusable navigation state, outside the campaign, in WRAM bank two.
 * Keep map, action and reading focus even if a full illustration replaces
 * every tile and the cached type underneath it. */
void menu_attach(void) MINE_BANKED
{
    memset(&MN,0,sizeof MN);
    memset(MN.guard,0x69,sizeof MN.guard);
    MN.place=NONE;
}

void menu_capture(uint8_t index) MINE_BANKED
{
    ReturnPoint *saved=MN.previous+index;
    saved->origin=MN.offset;
    saved->mark=U.mark;
    saved->code=U.code;
    saved->arg=U.arg;
    saved->flags=MN.details;
    saved->bill=U.has_bill;
    saved->result=U.result;
    saved->open=U.open_cash;
    saved->draft=U.draft;
}

void menu_restore(uint8_t index) MINE_BANKED
{
    const ReturnPoint *saved=MN.previous+index;
    MN.offset=saved->origin;
    U.mark=saved->mark;
    U.code=saved->code;
    U.arg=saved->arg;
    MN.details=saved->flags;
    U.has_bill=saved->bill;
    U.open_cash=saved->open;
    U.result=saved->result;
    U.draft=saved->draft;
    MN.restoring=1;
}

/* Append-only displays of an old receipt cannot safely survive another
 * transaction. Nor can a second unsigned quote or an Exchange draft.
 * Collapse just those frames, retaining the pages the player opened. */
void menu_stop(void) MINE_BANKED
{
    uint8_t size=0;
    for (uint8_t i=0;i<U.depth;++i) {
        uint8_t page=U.back[i].page;
        if (page==PG_NEWS || page==PG_CONFIRM || page==PG_FREIGHT ||
            page==PG_RESTORE || page==PG_RESTART || page==PG_FILE ||
            page==PG_BAD || page==PG_TRACE) continue;
        if (size!=i) {
            U.back[size]=U.back[i];
            MN.previous[size]=MN.previous[i];
        }
        if (page==PG_GOOD || page==PG_WARD) MN.previous[size].mark=0;
        MN.previous[size].bill=0;
        ++size;
    }
    U.depth=size;
    if (U.flags && R.where==R.active) ui_refresh_context();
}

void menu_motion(void) MINE_BANKED
{
    if (U.page==PG_TOWN || U.page==PG_WORLD) {
        MN.live=U.page;
        MN.place=U.page==PG_TOWN ? U.city : R.focus;
        MN.lens=U.overlay;
    }
}

/* Remember individual context tabs on re-entry through an ordinary
 * link. Never reopen a transaction or change Core's Go default. */
void menu_remember(void) MINE_BANKED
{
    switch (U.page) {
    case PG_UPKEEP: case PG_SHEET: case PG_SCIENCE: case PG_SECURITY:
    case PG_RISK: case PG_REPORT: case PG_OFFICERS: case PG_CANDIDATES:
    case PG_TITLES: case PG_SUPPLY: case PG_CREWS: case PG_MANUAL:
        if (U.page==PG_MANUAL && U.ref!=HI_INDEX) return;
        break;
    default: return;
    }
    uint8_t i;
    for (i=0;i<5u;++i)
        if (MN.remember_page[i]==U.page && MN.remember_ref[i]==U.ref) break;
    if (i==5u) {
        i=MN.recent;
        MN.recent=i==4u ? 0 : i+1u;
    }
    MN.remember_page[i]=U.page;
    MN.remember_ref[i]=U.ref;
    MN.remember_tab[i]=U.tab;
    MN.remember_xy[i]=(U.leaf<<4)|(U.cursor&15u);
}

void menu_recall(void) MINE_BANKED
{
    for (uint8_t i=0;i<5u;++i) if (MN.remember_page[i]==U.page && MN.remember_ref[i]==U.ref) {
        U.tab=MN.remember_tab[i];
        U.leaf=MN.remember_xy[i]>>4;
        U.cursor=MN.remember_xy[i]&15u;
        return;
    }
}

void menu_forget(uint8_t index) MINE_BANKED
{
    uint8_t n=--U.depth-index;
    if (n) {
        memmove(U.back+index,U.back+index+1,n*sizeof(Bookmark));
        memmove(MN.previous+index,MN.previous+index+1,n*sizeof(ReturnPoint));
    }
}

void menu_record(void) MINE_BANKED
{
    /* A route is saved by value. Maps use two view parameters in place
     * of list coordinates. Reader positions are always local to a leaf. */
    if (U.depth==MENU_HISTORY) menu_forget(0);
    Bookmark *b=U.back+U.depth;
    menu_capture(U.depth++);
    b->page=U.page;
    b->tab=U.tab;
    b->ref=U.ref;
    b->cursor=(U.leaf<<4)|U.cursor;
    if (U.page==PG_WORLD || U.page==PG_TOWN) {
        b->ref=(U.overlay<<7)|(U.anchor<STATIONS ? U.anchor+1u : 0u);
        b->cursor=U.page==PG_WORLD ? R.focus : U.city;
    }
}
