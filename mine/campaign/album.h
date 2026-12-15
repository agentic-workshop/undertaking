#ifndef HOUSE_BOOK_H
#define HOUSE_BOOK_H
#include "campaign.h"
#include "ui.h"

enum Page {
    PG_NONE, PG_RESUME, PG_INTRO, PG_DESK, PG_WORLD, PG_RIDE, PG_TOWN, PG_WILD,
    PG_LAND, PG_MINE, PG_WORKS, PG_UPKEEP, PG_REPORT, PG_TITLES, PG_WATCH,
    PG_CALL, PG_OFFICERS, PG_OFFICER, PG_POST, PG_BAG, PG_SHIFT, PG_BOOK,
    PG_LETTERS, PG_GOAL, PG_GUIDE, PG_HELP, PG_FILE, PG_NOTE,
    PG_WARD, PG_MILL, PG_COUNCIL, PG_VOTES, PG_LAB, PG_RECIPES, PG_MARKET,
    PG_GOOD, PG_FINANCE, PG_BANK, PG_CLUB, PG_LOANS, PG_NOTEBOOK, PG_PATRON,
    PG_CHAPEL, PG_MOUNT, PG_OATH, PG_CLASH, PG_END, PG_SCORE, PG_RESTART,
    PG_CONFIRM, PG_BAD, PG_NEWS, PG_DEMAND, PG_PATHS, PG_WOKE, PG_ORIGIN, PG_RESTORE,
    PG_PRIMER, PG_SOCKET, PG_CODEX, PG_BLOCK, PG_PRECINCT, PG_ADDRESSES,
    PG_LINK, PG_LINES, PG_TUTOR, PG_RANGE, PG_ROLL, PG_SERVICE, PG_PRIVILEGE,
    PG_TENDERS, PG_WAYBILL, PG_FREIGHT, PG_TRACE, PG_APPROACH,
#ifdef MINE_TRIAL
    PG_TERMS, PG_CLAUSE,
#endif
#ifdef MINE_HOURS
    PG_CABINET, PG_CANDIDATES, PG_CANDIDATE, PG_OFFICE,
    PG_FACTIONS,
    PG_FACTION, PG_HOURS_MARKET, PG_PLANS, PG_CREWS,
    PG_CASES, PG_CASE, PG_TREASURY, PG_MANUAL,
    PG_SHEET, PG_RISK, PG_TRAINING, PG_SECURITY,
    PG_SCIENCE, PG_TECHNIQUE, PG_HOURS_REVIEW, PG_HOURS_RECEIPT, PG_SUPPLY,
    PG_ORDERS, PG_HOURS_DISPATCH, PG_RELIC, PG_PORT, PG_APPEAL,
#endif
    PG_TOTAL
};

enum Illus {
    I_NONE, I_MAP, I_CITY, I_BANK, I_CLUB, I_RIDER, I_WELL, I_MASTER,
    I_PIT, I_DESK, I_LAB, I_MILL, I_CHAPEL, I_RAIL, I_CROWN, I_PEAK,
    I_PAPER, I_CAVE, I_EXCHANGE, I_DOCK, I_SHORE, I_EXPRESS,
    I_BELL, I_STAG, I_MOTH, I_SEALED, I_USURPED, I_ASCENDED, I_DEVOURED,
    I_FACE0, I_FACE1, I_FACE2, I_FACE3, I_FACE4, I_FACE5, I_PIPES, I_SOCKET, I_ROAD, I_MAIL
#ifdef MINE_HOURS
    , I_HOURS_FACE, I_HOURS_FACE_LAST=86, I_HOURS_SEAL
#endif
};

/* Operations below PG_TOTAL navigate. The middle range is reserved for
 * common controls. 128 + action applies the corresponding economic order. */
enum MenuOp {
#ifdef MINE_HOURS
    OP_BACK=104,
#else
    OP_BACK=80,
#endif
    OP_ATLAS, OP_HERE, OP_DESK, OP_ENTER, OP_SOUND, OP_HOME, OP_READ,
    OP_SAVE, OP_LOAD, OP_LEAVE, OP_NEW, OP_ACCEPT, OP_STREET, OP_ADVANCE,
    OP_TOWN, OP_CODEX, OP_PLAN, OP_LOCATE, OP_TUTOR, OP_STATION, OP_TRACE,
#ifdef MINE_TRIAL
    OP_RULE, OP_SIGN_RULES,
#endif
    OP_ACTION=128, OP_REVIEW=192
};

/* The controller distinguishes pages, common commands and orders by
 * number. An extra page must never turn Back into a forward link. */
typedef char MenuNumbersFit[(int)PG_TOTAL<=(int)OP_BACK && OP_TRACE<OP_ACTION &&
    OP_ACTION+ACT_SPONSOR<OP_REVIEW && OP_REVIEW+ACT_SPONSOR<=255 ? 1 : -1];
#ifdef MINE_HOURS
typedef char HoursOrderNumbersFit[OP_ACTION+ACT_RETIRE_STAFF<OP_REVIEW &&
    OP_REVIEW+ACT_RETIRE_STAFF<=255 ? 1 : -1];
#endif
#ifdef MINE_TRIAL
typedef char TrialNumbersFit[OP_SIGN_RULES<OP_ACTION && OP_ACTION+ACT_WARRANT<OP_REVIEW &&
    OP_REVIEW+ACT_WARRANT<=255 ? 1 : -1];
#endif

typedef struct {
    uint8_t page, ref, cursor;
#ifdef MINE_HOURS
    uint8_t tab;
#endif
} Bookmark;

typedef struct {
    uint8_t page, ref, cursor, choices, art, start, ready, frame;
    uint8_t invalid, mask, depth, city, code, arg, result, has_bill;
    uint8_t wake, in_transit, intro, first, tint, mark, quiet, seal;
#ifdef MINE_HOURS
    Bookmark back[12];
#else
    Bookmark back[16];
#endif
    uint8_t opcode[12], param[12], row[12];
    uint8_t style[18];
    char line[18][40];
    uint8_t bell, sound, sound_step, flags, initialized;
    /* Screen copy in bank zero, outside the journal payload. */
    uint8_t last_page, last_art, last_start;
#ifdef MINE_HOURS
    uint8_t old_style[10];
    uint8_t tab, tabs, scroll, chunks, bar, first_row, active_card, marker;
    char printed[10][40];
#else
    uint8_t old_style[18];
    char printed[18][40];
#endif
    uint16_t draft, open_cash;
    uint8_t leaf, leaves;
    uint8_t anchor, overlay;
} Album;

#ifdef MINE_BANKED_ROM
#ifdef MINE_HOURS
extern __at (0xd540) Album album;
#else
extern __at (0xd400) Album album;
#endif
#else
extern Album album;
#endif
#define U album

uint8_t campaign_street(uint8_t cell) MINE_BANKED;
void page_desk(void) MINE_BANKED;
void page_land(void) MINE_BANKED;
void page_borough(void) MINE_BANKED;
void page_itinerary(void) MINE_BANKED;
void page_waybill(void) MINE_BANKED;
void page_exchange(void) MINE_BANKED;
void exchange_key(uint8_t key) MINE_BANKED;
void page_finance(void) MINE_BANKED;
void page_conclusion(void) MINE_BANKED;
void page_directory(void) MINE_BANKED;
void page_build(void) MINE_BANKED;
void page_key(uint8_t key) MINE_BANKED;
void page_render(uint8_t partial) MINE_BANKED;
void page_motion(void) MINE_BANKED;
void page_point(void) MINE_BANKED;
void works_load(uint8_t view) MINE_BANKED;
void works_mark(uint8_t view,uint8_t focus,uint8_t flags,uint8_t frame) MINE_BANKED;
void paint_scene(uint8_t art) MINE_BANKED;
void page_beep(uint8_t sound) MINE_BANKED;
void page_music(void) MINE_BANKED;
#endif
