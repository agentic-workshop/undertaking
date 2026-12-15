#include "type.h"

/* These pages existed before the tab strip. The legacy page functions
 * still take their original subject or chunk as a leaf index. */
typedef struct {
    uint8_t page, count;
    const char *label[4];
} Subjects;

static const Subjects subjects[]={
    { PG_LINES,   2, {"Timetable","Stations"} },
    { PG_LINK,    2, {"Petition","Routes"} },
    { PG_ROLL,    4, {"Freight","Baths","Timber","Glass"} },
    { PG_HELP,    3, {"Books","Mine","Away"} },
    { PG_BOOK,    3, {"House","Influence","Industry"} },
    { PG_SHIFT,   3, {"Orders","Reports","Freight"} },
    { PG_GUIDE,   2, {"Guide","Options"} },
    { PG_REPORT,  2, {"Accounts","Steward"} },
    { PG_UPKEEP,  2, {"Service","Protection"} },
    { PG_COUNCIL, 2, {"Election","Offices"} },
    { PG_VOTES,   3, {"Support","Guard","Advances"} },
    { PG_PATHS,   3, {"Warden","Usurper","Ascendant"} },
    { PG_TITLES,  2, {"Region","City"} },
    { PG_TENDERS, 2, {"Current","Next"} },
    { PG_WAYBILL, 2, {"Offer","Terms"} },
    { PG_LOANS,   2, {"Debts","Advances"} },
    { PG_MILL,    2, {"Refine","Orders"} },
    { PG_BAG,     2, {"Raw","Products"} }
};

static const Subjects *legacy_subjects(void)
{
    for (uint8_t i=0;i<sizeof subjects/sizeof subjects[0];++i)
        if (subjects[i].page==U.page) return subjects+i;
    return 0;
}

void hours_scroll_begin(uint8_t expanded) MINE_BANKED
{
    const Subjects *book=expanded ? 0 : legacy_subjects();
    U.tabs=expanded ? hours_tabs(U.page,U.ref) : book ? book->count : 1u;
    if (!U.tabs) U.tabs=1;
    if (U.tab>=U.tabs) U.tab=U.leaf=U.cursor=0;

    uint8_t chunks=1;
    if (expanded) chunks=hours_chunks(U.page,U.ref,U.tab);
    else if (U.page==PG_LINES && U.tab) chunks=3;
    else if (U.page==PG_PATHS) chunks=3;
    else if (U.page==PG_REPORT || (U.page==PG_LETTERS && R.notices>3u)) chunks=2;
    /* A bookmark stores four bits each for the chunk and choice. */
    U.chunks=U.leaves=chunks ? (chunks>16u ? 16u : chunks) : 1u;
    if (U.leaf>=U.leaves) U.leaf=U.cursor=0;
}

uint8_t hours_legacy_index(void) MINE_BANKED
{
    if (U.page==PG_LINES) return U.tab ? U.leaf+1u : 0;
    if (U.page==PG_LETTERS || U.page==PG_REPORT || U.page==PG_PATHS) return U.leaf;
    return U.tab;
}

static void add_tab(uint8_t y,uint8_t tab,const char *label)
{
    if (tab) add(y,"  ");
    if (tab==U.tab) add(y,"[");
    add(y,label);
    if (tab==U.tab) add(y,"]");
}

static void tab_strip(uint8_t expanded)
{
    uint8_t y=U.start;
    const Subjects *book=expanded ? 0 : legacy_subjects();
    char title[40];
    uint8_t offer=U.page==PG_WAYBILL && !U.tab;
    uint8_t expired=offer && !strcmp(U.line[y],"THE SIXTH BELL");
    uint8_t keep=U.page==PG_MILL || (offer && !expired);
    if (keep) strcpy(title,U.line[y]);
    if (expired) gold(3,U.line[y]);
    if (U.page==PG_LINES && U.tab) gold(2,U.line[y]);

    row(y,"");
    if (expanded) hours_caption(y,U.page);
    else if (book) {
        for (uint8_t tab=0;tab<book->count;++tab) add_tab(y,tab,book->label[tab]);
        if (keep) { add(y,"  "); add(y,title); }
    }
    U.style[y]=7;
}

static void clarify_controls(void)
{
    switch (U.page) {
    case PG_ORIGIN:
        row(16,"Sign the deed");
        footer(U.depth ? "A Sign    B Cancel" : "A Sign    B Tutorial");
        break;
    case PG_SHIFT:
        if (!U.tab) row(16,"");
        else if (U.tab==1u) row(12,"");
        break;
    case PG_GUIDE:
        if (!U.tab) row(16,"");
        break;
    case PG_LOANS:
        if (!U.tab) row(15,"");
        break;
    case PG_TENDERS:
        if (R.where==CITY && !R.travelling) row(16,"");
        break;
    case PG_WAYBILL:
        if (!U.tab && !strcmp(U.line[9],"Right   Terms and bonuses")) row(9,"");
        break;
    }
}

void hours_scroll_finish(uint8_t expanded) MINE_BANKED
{
    clarify_controls();
    if (U.tabs>1u) tab_strip(expanded);
    U.bar=U.leaves>1u;
    U.first_row=U.scroll=U.marker=0;
    if (U.bar) {
        U.first_row=8u*(U.start+1u);
        uint8_t track=17u*8u-U.first_row;
        U.scroll=U.first_row+(uint16_t)track*U.leaf/U.leaves;
        U.marker=U.first_row+(uint16_t)track*(U.leaf+1u)/U.leaves;
        if (U.tabs>1u)
            footer(U.choices ? "L/R Tabs U/D Read A Pick B Back" : "L/R Tabs   U/D Read   B Back");
        else footer(U.choices ? "Up/Dn Read   A Pick   B Back" : "Up/Dn Read    B Back");
    } else if (U.tabs>1u && !(U.page==PG_LINK && !U.tab)) {
        footer(U.choices ? "L/R Tabs   A Pick   B Back" : "L/R Tabs    B Back");
    } else if (!U.choices && !strcmp(U.line[17],"A Choose    B Back    Sel House")) {
        footer("B Back");
    }
    /* Older forms may use every line for the price, effect and a way
     * out. Their footer always has room for the time of a valid order. */
    if (U.page==PG_CONFIRM && !expanded && U.choices && U.opcode[0]==OP_ACCEPT) {
        uint8_t cost=hours_time(U.code,U.arg);
        if (U.code==ACT_INVOICE || U.code==ACT_SPONSOR || U.code==ACT_TRADE || U.code==ACT_CONTRACT ||
            U.code==ACT_BLOCK || U.code==ACT_CHARTER) cost=4;
        if (cost) {
            uint8_t closes=HRS.quarter+cost>=4u;
            footer(cost==4u ? "1 shift  " : "1/4  ");
            if (closes && R.crisis && R.clock<=1u) add(17,"Last shift!  ");
            else if (closes && cost<4u) add(17,"Shift ends  ");
            add(17,"A Pick  B Back");
        }
    }
}
