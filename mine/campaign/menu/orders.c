#include "type.h"
#include "menu/layout.h"
#include "hours/field.h"
#include "menu/cash.h"
#include "menu/metrics.h"

/* A command and a definition never occupy alternating rows of the same
 * action menu. Preserve each original command code and argument. A single
 * Read button opens all the accompanying figures in their original order. */
static uint8_t fact(uint8_t op)
{
    return op==PG_MANUAL || op==PG_PRIMER;
}

static uint8_t skip(uint8_t op)
{
    if (op==OP_BACK) return 1;
    if (op==PG_WORLD && (U.page==PG_MINE || U.page==PG_GOAL)) return 1;
    if (op==PG_CABINET && U.page==PG_SHEET) return 1;
    if (op==PG_SHIFT && (U.page==PG_TITLES || U.page==PG_GOAL || U.page==PG_MILL)) return 1;
    if (op==PG_OFFICERS && U.page==PG_TITLES) return 1;
    if (op==PG_TITLES && U.page==PG_LETTERS) return 1;
    if (op==PG_TITLES && U.page==PG_REPORT) return 1;
    if (op==PG_OFFICERS && U.page==PG_CANDIDATES) return 1;
    if (op==PG_SHEET && U.page==PG_UPKEEP && U.tab) return 1;
    return 0;
}

/* Back already restores a parent with its tab, selection and scroll.
 * Do not offer a second forward button that would silently pop to it.
 * Compare both the page and the subject. A sibling officer, lease or
 * recipe must stay accessible. Core and Journal start independent paths. */
static uint8_t return_link(uint8_t page,uint8_t ref)
{
    if (page>=PG_TOTAL || fact(page)) return 0;
    switch (page) {
    case PG_DESK: case PG_GUIDE: case PG_WORLD: case PG_TOWN:
    case PG_LINK: case PG_RIDE: case PG_CONFIRM: case PG_NEWS:
    case PG_GOOD: case PG_CODEX: case PG_LESSON:
        return 0;
    }
    /* The Casebook and Treasury deliberately cross-index each chapter.
     * Their controller carries the chapter across the two lists. */
    if ((page==PG_TREASURY && U.page==PG_CASES) ||
        (page==PG_CASES && U.page==PG_TREASURY)) return 0;
    if (page==U.page && ref==U.ref) return 1;
    for (uint8_t n=U.depth;n;--n) {
        const Bookmark *b=&U.back[n-1u];
        if (b->page==PG_DESK || b->page==PG_GUIDE || b->page==PG_NEWS ||
            b->page==PG_BAD || b->page==PG_CONFIRM) break;
        if (b->page==page && b->ref==ref) return 1;
    }
    return 0;
}

static void copy_choice(uint8_t n,uint8_t source)
{
    if (source!=n) {
        U.opcode[n]=U.opcode[source];
        U.param[n]=U.param[source];
        U.row[n]=U.row[source];
    }
}

static const char *read_name(void)
{
    switch (U.page) {
    case PG_CREWS: return U.tab ? "Condition of each station" : "Crew, pay and defence";
    case PG_OFFICER: case PG_CANDIDATE: return "Skills and experience";
    case PG_WORKS: return "Cash and transfers";
    case PG_APPEAL: return U.ref==NONE ? "Hearings and venues" : "Evidence and rulings";
    case PG_GOAL: return "How to reach this goal";
    case PG_STATION: return U.tab ? "Research effects" : "Fares and connections";
    case PG_MILL: return U.tab ? "Standing order terms" : "Recipe and stock";
    case PG_CASES: return "Case status";
    case PG_TREASURY: return "Rewards and cases";
    case PG_ORDERS: return "Order and progress";
    case PG_OFFICE: return "Duties and effects";
    case PG_POST: return "Post and qualifications";
    case PG_PORT: return "Freight terms";
    case PG_LETTERS: return "Dates and delivery";
    case PG_TENDERS: return "Offer dates and stations";
    case PG_WAYBILL: return "Prices and conditions";
    case PG_PATHS: return "Trial and requirements";
    case PG_OVERVIEW: return "Visiting Saint Orra";
    case PG_MINE: return "Mine status and costs";
    case PG_TECHNIQUE: return "Ranks and requirements";
    case PG_CASE: return "Read the case";
    case PG_WARD: return "Ward figures";
    case PG_SECURITY: return "Protection choices";
    case PG_RISK: return "Risk forecast and odds";
    case PG_UPKEEP: return U.tab ? "Protection and patrols" : "Service and costs";
    case PG_BOOK: return "Accounts";
    case PG_SHEET: return "Stats and definitions";
    case PG_GOOD: return "Stock and uses";
    case PG_HOURS_MARKET: return "How prices change";
    case PG_SUPPLY: return "Fuel and costs";
    case PG_PLANS: return "Plan and budget";
    case PG_TRAINING: return "Progress and effects";
    case PG_CANDIDATES: return "Fees and traits";
    case PG_SCIENCE: return "Costs and requirements";
    case PG_OFFICERS: return "Posts and status";
    case PG_REPORT: return "Read the statement";
    case PG_VOTES: return "Ward standings";
    case PG_TITLES: return "Holding reports";
    case PG_FACTIONS: case PG_FACTION: return "Standing and terms";
    case PG_SHIFT: return "Shift report";
    default: return "Read details";
    }
}

static uint8_t facts_first(void)
{
    switch (U.page) {
    case PG_CANDIDATE: case PG_OFFICER: case PG_REPORT: case PG_TECHNIQUE:
    case PG_GOAL: case PG_ORDERS: case PG_WAYBILL: case PG_PATHS:
    case PG_MILL: case PG_PORT:
    case PG_BOOK: case PG_CASE: case PG_VOTES: case PG_RISK: case PG_UPKEEP:
    case PG_FACTION: case PG_SECURITY: case PG_SUPPLY: case PG_TRAINING:
    case PG_PLANS: case PG_HOURS_MARKET: case PG_OFFICE: return 1;
    case PG_APPEAL: return U.ref!=NONE;
    case PG_SHEET: return U.tab<3u;
    case PG_SHIFT: return U.tab || U.has_bill;
    default: return 0;
    }
}

uint8_t menu_is_reading(void) MINE_BANKED
{
    return MN.details!=0u || U.page==PG_LESSON || U.page==PG_CODEX || (U.page==PG_MANUAL && U.ref!=HI_INDEX);
}

/* A row is meaningful on its own. A price, filing state or post may
 * share it if the complete annotation fits with the icon. Descriptive
 * material remains available in the linked reading for this page. */
static void suffix(uint8_t n)
{
    uint8_t y=U.row[n];
    if (y>=16u || !U.line[y+1u][0] || U.style[y+1u]==4u) return;
    char *label=U.line[y];
    const char *s=U.line[y+1u];
    while (*s==' ') ++s;
    if (U.page==PG_CANDIDATES && U.tab!=3u) {
        if (!strncmp(s,"Fee ",4)) s+=4;
        else if (!strncmp(s,"Signed",6)) s="Hired";
    } else if (U.page==PG_SCIENCE) {
        if (!strncmp(s,"Next ",5)) s+=5;
    } else if (U.page==PG_CASES && U.opcode[n]==PG_CASE) {
        /* Identify the stage for each case rather than the first in the list. */
    } else if (U.page==PG_OFFICERS && U.opcode[n]==PG_OFFICER) {
    } else if (U.page==PG_APPEAL && U.ref==NONE && U.opcode[n]==PG_APPEAL) {
    } else if (U.page==PG_LETTERS && y>1u && y<15u) {
        s=U.line[y-1u];
    } else return;
    char note[32];
    uint8_t i=0;
    while (*s && i<sizeof note-1u && !(*s==' ' && s[1]==' ')) note[i++]=*s++;
    note[i]=0;
    if (i && i+strlen(label)+3u<40u && menu_width(label)+menu_width(note)+9u<=131u) {
        add(y,"   ");
        add(y,note);
    }
}

void menu_orders(void) MINE_BANKED
{
    uint8_t active=0,reads=0,spare=NONE,paragraph=0,has=0;
    uint8_t count=U.choices;
    /* Directories have a stable, named order. Receipts can describe a
     * changed state and may legitimately offer the same holding again. */
    uint8_t ordinary=U.page!=PG_DESK && U.page!=PG_GUIDE && U.page!=PG_PICK_PIT &&
        U.page!=PG_WELL && U.page!=PG_MANUAL && U.page!=PG_NEWS && U.page!=PG_BAD &&
        U.page!=PG_CABINET;
    memset(MC.x,0,sizeof MC.x);
    /* The title is copied before we reuse its row for a read button. */
    for (uint8_t y=0;y<17u;++y) {
        if (U.style[y]==4u) continue;
        if (spare==NONE) spare=y;
        if (!U.line[y][0] || y==MC.header || U.style[y]==7u || y==MC.subtitle) continue;
        ++paragraph;
    }
    for (uint8_t i=0;i<count;++i) {
        uint8_t op=U.opcode[i];
        if (ordinary && return_link(op,U.param[i])) U.opcode[i]=op=OP_BACK;
        if (skip(op)) { if (spare==NONE) spare=U.row[i]; continue; }
        if (fact(op)) {
            if (!reads) { has=i; MC.draw=U.row[i]; MC.lit=op==PG_PRIMER ? menu_primer(U.param[i]) : U.param[i]; }
            ++reads;
        } else ++active;
    }
    if (U.page==PG_DESK || U.page==PG_GUIDE || U.page==PG_WELL || U.page==PG_PICK_PIT ||
        U.page==PG_MANUAL || (U.page==PG_CABINET && !U.tab)) {
        /* The directory already consists solely of named destinations. */
        return;
    }
    if (reads && !active && !paragraph) {
        uint8_t n=0;
        for (uint8_t i=0;i<count;++i)
            if (!skip(U.opcode[i])) copy_choice(n++,i);
        U.choices=n;
        return;
    }
    if (!active && !reads) { U.choices=0; return; }
    uint8_t as_panel=paragraph || reads>1u;
    if (U.page==PG_CANDIDATES && U.tab==3u) as_panel=0;
    if (U.page==PG_TUTOR) as_panel=0;
    if (active>=12u) as_panel=0;
    if (as_panel && spare==NONE && reads) spare=U.row[has];
    if (spare==NONE) as_panel=0;
    uint8_t n=0;
    for (uint8_t i=0;i<count;++i) {
        if (skip(U.opcode[i]) || fact(U.opcode[i])) continue;
        copy_choice(n,i);
        suffix(n++);
    }
    if (as_panel) {
        uint8_t first=facts_first() ? 0u : n;
        for (uint8_t i=n;i>first;--i) {
            copy_choice(i,i-1u);
            MC.x[i]=MC.x[i-1u];
        }
        U.opcode[first]=OP_READ;
        U.param[first]=0;
        U.row[first]=spare;
        MC.x[first]=0;
        U.style[spare]=4;
        row(spare,"[i] ");
        add(spare,read_name());
        ++n;
    } else if (reads && n<12u) {
        /* A single definition is itself a clear destination. */
        U.opcode[n]=PG_MANUAL;
        U.param[n]=MC.lit;
        U.row[n]=MC.draw;
        ++n;
    }
    U.choices=n;
    /* Statements compare dated accounts. From Accounts the same lease
     * sheet used at the mine must be one choice away. The field list
     * has now released its numeric rows, so even a severe fault fits. */
    if (U.page==PG_REPORT && !U.tab && !U.leaf && !return_link(PG_SHEET,SHEET_SITE+U.ref))
        option(15,PG_SHEET,SHEET_SITE+U.ref,U.ref<PITS ? "Mine sheet" : "Holding sheet");
}

uint8_t menu_read_key(uint8_t key) MINE_BANKED
{
    if (MN.details) {
        if ((MN.details&15u)==15u &&
            (key==UI_B || key==UI_LEFT || key==UI_RIGHT)) {
            return 0;
        }
        if (key&UI_B) {
            U.cursor=(MN.details&15u)-1u;
            MN.details=0;
            MN.restoring=1;
            U.first=1;
            page_beep(2);
            return 1;
        }
        if (key==UI_UP || key==UI_DOWN) {
            if (key==UI_DOWN && U.cursor+1u<U.choices) ++U.cursor;
            else if (key==UI_UP && U.cursor) --U.cursor;
            else if (key==UI_UP && (MN.details>>4)) {
                MN.details-=16u;
                U.cursor=255u;
                U.first=1;
            } else if (key==UI_DOWN && MC.entries) {
                MN.details+=16u;
                U.cursor=0;
                U.first=1;
            } else if ((MN.details&15u)==15u) {
                return 0;
            } else return 1;
            page_beep(0);
            return 1;
        }
        return key!=UI_A;
    }
    if (key==UI_A && U.choices && U.opcode[U.cursor]==OP_READ) {
        MN.details=U.cursor+1u;
        U.cursor=0;
        U.first=1;
        page_beep(1);
        return 1;
    }
    return 0;
}
