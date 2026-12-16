/* The first journey borrows Core without opening a live campaign.
 * The same five tabs give access to the actual ledger, Journal, Codex
 * and field notes. Work that requires a running lift opens its lesson. */
#include <string.h>
#include <gb/gb.h>
#include "menu/landmarks.h"
#include "menu/input.h"
#include "hours/field.h"
#include "codex/reader/reader.h"
#include "hal.h"
#include "game.h"
#include "tutorial.h"

uint8_t menu_prologue_target(uint8_t op,uint8_t ref) MINE_BANKED
{
    switch (op) {
    case PG_CABINET: case PG_MANUAL: case OP_CODEX: case PG_GUIDE:
    case PG_TUTOR: return 0;
    case PG_TOWN: case PG_ADDRESSES: return TIP_RIDER;
    case PG_WORLD: return TIP_WORLD;
    case PG_TITLES: return TIP_CLAIM;
    case PG_POST: case PG_OFFICERS: case PG_OFFICER: case PG_OFFICE: case PG_CANDIDATES:
        return TIP_HIRE;
    case PG_SHIFT: return TIP_SHIFT;
    case PG_SCIENCE: return TIP_STUDY;
    case PG_PICK_PIT: return ref==PG_UPKEEP ? TIP_UPKEEP : TIP_WORKS;
    case PG_LINES: case PG_STATION: return TIP_LINES;
    case PG_ROLL: return TIP_CHARTER;
    case PG_FINANCE: case OP_SAFE: return TIP_CREDIT;
    case PG_RECIPES: return TIP_RECIPES;
    case PG_TENDERS: case PG_PORT: return TIP_FREIGHT;
    case PG_MARKET: case PG_BAG: case PG_HOURS_MARKET: return TIP_MARKET;
    default: return TIP_DRILL;
    }
}

uint8_t hours_opening_shortcut(uint8_t key) MINE_BANKED
{
    if (house.condition==WORKING || (key!=UI_SELECT && key!=UI_START)) return 0;
    uint8_t field=house.page==H_FIELD;
    uint8_t routing=NR51_REG;
    if (field) {
        hal_zoom_prepare_transition();
        hal_zoom_transition();
        hal_vsync();
    }
    uint8_t old=campaign_bank(BOOK_BANK,0);
    memset(&U,0,sizeof U);
    house_video.invalid=house_video.count=0;
    codex_curtain();
    menu_attach();
    MN.intended=OPENING_CORE;
    U.page=key==UI_SELECT ? PG_DESK : PG_GUIDE;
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
    uint8_t result=MN.intended==OPENING_LEDGER ? 2u : 1u;
    guide_open=R.tutor[0];
    U.ready=0;
    hal_hold_sprites();
    for (uint8_t i=0;i<40u;++i) hal_hide_sprite(i);
    hal_view(0,144,0);
    hal_vsync();
    campaign_bank(old,0);
    if (field && result==1u) house_resume_view();
    NR51_REG=routing;
    mine_pad_sample=hal_pad();
    return result;
}
