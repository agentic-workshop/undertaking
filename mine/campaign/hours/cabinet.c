#include "type.h"
#include "reach.h"
#include "cabinet.h"
#include "leaders.h"
#include "menu/layout.h"
#include "streets.h"
#include "menu/landmarks.h"

enum CabinetTab { HC_GO, HC_STAFF, HC_WORKS, HC_TRADE, HC_TOOLS };

uint8_t hours_cabinet_chunks(uint8_t tab) MINE_BANKED
{
    (void)tab;
    return 1;
}

void hours_cabinet_caption(uint8_t y) MINE_BANKED
{
    static const char *const names[]={"Go","Staff","Work","Trade","Guide"};
    static const char *const house_tabs[]={"House","Accounts","Politics"};
    for (uint8_t i=0;i<U.tabs;++i) {
        if (i) add(y,"  ");
        if (i==U.tab) add(y,"[");
        add(y,U.page==PG_DESK ? names[i] : house_tabs[i]);
        if (i==U.tab) add(y,"]");
    }
}

static void destinations(void)
{
    option(4,PG_CABINET,0,"House");
    option(5,PG_TITLES,0,"Holdings");
    option(6,PG_TOWN,0,"City");
    option(7,PG_WORLD,0,"Region");
    uint8_t home=R.ready && R.where<PITS && R.site[R.where].owned;
    option(8,home ? PG_MINE : PG_PICK_PIT,home ? R.where : PG_MINE,"Mine books");
    option(9,PG_ADDRESSES,0,"Street directory");
}

static void pit_link(uint8_t y,uint8_t op,const char *name)
{
    uint8_t local=R.ready && R.where<PITS && R.site[R.where].owned;
    option(y,local ? op : PG_PICK_PIT,local ? R.where : op,name);
}

void menu_pick_pit(void) MINE_BANKED
{
    uint8_t page=U.ref;
    if (page!=PG_WORKS && page!=PG_MINE && page!=PG_CREWS &&
        page!=PG_SUPPLY && page!=PG_PLANS && page!=PG_UPKEEP) page=PG_MINE;
    uint8_t travel=page==PG_MINE || page==PG_WORKS;
    headline(1,page==PG_CREWS ? "Crew and stations" : page==PG_SUPPLY ? "Coal orders" :
        page==PG_PLANS ? "Plans and budget" : page==PG_UPKEEP ? "Service and patrols" :
        page==PG_WORKS ? "Mine works" : "Mine books");
    gold(2,travel ? "Visit to work in person" : "Choose a mine");
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        uint8_t y=4u+i;
        if (travel && R.where!=i) {
            option(y,PG_RIDE,R.posts[i],"Visit   ");
            add(y,site(i));
        } else option(y,page,i,site(i));
    }
}

static void office(uint8_t y,uint8_t seat,const char *name)
{
    char who[HOURS_NAME_LENGTH];
    uint8_t regent=y==11u;
    option(y,regent ? PG_POST : PG_OFFICE,regent ? CITY_COUNCIL : HOUSE_ROLE+y-7u,name);
    if (seat && seat<=STAFF && R.officer[seat-1u].hired &&
        R.officer[seat-1u].dead!=DEAD) {
        hours_name(seat-1u,who);
        add(y,who);
    } else add(y,"Vacant");
}

static void personnel(void)
{
    static const char *const posts[]={"Works   ","Purse   ","Envoy   ","Lanterns   "};
    option(4,PG_OFFICERS,0,"Company roster");
    option(5,PG_CANDIDATES,0,"Hiring hall");
    option(6,PG_OFFICE,NONE,"House rules");
    for (uint8_t i=0;i<HOURS_POSTS;++i) office(7u+i,HRS.office[i],posts[i]);
    office(11,R.regent,"Regent   ");
    option(12,PG_MANUAL,HI_OFFICE,"[i] What officers do");
}

static void works(void)
{
    option(4,PG_SHIFT,0,"Run shifts and paid jobs");
    option(5,PG_SCIENCE,0,"Patents and research");
    pit_link(6,PG_WORKS,"Mine works");
    pit_link(7,PG_CREWS,"Crew and stations");
    pit_link(8,PG_SUPPLY,"Coal orders");
    pit_link(9,PG_PLANS,"Plans and budget");
    pit_link(10,PG_UPKEEP,"Service and patrols");
    option(11,PG_LINES,NONE,"Railway network");
    option(12,PG_ROLL,0,"Charters");
}

static void trade(void)
{
    option(4,PG_MARKET,0,"Exchange and prices");
    option(5,PG_HOURS_MARKET,R.industry,"Market forecast");
    option(6,PG_BAG,0,"Warehouse");
    option(7,PG_RECIPES,GLASS,"Workshop recipes");
    option(8,PG_PORT,NONE,"Freight office");
    option(9,PG_TENDERS,0,"Freight tenders");
    option(10,R.where==CITY ? PG_FINANCE : OP_SAFE,0,"Letters of credit");
}

static void tools(void)
{
    option(4,PG_GUIDE,0,"Journal and options");
    option(5,PG_MANUAL,HI_NAVIGATION,"[i] Controller guide");
    option(6,PG_MANUAL,HI_INDEX,"[i] Definitions");
    option(7,OP_CODEX,0,"Illustrated Codex");
    option(8,PG_TUTOR,0,"Tutorials");
}

static void business(void)
{
    headline(1,"The House");
    status_line(2);
    if (U.tab==1u) {
        option(4,PG_BOOK,0,"Balance sheet");
        option(5,PG_LOANS,0,"Loans and advances");
        option(6,PG_NOTE,0,"Founding agreement");
        option(7,PG_TREASURY,0,"Heirloom treasury");
        option(9,PG_MANUAL,HI_CASH,"[i] House cash   "); money(9,R.cash);
        option(10,PG_MANUAL,HI_DEBT,"[i] City debt   "); money(10,R.debt);
    } else if (U.tab==2u) {
        option(4,PG_FACTIONS,0,"Reputation and patrons");
        option(5,PG_CASES,0,"Casebook");
        option(6,PG_APPEAL,NONE,"Court of Appeal");
        option(7,PG_VOTES,0,"Ward votes   "); num(7,campaign_count(N_KNOWN_VOTES)); add(7,"/3");
        if (R.where==CITY) option(8,PG_COUNCIL,0,"City Council");
        else option(8,OP_TOWN,0,"Route to Saint Orra");
        option(9,PG_PATHS,0,"Paths to the summit");
    } else {
        option(4,PG_SHEET,SHEET_HOUSE,"House record");
        option(5,PG_SHEET,SHEET_OWNER,"Owner");
        option(6,PG_GOAL,0,"Campaign objective");
        option(7,PG_LETTERS,0,"Mail");
        if (R.letters) { add(7,"   "); num(7,R.letters); add(7," new"); }
        option(8,PG_OFFICE,NONE,"House rules");
        option(9,PG_OFFICERS,0,"Company roster");
        for (uint8_t id=0;id<TITLES;++id)
            if (R.site[id].owned && R.site[id].known.fault) {
                option(10,PG_REPORT,id,"Fault   "); add(10,site(id)); break;
            }
    }
}

void hours_page_cabinet(void) MINE_BANKED
{
    if (U.page==PG_CABINET) { business(); return; }
    headline(1,"Core");
    if (MN.intended==OPENING_CORE) gold(2,"First visit   House and help");
    else if (R.where<PITS && R.active==R.where) {
        gold(2,"House "); money(2,R.cash);
        add(2,"   Pit "); money(2,mine_sim.cash);
    } else {
        gold(2,R.where<PLACES ? place(R.where) : "The Reach");
        add(2,"    House "); money(2,R.cash);
    }
    switch (U.tab) {
    case HC_STAFF: personnel(); break;
    case HC_WORKS: works(); break;
    case HC_TRADE: trade(); break;
    case HC_TOOLS: tools(); break;
    default: destinations(); break;
    }
}
