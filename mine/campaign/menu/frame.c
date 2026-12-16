#include "type.h"
#include "menu/layout.h"
#include "menu/cash.h"
#include "menu/metrics.h"
#include "hours/field.h"
#include "hours/leaders.h"

void hours_scroll_controls(void) MINE_BANKED;

static const char *heading(void)
{
    switch (U.page) {
    case PG_DESK: return "Core";
    case PG_CABINET: return "House";
    case PG_WORKS: return "Mine works";
    case PG_SHIFT: return "Shifts";
    case PG_REPORT: return "Statement";
    case PG_LETTERS: return "Mail";
    case PG_ORDERS: return "Work orders";
    case PG_PORT: return "Freight office";
    case PG_TITLES: return "Holdings";
    case PG_OFFICERS: return "Company roster";
    case PG_GUIDE: return "Journal";
    case PG_BAG: return "Warehouse";
    case PG_TENDERS: return "Freight tenders";
    case PG_COUNCIL: return "City Council";
    case PG_VOTES: return "Ward votes";
    case PG_MILL: return "Workshop";
    case PG_STATION: return "Central Station";
    case PG_CANDIDATES: return "Hiring hall";
    case PG_BOOK: return "Balance sheet";
    case PG_PATHS: return "Paths to victory";
    case PG_LINES: return "Railway";
    case PG_LOANS: return "Loans and advances";
    case PG_RANGE: return "Outlying stations";
    case PG_LINK: return "Rail connection";
    case PG_ROLL: return "Charters";
    case PG_WAYBILL: return "Consignment";
    case PG_MARKET: return "Exchange";
    case PG_FACTIONS: return "Reputation";
    case PG_FACTION: return "Faction";
    case PG_HOURS_DISPATCH: return "Tactical kit";
    case PG_GOAL: return "Campaign objective";
    case PG_SCIENCE: return "Research";
    case PG_TUTOR: return "Tutorials";
    case PG_SUPPLY: return "Coal orders";
    case PG_MANUAL: return "Definitions";
    case PG_APPEAL: return "Court of Appeal";
    case PG_LAB: return "College";
    case PG_HOURS_MARKET: return "Market";
    case PG_CASES: return "Casebook";
    case PG_TREASURY: return "Heirlooms";
    case PG_OFFICE: return U.ref==NONE ? "House rules" : 0;
    case PG_SECURITY: return "Security";
    default: return 0;
    }
}

/* Art belongs to the subject. Pick the same composition on every leaf,
 * even when an appointment, debt or vacancy changes the action count.
 * A new command page starts full size until it has a designed panel. */
static uint8_t picture_rows(void)
{
    switch (U.page) {
    case PG_CANDIDATES: return U.tab==HALL_PORTRAITS ? 10u : 0u;
    case PG_CANDIDATE:
    case PG_BANK: case PG_CLUB: case PG_CHAPEL: case PG_MILL:
        return 10u;
    case PG_MOUNT: return U.start==10u ? 10u : 0u;
    case PG_OFFICER: return U.art ? 5u : 0u;
    case PG_OVERVIEW: case PG_REGION: case PG_STATION:
        return U.choices<=5u ? 5u : 0u;
    case PG_WELL: return U.art && U.ref<4u ? 10u : 0u;
    case PG_CREWS: return U.tab ? 0u : 5u;
    case PG_APPROACH: case PG_SERVICE:
    case PG_WILD: case PG_LAND: case PG_PATRON: case PG_OATH:
    case PG_GOAL: case PG_LETTERS: case PG_CASE: case PG_RELIC:
    case PG_NOTE: case PG_ORDERS:
        return 5u;
    default: return 0u;
    }
}

/* Reuse the page's own painting wherever it exists. Newer pages with
 * no former illustration use a scene tied to the location or subject. */
static uint8_t picture(uint8_t height)
{
    if (!height) return I_NONE;
    if (U.art && (U.start==height ||
        (U.art>=I_HOURS_FACE && U.art<=I_HOURS_FACE_LAST))) return U.art;
    switch (U.page) {
    case PG_CREWS: case PG_ORDERS: case PG_LAND: return CARD_SCENE+1u;
    case PG_PATRON: return CARD_SCENE+2u;
    case PG_OVERVIEW: case PG_APPROACH: return CARD_SCENE+3u;
    case PG_REGION: case PG_STATION: return CARD_SCENE+4u;
    case PG_SERVICE: case PG_WILD: return CARD_SCENE+4u;
    case PG_LETTERS: case PG_CASE: case PG_RELIC: case PG_NOTE: return CARD_SCENE+5u;
    default: return CARD_SCENE;
    }
}

/* Paperwork is already the full height. Preserve illustrations that
 * carry state: the live maps, recipe pipes and socket positions. */
static uint8_t paper(void)
{
    switch (U.page) {
    case PG_WORLD: case PG_TRACE: case PG_TOWN: case PG_RECIPES: case PG_SOCKET:
    case PG_ORIGIN: case PG_RESUME: case PG_INTRO: case PG_WOKE:
    case PG_END: case PG_RESTART: case PG_RESTORE: case PG_CLASH:
    case PG_NEWS: case PG_FREIGHT: case PG_FILE: case PG_BAD:
    case PG_DEMAND:
        return 1;
    case PG_GOOD: return U.mark!=0u;
    default: return 0;
    }
}

static void heading_text(void)
{
    MC.header=MC.subtitle=NONE;
    const char *s=heading();
    for (uint8_t y=U.start;y<17u;++y) {
        if (U.style[y]==3u && U.line[y][0]) {
            MC.header=y;
            if (!s || U.page==PG_CANDIDATES || U.page==PG_SCIENCE || U.page==PG_SUPPLY ||
                U.page==PG_HOURS_DISPATCH || U.page==PG_SECURITY || U.page==PG_FACTION ||
                U.page==PG_ORDERS)
                s=U.line[y];
            break;
        }
    }
    if (!s) s="Undertaking";
    strcpy(MC.title,s);
    if (U.tabs>1u) strcpy(MC.bar,U.line[U.start]);
    uint8_t start=U.start;
    if (U.page==PG_WORKS) start=6;
    if (U.page==PG_GOOD) start=U.has_bill ? 7u : 8u;
    if (U.page==PG_SHIFT && !U.tab && U.has_bill) start=10u;
    if (U.page==PG_MINE) start=8;
    if (U.page==PG_CANDIDATES && U.tab==HALL_PORTRAITS) start=12;
    for (uint8_t y=start;y<17u;++y) {
        if (y!=MC.header && U.line[y][0] && U.style[y]!=4u && U.style[y]!=7u) {
            MC.subtitle=y;
            strcpy(MC.subtitle_text,U.line[y]);
            break;
        }
    }
    if (U.page==PG_DESK || U.page==PG_CABINET || U.page==PG_GUIDE) {
        MC.subtitle=2;
        strcpy(MC.subtitle_text,U.line[2]);
    }
    if (U.page==PG_MILL && U.ref<WARDS) strcpy(MC.title,wards[U.ref]);
    if (U.page==PG_BANK || U.page==PG_CLUB || U.page==PG_PATRON ||
        (U.page==PG_CHAPEL && !R.crisis)) {
        /* Dialogue can wrap onto a second row. Keep it in Read and
         * show the balance or the cost of an offering at the decision. */
        MC.subtitle=NONE;
        if (U.page==PG_CHAPEL) {
            row(9,"Tonic held   "); num(9,R.inventory[TONIC]);
        } else {
            row(9,"House   "); money(9,R.cash);
        }
        strcpy(MC.subtitle_text,U.line[9]);
        U.line[9][0]=0;
    }
    if (U.page==PG_REPORT || (U.page==PG_UPKEEP && MC.header!=NONE)) {
        strcpy(MC.title,U.line[MC.header==NONE ? 1u : MC.header]);
        strcpy(MC.subtitle_text,U.page==PG_REPORT ?
            (U.ref<PITS ? (U.tab ? "Orders and patrols" : "Right for orders and patrols") : "Holding statement") :
            U.tab ? "Hire patrols or build works" : "Right for patrols & works");
    }
    if (U.page==PG_SCIENCE && U.line[1][0]) {
        strcpy(MC.subtitle_text,"Current rank and next price");
    }
    if (U.page==PG_FACTIONS || U.page==PG_CASES || U.page==PG_APPEAL) {
        MC.subtitle=NONE;
        MC.subtitle_text[0]=0;
        if (U.page==PG_FACTIONS) strcpy(MC.subtitle_text,"Reputation out of 100");
        if (U.page==PG_APPEAL && U.ref==NONE) strcpy(MC.subtitle_text,"Choose a hearing");
    }
    /* Never turn half a sentence into a clipped subtitle. Keep the
     * complete text in the reading, using the folio number here. */
    if (menu_width(MC.subtitle_text)>130u) {
        MC.subtitle=NONE;
        MC.subtitle_text[0]=0;
    }
}

static void number_at(char *s,uint8_t number)
{
    while (*s) ++s;
    if (number>=10u) *s++='0'+number/10u;
    *s++='0'+number%10u;
    *s=0;
}

static void num_sheet(void)
{
    if (U.leaves<=1u) return;
    if (!MC.subtitle_text[0]) {
        strcpy(MC.subtitle_text,"Page ");
        number_at(MC.subtitle_text,U.leaf+1u);
        strcat(MC.subtitle_text," of ");
        number_at(MC.subtitle_text,U.leaves);
    }
}

static void choice_preview(void)
{
    uint8_t op=U.opcode[U.cursor],source=U.row[U.cursor];
    /* Posting actions follow identity and condition in the crew book.
     * Office actions precede the corresponding duties and appointment. */
    if (U.page==PG_CREWS && op==OP_REVIEW+ACT_CREW) source-=2u;
    else if (U.page==PG_OFFICE && op==OP_REVIEW+ACT_OFFICE) ++source;
    else if (U.page==PG_VOTES && U.tab==1u) {
        if (op==PG_FACTION) {
            MC.style[15]=MC.style[16]=INK_BODY;
            MC.source[15]=source+1u;
            MC.source[16]=source+2u;
        }
        return;
    }
    else if (U.page==PG_SECURITY && !U.tab) {
        /* Show each completed work in the space that its pair occupied.
         * Keep the focused risk and the alternative together at the foot. */
        uint8_t at=MC.bottom;
        if (at<15u) {
            MC.style[at++]=INK_THIN;
            for (uint8_t h=0;h<4u;++h) if (HRS.security[U.ref]&(1u<<h)) {
                uint8_t risk=3u+3u*h;
                MC.style[at]=INK_BODY;
                MC.source[at++]=risk;
                MC.style[at]=INK_BODY;
                MC.source[at++]=risk+1u;
            }
        }
        MC.style[15]=MC.style[16]=INK_BODY;
        MC.source[15]=op==OP_REVIEW+ACT_SECURE ? source-1u : 15u;
        MC.source[16]=op==OP_REVIEW+ACT_SECURE ? source+1u : 16u;
        return;
    }
    else return;
    uint8_t y=MC.bottom;
    MC.style[y]=INK_THIN;
    MC.style[y+1u]=MC.style[y+2u]=INK_BODY;
    MC.source[y+1u]=source;
    MC.source[y+2u]=source+1u;
}

/* The space after a short list can show current figures. These are
 * previews. The corresponding Read button opens the full linked sheet.
 * Never split a sentence, substitute a different officer, or display a
 * second command as though it were explanatory text. */
static void preview(uint8_t y)
{
    if (y>=16u) return;
    uint8_t start=1;
    switch (U.page) {
    case PG_TUTOR: case PG_CANDIDATES:
        if (U.page==PG_CANDIDATES && U.tab!=HALL_PORTRAITS) return;
        break;
    case PG_TECHNIQUE: start=y>8u && U.line[8][0] ? 8u : 4u; break;
    case PG_REPORT: start=U.tab || U.leaf || y<8u ? 3u : 9u; break;
    case PG_CREWS: case PG_UPKEEP: case PG_MILL: case PG_ORDERS:
    case PG_CANDIDATE: case PG_OFFICER: case PG_TRAINING: case PG_POST:
    case PG_WATCH: case PG_SECURITY: case PG_OFFICE:
    case PG_WORKS: case PG_PLANS: case PG_SUPPLY: case PG_RISK:
    case PG_GOOD: case PG_TENDERS: case PG_WAYBILL: case PG_LETTERS:
    case PG_SHIFT: case PG_SHEET: case PG_WARD: case PG_FACTION:
    case PG_HOURS_MARKET: case PG_VOTES: case PG_GOAL: case PG_CASE:
    case PG_OVERVIEW: case PG_BOOK: case PG_APPROACH: case PG_APPEAL:
    case PG_PORT: case PG_COUNCIL: case PG_PATHS: case PG_LAB:
        break;
    default: return;
    }
    uint8_t line=y+1u;
    for (uint8_t i=start;i<17u && line<17u;++i) {
        if (i==MC.header || i==MC.subtitle || U.style[i]==7u ||
            (U.style[i]==4u && !MC.icon[i])) continue;
        char *s=U.line[i];
        if (MC.icon[i] && strncmp(s,"[i]",3u)) continue;
        if (!strncmp(s,"[i]",3u)) s+=3;
        while (*s==' ') ++s;
        if (!*s || menu_width(s)>145u) continue;
        /* Read one complete numerical entry at a time. Longer paragraphs
         * and adjacent multi-line descriptions belong to the reader. */
        if (U.page==PG_APPEAL && U.ref==NONE) continue;
        if (U.page==PG_VOTES || U.page==PG_WATCH || U.page==PG_POST) continue;
        if (U.page==PG_CASE && (i==3u || i==4u || i==8u || i==9u)) continue;
        if (U.page==PG_GOAL && i>=10u) continue;
        if (U.page==PG_TECHNIQUE && i==14u) continue;
        if (U.page==PG_TENDERS && i>7u) break;
        if (U.page==PG_LETTERS) break;
        MC.source[line]=i;
        MC.style[line++]=INK_BODY;
    }
    if (line>y+1u) MC.style[y]=INK_THIN;
}

void menu_set_focus(uint8_t restore) MINE_BANKED
{
    (void)restore;
    uint8_t slots=MC.visible;
    if (U.cursor<MN.offset) MN.offset=U.cursor;
    if (U.cursor>=MN.offset+slots) MN.offset=U.cursor-slots+1u;
    if (U.choices<=slots) MN.offset=0;
    else if (U.choices-MN.offset<slots) MN.offset=U.choices-slots;
    for (uint8_t i=0;i<12u;++i) MC.focus[i]=255u;
    for (uint8_t y=MC.top;y<17u;++y) MC.style[y]=INK_SPACE;
    for (uint8_t i=0;i<slots && i+MN.offset<U.choices;++i) {
        uint8_t y=MC.top+2u*i,n=MN.offset+i;
        MC.source[y]=MC.source[y+1u]=n;
        MC.style[y]=INK_BUTTON;
        MC.style[y+1u]=INK_BEVEL;
        MC.focus[n]=y;
    }
    if (MC.bottom) choice_preview();
    else if (U.choices<slots) preview(MC.top+U.choices*2u);
    U.bar=U.leaves>1u || U.choices>slots;
    if (U.bar) {
        U.first_row=MC.top*8u;
        uint8_t track=136u-U.first_row;
        uint8_t per=U.choices ? U.choices : 1u;
        uint8_t full=U.leaves*per;
        uint8_t off=U.leaf*per+MN.offset;
        uint8_t visible=slots<per ? slots : per;
        U.scroll=U.first_row+(uint16_t)track*off/full;
        U.marker=U.first_row+(uint16_t)track*(off+visible)/full;
        if (U.marker-U.scroll<3u) {
            U.marker=U.scroll<133u ? U.scroll+3u : 136u;
            U.scroll=U.marker-3u;
        }
    }
    hours_scroll_controls();
    MC.lit=U.cursor;
    MC.draw=MN.offset;
}

uint8_t menu_prepare(void) MINE_BANKED
{
    if (paper()) return 0;
    memset(&MC,0,sizeof MC);
    heading_text();
    if (menu_document()) return 1;
    if (U.page==PG_WELL && U.ref>=4u && !MN.details) MN.details=15u;
    if (MN.details) return menu_inline();
    for (uint8_t i=0;i<U.choices;++i) {
        if (U.opcode[i]==PG_MANUAL || U.opcode[i]==PG_PRIMER)
            MC.icon[U.row[i]]=1;
    }
    if (!U.choices) {
        /* A free reading with no decisions is already a document. */
        MN.details=15u;
        return menu_inline();
    }
    menu_orders();
    if (!U.choices) { MN.details=15u; return menu_inline(); }
    if (U.cursor==255u) U.cursor=U.choices-1u;
    if (U.cursor>=U.choices) U.cursor=0;
    uint8_t art=picture_rows();
    U.art=picture(art);
    U.start=art;
    MN.paint=MENU_LIST;
    num_sheet();
    MC.style[17]=INK_FOOT;
    MC.style[art]=INK_TITLE;
    MC.tabs_y=NONE;
    uint8_t y=art+1u;
    if (!art) {
        MC.style[1]=INK_SUB;
        y=3;
    } else if (art==5u) {
        if (MC.subtitle_text[0]) MC.style[6]=INK_SUB;
        y=7;
    }
    if (U.tabs>1u) {
        MC.tabs_y=y;
        MC.style[y]=INK_TABS;
        MC.style[y+1u]=INK_TABS_END;
        menu_tabs();
        y+=2u;
    } else if (art==10u && MC.subtitle_text[0]) {
        MC.style[y++]=INK_SUB;
    }
    /* The workshop shows real fittings and batch progress. A portrait
     * audience has up to five replies. Keep every one visible beneath
     * those plates with the same compact actions as the journey form. */
    if (art==10u && (U.page==PG_MILL || U.page==PG_WELL || U.choices>3u)) {
        if (y+U.choices>17u) { U.invalid=246u; return 1; }
        MN.paint=MENU_FORM;
        MN.offset=U.bar=0;
        MC.top=y;
        MC.visible=U.choices;
        MC.lit=U.cursor;
        for (uint8_t i=0;i<U.choices;++i) {
            MC.focus[i]=y;
            MC.source[y]=i;
            MC.style[y++]=INK_INFO;
        }
        hours_scroll_controls();
        return 1;
    }
    MC.visible=(17u-y)/2u;
    if ((U.page==PG_CREWS && U.tab) || (U.page==PG_OFFICE && U.ref<STAFF)) {
        /* Reserve space for the divider and the focused action's facts. */
        MC.visible=(14u-y)/2u;
        MC.bottom=y+MC.visible*2u;
    }
    if (U.page==PG_SECURITY && !U.tab && U.ref<TITLES && R.site[U.ref].owned && U.choices<=5u) {
        MC.visible=5u;
        MC.bottom=y+2u*U.choices;
    }
    if (U.page==PG_VOTES && U.tab==1u && U.choices<=5u && U.choices>1u) {
        MC.visible=5u;
        MC.bottom=15u;
    }
    MC.top=y;
    menu_set_focus(1);
    return 1;
}
