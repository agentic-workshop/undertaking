#include "type.h"
#include "reach.h"
#include "cabinet.h"
#include "leaders.h"

enum CabinetTab { HC_DESK, HC_STAFF, HC_WORKS, HC_TRADE, HC_DEED };

static const char *const objectives[]={
    "Fund a second mine", "Lease a second mine", "Lease three wards",
    "Win three ward votes", "Study binding", "Make a Seal",
    "Stand for Lord Provost", "Ascend Mount Orra", "Survive the reckoning", "At rest"
};

uint8_t hours_cabinet_chunks(uint8_t tab) MINE_BANKED
{
    static const uint8_t count[HOURS_CABINET_TABS]={2,1,3,2,2};
    return tab<HOURS_CABINET_TABS ? count[tab] : 1u;
}

void hours_cabinet_caption(uint8_t y) MINE_BANKED
{
    static const char *const names[HOURS_CABINET_TABS]={"Desk","Staff","Works","Trade","Deed"};
    for (uint8_t i=0;i<HOURS_CABINET_TABS;++i) {
        if (i) add(y," ");
        if (i==U.tab) add(y,"[");
        add(y,names[i]);
        if (i==U.tab) add(y,"]");
    }
}

static void open_book(uint8_t image,const char *title)
{
    art(image,5,0);
    headline(6,title);
}

static uint8_t unpaid_holding(void)
{
    for (uint8_t id=0;id<TITLES;++id) {
        if (R.site[id].owned && R.site[id].known.fault==STRIKE) return id;
    }
    return NONE;
}

static uint8_t vacant_holding(void)
{
    /* Appointments are orders signed by the owner. An unreported death
     * leaves the recorded officer in place until its dispatch arrives. */
    for (uint8_t id=0;id<TITLES;++id) {
        if (R.site[id].owned && !R.site[id].officer) return id;
    }
    return NONE;
}

static uint8_t endangered_holding(uint8_t except)
{
    uint8_t severity=4u, result=NONE;
    for (uint8_t id=0;id<TITLES;++id) {
        const Ledger *l=&R.site[id].known;
        if (id!=except && R.site[id].owned && l->fault && l->fault!=DRY &&
            (l->strength>severity || l->fault==FALLEN)) {
            result=id;
            if (l->fault==FALLEN) break;
            severity=l->strength;
        }
    }
    return result;
}

static void notice(uint8_t y,uint8_t op,uint8_t id,const char *label)
{
    option(y,op,id,label);
    add(y,site(id));
}

static void today(void)
{
    open_book(I_HOURS_SEAL,"The House of Hours");

    option(7,OP_HERE,0,"Here   ");
    if (R.where<PLACES) add(7,place(R.where));
    else if (R.home>=HEXES) reach_name(7,reach_node(R.home));
    else add(7,place(NONE));

    option(8,PG_MANUAL,HI_TIME,"[i] Shift "); num(8,R.turn);
    add(8,"   "); num(8,HRS.quarter); add(8,"/4 elapsed");
    option(9,PG_MANUAL,HI_CASH,"[i] House cash   "); money(9,R.cash);
    if (R.crisis && !R.ending) {
        option(10,PG_MANUAL,HI_CRISIS,"[i] Orra falls in "); num(10,R.clock);
        add(10," shifts");
    }

    option(11,PG_LETTERS,0,"Night post");
    if (R.letters) { add(11,"   "); num(11,R.letters); add(11," new"); }

    uint8_t bill=unpaid_holding(), vacant=vacant_holding(), danger=endangered_holding(bill);
    if (bill!=NONE) notice(12,PG_REPORT,bill,"Arrears   ");
    else if (R.fine) {
        option(12,PG_LOANS,0,"Unpaid writ   "); money(12,R.fine);
    } else if (R.debt && !R.deadline) {
        option(12,PG_LOANS,0,"Loan overdue   "); money(12,R.debt);
    }
    if (vacant!=NONE) notice(13,PG_POST,vacant,"No steward   ");
    if (danger!=NONE) notice(14,PG_REPORT,danger,"At risk   ");
    if (bill==NONE && danger==NONE && !R.fine && !(R.debt && !R.deadline))
        hint(15,"No arrears or grave damage.");

    option(16,PG_GOAL,0,objectives[campaign_goal()]);
}

static void readiness(void)
{
    open_book(I_CROWN,"Readiness for Council");
    option(7,PG_MANUAL,HI_MINE,"[i] Mines   ");
    num(7,campaign_count(N_PITS)); add(7,"   Need 2");
    option(8,PG_MANUAL,HI_VOTES,"[i] Votes on file   ");
    num(8,campaign_count(N_KNOWN_VOTES)); add(8,"   Need 3");
    option(9,PG_MANUAL,(uint8_t)(HI_GOOD_BASE+SEAL),"[i] Seals   ");
    num(9,R.inventory[SEAL]); add(9,"   Need 1");
    option(11,PG_GOAL,0,"Next objective");
    if (R.where==CITY && !R.travelling) option(12,PG_COUNCIL,0,"Visit Council");
    else option(12,OP_TOWN,0,"Travel to Saint Orra");
    option(13,PG_PATHS,0,"The three paths");
    option(15,PG_SHEET,SHEET_HOUSE,"House register");
}

static void incumbent(uint8_t y,uint8_t seat,const char *office)
{
    char name[HOURS_NAME_LENGTH];
    if (seat && seat<=STAFF && R.officer[seat-1u].hired &&
        R.officer[seat-1u].dead!=DEAD) {
        hours_name(seat-1u,name);
        option(y,PG_OFFICER,seat-1u,office);
        add(y,name);
    } else {
        option(y,PG_OFFICERS,0,office);
        add(y,"Vacant");
    }
}

static void staff(void)
{
    static const char *const offices[HOURS_POSTS]={"Works   ","Purse   ","Envoy   ","Lanterns   "};
    open_book(I_DESK,"Officers of the House");
    option(7,PG_OFFICERS,0,"Company register");
    option(8,PG_CANDIDATES,0,"Search the hiring hall");
    option(10,PG_MANUAL,HI_OFFICE,"[i] House offices");
    for (uint8_t i=0;i<HOURS_POSTS;++i) incumbent(11u+i,HRS.office[i],offices[i]);
    option(15,PG_OFFICE,NONE,"Articles of the House");
    incumbent(16,R.regent,"City regent   ");
}

static void workday(void)
{
    open_book(I_PIT,"Work and wages");
    option(7,PG_SHIFT,0,"Run the works");
    uint8_t pit=R.where;
    if (pit>=PITS || !R.site[pit].owned) {
        for (pit=0;pit<PITS && !R.site[pit].owned;++pit) {}
        if (pit==PITS) {
            option(10,PG_TITLES,0,"Find a mine to lease");
            return;
        }
    }
    gold(9,site(pit));
    option(10,PG_ORDERS,pit,"Works orders");
    option(11,PG_PLANS,pit,"Mine plan & budget");
    option(12,PG_CREWS,pit,"Crew & stations");
    option(13,PG_SUPPLY,pit,"Coal bunker");
    option(14,PG_RISK,pit,"Danger forecast");
    option(15,PG_SECURITY,pit,"Defences & fittings");
    option(16,PG_SHEET,SHEET_SITE+pit,"Mine register");
}

static void lease(uint8_t y,uint8_t id,uint8_t sheet)
{
    if (R.site[id].owned) option(y,PG_SHEET,sheet,site(id));
    else {
        option(y,id>=DISTRICT ? OP_STREET : OP_ATLAS,id>=DISTRICT ? id-DISTRICT : id,"Lease   ");
        add(y,site(id));
    }
}

static void properties(void)
{
    open_book(I_PAPER,"Mines and wards");
    option(7,PG_TITLES,0,"Titles & signed reports");
    for (uint8_t pit=0;pit<PITS;++pit) lease(9u+pit,pit,SHEET_SITE+pit);
    for (uint8_t ward=0;ward<WARDS;++ward)
        lease(13u+ward,DISTRICT+ward,SHEET_WARD+ward);
}

static void travel(void)
{
    open_book(I_RAIL,"Rail and roads");
    option(7,PG_WORLD,0,"Regional map");
    if (R.where==CITY) option(8,PG_TOWN,0,"Saint Orra map");
    else option(8,OP_TOWN,0,"Travel to Saint Orra");
    option(10,PG_LINES,NONE,"Railway ledger");
    option(11,PG_PORT,NONE,"Consignment Office");
    option(12,PG_TENDERS,0,"Freight tenders");
    option(13,PG_ROLL,0,"Charter register");
    if (R.where==CITY && !R.travelling) option(15,PG_ADDRESSES,0,"Street directory");
}

static void accounts(void)
{
    open_book(I_PAPER,"The counting room");
    option(7,PG_MANUAL,HI_CASH,"[i] House cash   "); money(7,R.cash);
    option(8,PG_MANUAL,HI_DEBT,"[i] City debt   "); money(8,R.debt);
    option(10,PG_TREASURY,0,"Heirloom Treasury");
    option(11,PG_BOOK,0,"Balance sheet");
    option(12,PG_LOANS,0,"Debts & advances");
    if (R.where==CITY && !R.travelling) option(13,PG_FINANCE,0,"Letters of credit");
    option(15,PG_NOTE,0,"Founding agreement");
}

static void commerce(void)
{
    open_book(I_EXCHANGE,"Exchange and College");
    option(7,PG_HOURS_MARKET,CINDER,"Market forecast");
    if (R.where==CITY && !R.travelling) option(8,PG_MARKET,0,"Trade at the Exchange");
    option(10,PG_BAG,0,"Warehouse");
    option(11,PG_RECIPES,GLASS,"Recipes & workshops");
    option(13,PG_SCIENCE,0,"Patents & research");
    if (R.where==CITY && !R.travelling) option(14,PG_LAB,0,"Visit Orra College");
    else option(14,OP_TOWN,0,"Travel to Saint Orra");
}

static void public_record(void)
{
    open_book(I_PAPER,"The name of the House");
    option(7,PG_SHEET,SHEET_OWNER,"Owner's record");
    option(8,PG_SHEET,SHEET_HOUSE,"House register");
    option(10,PG_FACTIONS,0,"Reputation & patrons");
    option(11,PG_CASES,0,"Casebook & relics");
    option(12,PG_APPEAL,NONE,"Court of Appeal");
    option(13,PG_GOAL,0,"Next objective");
    option(14,PG_PATHS,0,"The three paths");
    if (R.where==CITY && !R.travelling) option(15,PG_COUNCIL,0,"City Council");
}

static void journal(void)
{
    open_book(I_PAPER,"The owner's journal");
    option(7,OP_SAVE,0,campaign_volatile() ? "Set a temporary bookmark" : "Save to cartridge");
    if (campaign_slot()) option(8,PG_RESTORE,0,"Return to a saved shift");
    option(10,PG_GUIDE,0,"Field guide & options");
    option(11,PG_MANUAL,HI_INDEX,"[i] Read the field manual");
    hint(13,"Start opens the field guide.");
    hint(14,"Select returns to your place.");
}

void hours_page_cabinet(void) MINE_BANKED
{
    switch (U.tab) {
    case HC_STAFF: staff(); break;
    case HC_WORKS:
        if (U.leaf==0u) workday();
        else if (U.leaf==1u) properties();
        else travel();
        break;
    case HC_TRADE:
        if (U.leaf==0u) accounts();
        else commerce();
        break;
    case HC_DEED:
        if (U.leaf==0u) public_record();
        else journal();
        break;
    default:
        if (U.leaf==0u) today();
        else readiness();
        break;
    }
}
