/* One entry point for the bound books. Row zero belongs to a subject
 * strip when there is more than one subject. An extra leaf is always
 * reached vertically. Article links are ordinary pushed pages. */
#include "type.h"
#include "cabinet.h"
#include "sheets.h"
#include "cases.h"
#include "appeals.h"
#include "articles.h"
#include "workers.h"
#include "research.h"
#include "relics.h"
#include "fuel.h"

/* One scratch name, copied to the compositor at the call site. No ROM
 * pointer or named string can be retained across a change of bank. */
const char *hours_person(uint8_t index) MINE_BANKED
{
    static char label[16];
    hours_name(index-1u,label);
    return label;
}

uint8_t hours_tabs(uint8_t page,uint8_t ref) MINE_BANKED
{
    switch (page) {
    case PG_DESK: case PG_CABINET: return HOURS_CABINET_TABS;
    case PG_SHEET: return hours_sheet_tabs(ref);
    case PG_OFFICE: return ref==NONE ? HOURS_ARTICLE_COUNT : 1;
    case PG_CANDIDATES: return 3;
    case PG_APPEAL: case PG_FACTIONS: case PG_FACTION: case PG_HOURS_MARKET: case PG_SUPPLY:
    case PG_RISK: case PG_SECURITY: case PG_CREWS: case PG_HOURS_DISPATCH: return 2;
    case PG_CASES: case PG_TREASURY: return 4;
    case PG_SCIENCE: return HOURS_SCHOOLS;
    default: return 1;
    }
}

uint8_t hours_chunks(uint8_t page,uint8_t ref,uint8_t tab) MINE_BANKED
{
    switch (page) {
    case PG_DESK: case PG_CABINET: return hours_cabinet_chunks(tab);
    case PG_SHEET: return hours_sheet_chunks(ref,tab);
    case PG_CANDIDATES: case PG_POST: return 4;
    case PG_OFFICERS: return 3;
    case PG_OFFICE: return ref==NONE ? 2 : 1;
    case PG_WATCH: case PG_HOURS_DISPATCH: return 2;
    case PG_PORT: return ref<WARDS ? 2 : 1;
    case PG_RISK: return tab ? 4u : 1u;
    case PG_CREWS: return hours_crew_chunks(ref,tab);
    case PG_MANUAL: return hours_manual_chunks(ref);
    case PG_APPEAL: return hours_appeal_chunks(ref,tab);
    case PG_CASE:
        if (ref>=HOURS_CASES || HRS.cases[ref]>=CASE_CLOSED) return 1;
        return HRS.cases[ref]==CASE_FIRST_VERDICT ? 3u : 2u;
    default: return 1;
    }
}

static void title(uint8_t y,uint8_t i,const char *word)
{
    if (i) add(y,"  ");
    if (i==U.tab) add(y,"[");
    add(y,word);
    if (i==U.tab) add(y,"]");
}

void hours_caption(uint8_t y,uint8_t tag) MINE_BANKED
{
    switch (tag) {
    case PG_DESK: case PG_CABINET: hours_cabinet_caption(y); break;
    case PG_SHEET: hours_sheet_caption(y); break;
    case PG_OFFICE: hours_article_caption(y); break;
    case PG_SCIENCE: hours_science_caption(y); break;
    case PG_CASES: case PG_TREASURY: hours_case_caption(y); break;
    case PG_APPEAL:
        title(y,0,U.ref==NONE ? "Gaols" : "Witness");
        title(y,1,U.ref==NONE ? "Heights" : "Ruling");
        break;
    case PG_CANDIDATES: title(y,0,"Mine"); title(y,1,"Rail"); title(y,2,"Ward"); break;
    case PG_FACTIONS: title(y,0,"Families"); title(y,1,"Institutions"); break;
    case PG_FACTION: title(y,0,"Terms"); title(y,1,"Record"); break;
    case PG_HOURS_MARKET: title(y,0,"Forecast"); title(y,1,"Rates"); break;
    case PG_SUPPLY: title(y,0,"Bunker"); title(y,1,"Standing bid"); break;
    case PG_CREWS: title(y,0,"Crew"); title(y,1,"Stations"); break;
    case PG_RISK: title(y,0,"Forecast"); title(y,1,"Defences"); break;
    case PG_SECURITY: title(y,0,"Permanent works"); title(y,1,"Gear"); break;
    case PG_HOURS_DISPATCH: title(y,0,"Orders"); title(y,1,"Drills"); break;
    }
}

void hours_page(void) MINE_BANKED
{
    switch (U.page) {
    case PG_DESK: case PG_CABINET: hours_page_cabinet(); break;
    case PG_OFFICERS: case PG_OFFICER: case PG_CANDIDATES: case PG_CANDIDATE:
    case PG_WATCH: case PG_POST: hours_page_roster(); break;
    case PG_OFFICE:
        if (U.ref==NONE) hours_page_articles();
        else hours_page_roster();
        break;
    case PG_FACTIONS: case PG_FACTION: hours_page_factions(); break;
    case PG_HOURS_MARKET: hours_page_market(); break;
    case PG_PLANS: case PG_ORDERS: hours_page_plans(); break;
    case PG_CREWS: hours_page_crews(); break;
    case PG_SUPPLY: hours_page_supply(); break;
    case PG_CASES: case PG_CASE: hours_page_cases(); break;
    case PG_APPEAL: hours_page_appeal(); break;
    case PG_TREASURY: hours_page_treasury(); break;
    case PG_RELIC: hours_page_relic(); break;
    case PG_MANUAL: hours_page_manual(); break;
    case PG_SHEET: hours_page_sheets(); break;
    case PG_RISK: hours_page_risk(); break;
    case PG_TRAINING: hours_page_training(); break;
    case PG_SECURITY: hours_page_security(); break;
    case PG_SCIENCE: case PG_TECHNIQUE: hours_page_science(); break;
    case PG_HOURS_DISPATCH: hours_page_tactics(); break;
    case PG_PORT: hours_page_region(); break;
    default: U.invalid=250; return;
    }
    if (!U.line[17][0]) footer(U.choices ? "A Choose    B Back" : "B Back");
}
