#include "type.h"
#include "menu/layout.h"

void hours_scroll_controls(void) MINE_BANKED;

/* These pages existed before the tab strip. The legacy page functions
 * still take their original subject or chunk as a leaf index. */
typedef struct {
    uint8_t page, count;
    const char *label[4];
} Subjects;

static const Subjects subjects[]={
    { PG_LINES,   2, {"Timetable","Stations"} },
    { PG_LINK,    3, {"Petition","Routes","Costs"} },
    { PG_ROLL,    4, {"Freight","Baths","Timber","Glass"} },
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
    if (U.page==PG_CONFIRM || U.page==PG_RIDE) U.tabs=2;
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
    if (U.page==PG_RIDE || U.page==PG_CONFIRM || (U.page==PG_LINK && U.tab==2u)) return 0;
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
    case PG_GOOD:
        if (!U.mark && !strcmp(U.line[9],"A to review a quantity.")) row(9,"");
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

static const char *action_prompt(uint8_t op)
{
    if (U.page==PG_DESK && MN.intended==OPENING_CORE && U.tab!=4u && op!=PG_CABINET)
        return "A Read";
    if (op==OP_SAFE) return "A Route";
    if (op>=OP_REVIEW) return "A Review";
    if (op>=OP_ACTION) {
        switch (op-OP_ACTION) {
        case ACT_BUY_GOOD: case ACT_SELL_GOOD: return "A Quote";
        case ACT_WAIT: return "A Run";
        case ACT_WORK: return "A Work";
        case ACT_TRAVEL: return "A Depart";
        case ACT_STUDY: return "A Study";
        case ACT_EXPLORE: return "A File";
        case ACT_CONNECT: case ACT_LIFT_LINE: return "A Sign";
        case ACT_RITE: return "A Begin rite";
        default: return "A Commit";
        }
    }
    switch (op) {
    case PG_MANUAL: case PG_PRIMER: case PG_LETTERS:
    case PG_BOOK: case PG_REPORT: case PG_PATHS: case PG_SCORE: case OP_CODEX:
        return "A Read";
    case PG_CONFIRM: case PG_LINK: case PG_RESTORE: case PG_RIDE: return "A Review";
    case PG_RESTART: case PG_ORIGIN: case OP_LEAVE: return "A New deed";
    case PG_SHIFT:
        return U.page==PG_BAD || U.page==PG_CONFIRM ? "A Find work" : "A Open";
    case OP_READ: return U.choices ? "A Read" : "";
    case OP_COMMAND: return "A Open";
    case OP_ENTER: return "A Enter";
    case OP_TOWN: return R.where==CITY ? "A City" : "A Route";
    case OP_STREET: return R.where==CITY ? "A Visit" : "A Route";
    case OP_HERE: return U.page==PG_INTRO ? "A Open" : "A Return";
    case OP_SAVE:
        if (U.page==PG_RESTORE && U.ref==1u) return "A Replace";
        if (campaign_replacing()) return "A Review";
        return campaign_volatile() ? "A Mark" : "A Save";
    case OP_LOAD: return U.page==PG_RESUME ? "A Resume" : "A Restore";
    case OP_NEW: return "A Replay";
    case OP_ACCEPT:
        if (U.code==ACT_WAIT) return "A Run";
        if (U.code==ACT_WORK) return "A Work";
        if (U.code==ACT_WITHDRAW) return "A Send";
        return "A Sign";
    case OP_STATION: case OP_LOCATE: return "A Locate";
    case OP_ATLAS: return "A Map";
    case OP_PLAN: return "A Plot";
    case OP_TRACE: return "A Trace";
    case OP_SOUND: return "A Toggle";
    case OP_TUTOR: return U.param[U.cursor] ? "A Read" : "A Toggle";
    default: return op<PG_TOTAL ? "A Open" : "";
    }
}

/* Some pages own controls with a different input handler. Keep their
 * instructions, including the Exchange quantity stops and the trial's
 * projected outcome, in the builders that own those controls. */
static uint8_t has_own_controls(void)
{
    switch (U.page) {
    case PG_ORIGIN: case PG_WORLD: case PG_TOWN: case PG_TRACE:
    case PG_CLASH: case PG_CODEX:
        return 1;
    case PG_NEWS: return U.mark && R.ending==DEVOURED;
    default: return 0;
    }
}

static const char *back_prompt(void)
{
    switch (U.page) {
    case PG_CONFIRM: case PG_RESTART: case PG_RESTORE: case PG_RIDE:
        return "Cancel";
    case PG_LINK: return U.tab ? "Back" : "Cancel";
    case PG_MINE: return U.depth ? "Back" : "Mine";
    case PG_INTRO: return "Mine";
    case PG_RESUME: return "New deed";
    case PG_APPROACH: return "To lot";
    case PG_FILE: case PG_NEWS: case PG_FREIGHT: return "Close";
    default: return "Back";
    }
}

/* Keep the cost and last-shift warning on the legacy signature papers
 * that have no body row for it. A help link never carries the cost. */
static void signature_time(void)
{
    uint8_t cost=hours_time(U.code,U.arg);
    switch (U.code) {
    case ACT_INVOICE: case ACT_SPONSOR: case ACT_TRADE: case ACT_CONTRACT:
    case ACT_BLOCK: case ACT_CHARTER: cost=4; break;
    }
    if (!cost) return;
    if (cost==4u) add(17,"  1 shift");
    else { add(17,"  "); num(17,cost); add(17,"/4"); }
    uint8_t closes=HRS.quarter+cost>=4u;
    if (closes && R.crisis && R.clock<=1u) add(17,"  Last shift!");
    else if (closes && cost<4u) add(17,"  Shift ends");
    else if (cost<4u) add(17," shift");
}

static void controls(uint8_t legacy_ticket)
{
    if (has_own_controls()) return;
    if (U.page==PG_GOOD && U.mark) {
        footer(U.mark&0x80u ? "B Close" : "A Sign  B Cancel");
        return;
    }
    if (U.page==PG_RECIPES) {
        footer("D-pad Pipes  A Open  B Back");
        return;
    }
    uint8_t op=U.choices ? U.opcode[U.cursor] : OP_READ;
    const char *action=action_prompt(op);
    uint8_t one_row=U.page==PG_MINE || U.page==PG_WOKE;
    footer("");
    if (MN.paint==MENU_LIST) {
        if (*action) add(17,action);
        add(17,"   B "); add(17,back_prompt());
        if (U.tabs>1u) add(17,"   L/R Tabs");
        else if (U.bar) add(17,"   U/D More");
        else add(17,"   Hold B Exit");
        return;
    }
    if (op==OP_BACK) add(17,"A/B ");
    else {
        if (*action) { add(17,action); add(17,"  "); }
        if (U.page!=PG_END) add(17,"B ");
    }
    if (U.page==PG_END) {
        add(17,"THE END  Seed ");
        seed_text(17);
        return;
    }
    add(17,back_prompt());
    if (legacy_ticket && op==OP_ACCEPT) signature_time();
    else if (op==OP_ACTION+ACT_WORK || op==OP_ACTION+ACT_EXPLORE)
        add(17,R.crisis && R.clock<=1u ? "  Last shift!" : "  1 shift");
    else if (op==OP_ACTION+ACT_WAIT && R.crisis && R.clock<=U.param[U.cursor])
        add(17,"  Deadline expires");
    else if (one_row) add(17,"  Sel Core");
    else if (U.page==PG_INTRO || U.page==PG_BLOCK || U.page==PG_ADDRESSES ||
             U.page==PG_MOUNT) add(17,"  Sel Core");
    else if (U.page==PG_CONFIRM && op==OP_ACCEPT && U.tabs>1u)
        add(17,"  L/R  Sel Core");
    else if (U.tabs>1u) {
        add(17,"  L/R Tabs");
        if (U.bar) add(17," U/D");
    } else if (U.bar) add(17,"  U/D Read");
    else if (U.choices>1u) add(17,"  U/D Move");
}

/* Retain only whether this builder supplied a body duration. Selection
 * changes can then refresh the footer without building the page again. */
static uint8_t legacy_ticket;

void hours_scroll_controls(void) MINE_BANKED
{
    controls(legacy_ticket);
}

void hours_scroll_finish(uint8_t expanded) MINE_BANKED
{
    clarify_controls();
    /* Time passes only from a signed review, including offers embedded in
     * the Exchange, a setback card or a shift register. */
    for (uint8_t i=0;i<U.choices;++i) {
        uint8_t op=U.opcode[i];
        if (op==OP_ACTION+ACT_WORK || op==OP_ACTION+ACT_WAIT)
            U.opcode[i]=op-OP_ACTION+OP_REVIEW;
    }
    if (U.tabs>1u && U.page!=PG_CONFIRM && U.page!=PG_RIDE) tab_strip(expanded);
    U.bar=U.leaves>1u;
    U.first_row=U.scroll=U.marker=0;
    if (U.bar) {
        U.first_row=!U.start && R.ready ? 24u : 8u*(U.start+1u);
        uint8_t track=17u*8u-U.first_row;
        U.scroll=U.first_row+(uint16_t)track*U.leaf/U.leaves;
        U.marker=U.first_row+(uint16_t)track*(U.leaf+1u)/U.leaves;
    }
    if (U.cursor==255u && U.choices) U.cursor=U.choices-1u;
    if (U.cursor>=U.choices) U.cursor=0;
    legacy_ticket=U.page==PG_CONFIRM && !expanded;
    controls(legacy_ticket);
}
