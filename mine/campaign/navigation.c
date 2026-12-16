#include "album.h"
#include "socket.h"
#include "primer.h"
#include "transfer.h"
#include "rail.h"
#include "reach.h"
#include "streets.h"
#include "tutorial.h"
#include "controls.h"
#include "hal.h"
#include "game.h"
#ifdef MINE_HOURS
#include "hours/field.h"
#include "menu/layout.h"
#include "menu/input.h"
#include "menu/landmarks.h"
#include "hours/standing.h"
#include "hours/orders.h"
#include "country.h"
#endif
#ifdef MINE_BANKED_ROM
#include <gb/gb.h>
#include "codex/reader/reader.h"
#endif
#include <string.h>

#ifdef MINE_BANKED_ROM
#ifdef MINE_HOURS
__at (0xd540) Album album;
#else
__at (0xd400) Album album;
#endif
#else
Album album;
#endif
#ifdef MINE_HOURS
typedef char AlbumFits[sizeof(Album)<=0x500u ? 1 : -1];
typedef char HoursOrdersFit[OP_REVIEW+ACT_RETIRE_STAFF<=255 ? 1 : -1];
#include "hours/navigation.inc"
#else
typedef char AlbumFits[sizeof(Album)<=0x640u ? 1 : -1];
#endif

enum { BOOKMARKS=sizeof U.back/sizeof U.back[0] };

/* Only the open card is materialised. Back restores the selected row
 * and reading position even across a confirmation. */
static void jump(uint8_t page,uint8_t ref)
{
    U.mark=U.has_bill=0;
    U.page=page;
    U.ref=ref;
    if (page==PG_WORLD || page==PG_TOWN) {
        U.anchor=NONE;
        U.overlay=0;
    }
    U.cursor=U.leaf=0;
    U.leaves=1;
#ifdef MINE_HOURS
    U.tab=0;
    /* Start the reading on the first prose term. Up can always inspect
     * the two linked figures above a creature's description. */
    if (page==PG_MANUAL && ref>=HI_CREATURE_0 && ref<=HI_CREATURE_6) U.cursor=2;
    MN.offset=MN.details=MN.turn=MN.restoring=0;
#endif
}

static void back(void);

static void push(uint8_t page,uint8_t ref)
{
#ifdef MINE_HOURS
    if (page==PG_PRIMER) { page=PG_MANUAL; ref=menu_primer(ref); }
    if (U.page==page && U.ref==ref) return;
    /* A dated statement is an explicit request for Accounts. It may
     * be opened while an older Steward page is further down the stack.
     * A lookup must never consume the Forecast that requested it. */
    if (page==PG_REPORT && (U.page==PG_RISK || U.page==PG_SHEET)) {
        menu_record();
        jump(page,ref);
        return;
    }
    /* Collapse loops within one section. When leaving an open hub
     * its bookmark is not on the stack yet. Stop here too, or a
     * second visit to Mine works can silently eat an unsigned order. */
    if (U.page!=PG_DESK && U.page!=PG_GUIDE &&
        /* Quotes are directional even when rail_pair() is not. Each
         * opening must return to the station or case that asked for it. */
        page!=PG_LINK && page!=PG_RIDE &&
        page!=PG_MANUAL && page!=PG_CODEX && page!=PG_CONFIRM &&
        page!=PG_DESK && page!=PG_GUIDE && page!=PG_NEWS && page!=PG_GOOD) {
        for (uint8_t i=U.depth;i;--i) {
            const Bookmark *b=U.back+i-1u;
            /* A hub is a temporary detour. A lookup from Core must not
             * consume the quotation, location or list underneath Core,
             * even if it visits another copy of the same subject. */
            if (b->page==PG_DESK || b->page==PG_GUIDE) break;
            if (b->page==page && (b->ref==ref || page==PG_WORLD || page==PG_TOWN)) {
                U.depth=i;
                back();
                return;
            }
        }
    }
    menu_record();
    jump(page,ref);
    menu_recall();
#else
    /* A lead replaces its receipt or refusal. Bookmark the original
     * selection so B returns to the order that opened it. */
    if ((U.page==PG_NEWS || U.page==PG_BAD || U.page==PG_CONFIRM) && U.depth
#ifdef MINE_HOURS
        && page!=PG_MANUAL
#endif
        ) back();
    if (U.page==page && U.ref==ref) return;
    if (U.depth==BOOKMARKS) {
        memmove(U.back,U.back+1,(BOOKMARKS-1u)*sizeof(Bookmark));
        --U.depth;
    }
    Bookmark *b=U.back+U.depth++;
    b->page=U.page;
    b->ref=U.ref;
    /* Maps have no item reference. Use that byte for the lens and the
     * unsent railway petition. Numbers 1..20 identify stations. */
    if (U.page==PG_WORLD || U.page==PG_TOWN)
        b->ref=(U.overlay<<7)|(U.anchor<STATIONS ? U.anchor+1u : 0u);
    /* Store the cell itself for maps. Lines have at most 12 choices,
     * so the upper nibble is available for the leaf of a ledger. */
    b->cursor=U.page==PG_WORLD ? R.focus : U.page==PG_TOWN ? U.city :
              (U.leaf<<4)|U.cursor;
#ifdef MINE_HOURS
    b->tab=U.tab;
#endif
    jump(page,ref);
#endif
}

static void root(uint8_t page,uint8_t ref)
{
    U.depth=0;
#ifdef MINE_HOURS
    U.flags=0;
    MN.live=0;
    MN.place=NONE;
#endif
    jump(page,ref);
}

static void here(void)
{
    uint8_t p=R.where;
    if (p==NONE) root(R.home<HEXES ? PG_WILD : PG_RANGE,R.home);
    else if (p==CITY) root(PG_TOWN,0);
    else if (p==CHAPEL) root(PG_CHAPEL,0);
    else if (p==PEAK) root(PG_MOUNT,0);
    else if (p<PITS && R.site[p].owned) root(PG_MINE,p);
    else root(PG_LAND,p);
}

#ifdef MINE_HOURS
static uint8_t desk_is_open(void)
{
    return U.page==PG_DESK;
}
#else
#define desk_is_open() (U.page==PG_DESK)
#endif

static void back(void)
{
#ifdef MINE_HOURS
    menu_remember();
    if (!U.depth && MN.intended) { U.page=PG_NONE; return; }
#endif
    if (U.depth) {
        const Bookmark *b=&U.back[--U.depth];
        jump(b->page,b->ref);
#ifdef MINE_HOURS
        U.tab=b->tab;
        menu_restore(U.depth);
#endif
        if (U.page==PG_WORLD || U.page==PG_TOWN) {
            U.ref=0;
            U.overlay=b->ref>>7;
            if (U.page==PG_WORLD) {
                if (b->ref&31u) U.anchor=(b->ref&31u)-1u;
                R.focus=b->cursor;
            } else U.city=b->cursor;
        }
        else { U.cursor=b->cursor&15u; U.leaf=b->cursor>>4; }
    } else if (U.page==PG_RESUME) {
        U.intro=0;
        push(PG_ORIGIN,0);
    } else if (U.page==PG_END || U.page==PG_CLASH) {
        return;
#ifdef MINE_HOURS
    } else if (U.page==PG_INTRO && R.where<PITS && R.active==R.where) {
        ui_live_return();
        campaign_detail(R.where);
    } else if (U.flags && R.where==U.flags-1u && R.active==R.where) {
        campaign_detail(U.flags-1u);
#endif
    } else if (U.page==PG_MINE) {
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        ui_find_lift();
#endif
        campaign_detail(R.where);
    } else if (U.page==PG_WORLD || desk_is_open() || U.page==PG_INTRO ||
               U.page==PG_WOKE) here();
    else {
        R.focus=R.home;
        root(PG_WORLD,0);
    }
}

#ifndef MINE_HOURS
/* Page counts depend only on public information. An intervening shift
 * can change the number of letters, or make a previous order disappear. */
static uint8_t page_count(void)
{
    switch (U.page) {
    case PG_LINES: case PG_ROLL: return 4;
    case PG_HELP: case PG_BOOK: case PG_SHIFT: return 3;
    case PG_LINK: case PG_GUIDE: case PG_REPORT: case PG_TITLES:
    case PG_TENDERS: case PG_WAYBILL: case PG_LOANS: case PG_MILL: case PG_OFFICERS: case PG_BAG: return 2;
    case PG_LETTERS: return R.notices>3 ? 2 : 1;
    default: return 1;
    }
}
#endif

void page_build(void) MINE_BANKED
{
#ifdef MINE_HOURS
    MN.paint=MENU_NONE;
    U.invalid=0;
    if (U.page==PG_CODEX || U.page==PG_LESSON || (U.page==PG_MANUAL && U.ref!=HI_INDEX)) {
        memset(U.style,0,sizeof U.style);
        for (uint8_t i=0;i<18u;++i) U.line[i][0]=0;
        menu_read();
        return;
    }
    uint8_t expanded=hours_expanded_card();
    hours_scroll_begin(expanded);
#else
    U.leaves=page_count();
    if (U.leaf>=U.leaves) U.leaf=U.cursor=0;
#endif
    U.choices=U.art=U.start=0;
    memset(U.style,0,sizeof U.style);
    for (uint8_t i=0;i<18;++i) U.line[i][0]=0;
    strcpy(U.line[17],"A Choose    B Back    Sel House");
    U.style[17]=2;
#ifdef MINE_HOURS
    if (expanded) hours_build_card();
    else {
        uint8_t leaf=U.leaf;
        U.leaf=hours_legacy_index();
#endif
    switch (U.page) {
    case PG_WORLD: case PG_RIDE: case PG_WILD: case PG_LAND:
    case PG_MINE: case PG_WORKS: case PG_UPKEEP: case PG_NOTE:
        page_land(); break;
    case PG_TENDERS: case PG_WAYBILL: case PG_FREIGHT: page_waybill(); break;
    case PG_APPROACH: page_approach(); break;
    case PG_TRACE: page_itinerary(); break;
    case PG_LINK: case PG_LINES:
        if (U.page==PG_LINK && U.leaf) page_itinerary();
        else page_lines();
        break;
    case PG_BLOCK: case PG_PRECINCT: case PG_ADDRESSES: case PG_PRIVILEGE: page_blocks(); break;
    case PG_TUTOR: page_tutorial(); break;
    case PG_RANGE: case PG_ROLL: case PG_SERVICE: page_range(); break;
    case PG_TOWN: case PG_WARD: case PG_MILL: case PG_COUNCIL: case PG_VOTES:
    case PG_LAB: case PG_RECIPES: case PG_MARKET:
        page_borough(); break;
    case PG_GOOD: page_exchange(); break;
    case PG_FINANCE: case PG_BANK: case PG_CLUB: case PG_LOANS:
    case PG_NOTEBOOK: case PG_PATRON: case PG_BAD: case PG_DEMAND:
        page_finance(); break;
    case PG_CONFIRM:
#ifdef MINE_HOURS
        if (U.code==ACT_SURVEY) { country_review(); break; }
#endif
        if (U.code==ACT_INVOICE || U.code==ACT_SPONSOR) page_waybill();
        else if (U.code==ACT_FIT) page_socket();
        else if (U.code==ACT_BLOCK || U.code==ACT_IMPROVE) page_blocks();
        else if (U.code==ACT_CHARTER || U.code==ACT_SERVICE) page_range();
        else page_finance();
        break;
    case PG_SOCKET: page_socket(); break;
    case PG_PRIMER: page_primer(); break;
    case PG_CHAPEL: case PG_MOUNT: case PG_OATH: case PG_CLASH:
    case PG_END: case PG_SCORE: case PG_RESTART: case PG_PATHS: case PG_WOKE:
        page_conclusion(); break;
    case PG_REPORT: case PG_TITLES: case PG_WATCH: case PG_CALL:
    case PG_OFFICERS: case PG_OFFICER: case PG_POST: case PG_LETTERS:
        page_directory(); break;
    case PG_NEWS:
        if (U.ref==ACT_EXPLORE) reach_receipt();
        else page_directory();
        break;
    default: page_desk(); break;
    }
#ifdef MINE_HOURS
        U.leaf=leaf;
    }
    uint8_t focus=U.cursor;
    hours_scroll_finish(expanded);
    uint8_t clamped=U.cursor;
    U.cursor=focus; /* Lists clamp after the action rows have been assembled. */
    menu_motion();
    if (!menu_prepare()) U.cursor=clamped;
#else
    if (U.cursor>=U.choices) U.cursor=0;
    if (U.leaves>1) {
        strcpy(U.line[17],"L/R  1/2    A Pick    B Back");
        if (U.page==PG_LINK) strcpy(U.line[17],U.leaf ? "L/R  2/2  Petition    B Back" : "L/R  1/2  Routes    B Back");
        U.line[17][5]='1'+U.leaf;
        U.line[17][7]='0'+U.leaves;
        U.style[17]=2;
    }
#endif
}

static void fail(uint8_t why)
{
    U.result=why;
    push(PG_BAD,why);
    page_beep(4);
}

static void apply(uint8_t code,uint8_t arg)
{
    if (code==ACT_TRAVEL) {
        uint8_t train=rail_service(reach_node(R.home),reach_node(arg));
        passage_start(train && train==campaign_turns(R.home,arg) ? BY_RAIL : BY_ROAD);
    }
#ifdef MINE_HOURS
    uint8_t payments[WARDS];
#endif
    U.has_bill=code==ACT_WAIT ? arg : code==ACT_WORK;
    if (U.has_bill) {
        U.open_cash=R.cash;
        if (R.where<PITS && R.where==R.active && R.site[R.where].owned) {
            /* The pit and shift pages have no confirmation in progress.
             * Keep their opening meters in the two review bytes until
             * jump() clears has_bill. At most 3 shifts x 8 ore can sell,
             * so the low byte gives the exact delta even across wrap. */
            U.code=(uint8_t)mine_sim.sold;
            U.arg=R.inventory[R.site[R.where].product];
        }
    }
    uint8_t before=code==ACT_MAKE ?
#ifdef MINE_HOURS
        (R.inventory[GLASS+arg]==98u ? 1u : socket_output(arg)) :
#else
        R.inventory[GLASS+arg] :
#endif
        (code==ACT_CANVASS || code==ACT_SPONSOR) && arg<WARDS ? R.votes[arg] : 0;
#ifdef MINE_HOURS
    uint8_t closing=R.crisis && R.clock==1u && hours_closing_order(code);
    uint16_t opening=R.cash;
    uint16_t detail=closing ? hours_closing_detail(code,arg) : 0;
    if (code==ACT_CASE || code==ACT_FAVOUR) hours_snapshot_standing();
    if (U.has_bill && U.page==PG_SHIFT) {
        memset(payments,0,sizeof payments);
        hours_note_returns=payments;
    }
#endif
    uint8_t result=campaign_act(code,arg);
#ifdef MINE_HOURS
    hours_note_returns=0;
#endif
    if (result!=OKAY) {
        fail(result);
        return;
    }
#ifdef MINE_HOURS
    menu_stop();
    if (U.has_bill && U.page==PG_SHIFT) {
        /* The first payment in a three-shift run can roll out of the post.
         * Back saves all four credits, including any limited by the cash
         * ceiling. The two review fields remain available for pit meters. */
        U.draft=payments[0]|((uint16_t)payments[1]<<8);
        U.result=payments[2];
        U.mark=payments[3];
    }
#endif
    if (R.ending) {
#ifdef MINE_HOURS
        if (closing && R.ending==DEVOURED) {
            root(PG_NEWS,code);
            U.arg=arg;
            U.mark=1;
            U.open_cash=opening;
            U.draft=detail;
        } else
#endif
        root(PG_END,0);
        page_beep(5);
        return;
    }
    page_beep(3);
#ifdef MINE_HOURS
    if (hours_order_card(code)) {
        U.arg=arg;
        push(PG_NEWS,code);
        U.open_cash=opening;
    } else
#endif
    switch (code) {
    case ACT_TRAVEL:
#ifdef MINE_HOURS
        ui_live_return();
        MN.recent=0;
        memset(MN.remember_page,0,sizeof MN.remember_page);
#endif
        if (R.where==CITY) {
            U.city=street_address(4);
#ifdef MINE_HOURS
            /* An accepted visit from the remote plan lands at the
             * requested doorway. Ordinary travel starts at Exchange. */
            if (U.depth && U.back[U.depth-1u].page==PG_OVERVIEW)
                U.city=U.back[U.depth-1u].ref;
#endif
        }
#ifdef MINE_HOURS
        /* The old route is spent. Put the case on top of the new
         * destination. B steps outside, never back onto a signed trip.
         * No testimony or payment is selected on the player's behalf. */
        if (U.page==PG_RIDE && U.depth && U.back[U.depth-1u].page==PG_CASE) {
            uint8_t file=U.back[U.depth-1u].ref;
            here();
            push(PG_CASE,file);
            break;
        }
#endif
        here(); break;
    case ACT_CONNECT: case ACT_LIFT_LINE:
        back();
        U.anchor=NONE;
        break;
    case ACT_EXPLORE: push(PG_NEWS,code); break;
    case ACT_CHARTER: push(PG_SERVICE,arg); break;
    case ACT_INVOICE: case ACT_SPONSOR:
        push(PG_FREIGHT,arg+(code==ACT_SPONSOR ? WARDS : 0u));
        U.mark=before;
        break;
    case ACT_CANVASS:
        /* A counter-bid can erase the new point. A patron calling in
         * the entire ward on the same shift is a different loss. */
        if (U.page==PG_WARD && R.votes[arg]<=before) {
            U.mark=R.votes[arg]<before ? 2u : 1u;
            if (!before) {
                /* Losing the only point looks the same in the totals.
                 * Use the public record, or stay neutral if it rolled off. */
                U.mark=3;
                for (uint8_t i=0;i<LOG_SIZE;++i) {
                    const Chronicle *c=&R.log[i];
                    if (c->tick!=R.turn) continue;
                    if (c->kind==EV_FAVOUR && c->ref==arg) U.mark=2;
                    if (c->kind==EV_LOST && c->ref==DISTRICT+arg) U.mark=1;
                }
            }
        }
        break;
    case ACT_MERCY:
        if (U.page==PG_WARD) U.mark=0;
        break;
    case ACT_MAKE:
#ifdef MINE_HOURS
        /* A closing shift can deliver or consume this ware after the
         * batch. Report this mould's yield, independent of mail. */
        U.mark=before;
#else
        U.mark=R.inventory[GLASS+arg]-before;
#endif
        U.tint=0;
        break;
    case ACT_BUY:
        if (arg<PITS) here();
        break;
#ifndef MINE_HOURS
    case ACT_ASSIGN: back(); break;
#endif
    case ACT_STAND: root(PG_WOKE,0); break;
    case ACT_RITE: root(PG_CLASH,0); break;
    case ACT_ADVANCE: jump(PG_CLASH,0); break;
    case ACT_FLEE: here(); break;
    case ACT_SURVEY: push(PG_NEWS,0); break;
    case ACT_CREDIT: case ACT_TRADE: case ACT_CONTRACT: case ACT_LEND:
    case ACT_PACT: case ACT_STUDY: case ACT_LOCAL_BUILD: case ACT_SETTLE: case ACT_QUASH:
        push(PG_NEWS,code); break;
    default: break;
    }
    if (R.crisis && !U.wake) {
        U.wake=1;
        if (U.page==PG_NEWS || U.page==PG_FREIGHT) back();
        if (U.page!=PG_WOKE) push(PG_WOKE,0);
    }
}

static void select_item(uint8_t op,uint8_t ref)
{
#ifdef MINE_HOURS
    if (MN.intended==OPENING_CORE && U.page==PG_DESK) {
        if (op==PG_CABINET) {
            MN.intended=OPENING_LEDGER;
            U.page=PG_NONE;
            return;
        }
        uint8_t note=menu_prologue_target(op,ref);
        if (note) { push(PG_LESSON,note); return; }
    }
#endif
    if (op<PG_TOTAL) {
#ifdef MINE_HOURS
        /* A work order can open the coal bid without changing the saved
         * mine reference. The high bit belongs to this link only. */
        if (op==PG_SUPPLY && ref>=HOURS_BID_REF(0) && ref<HOURS_BID_REF(PITS)) {
            push(PG_SUPPLY,ref&0x7fu);
            U.tab=1u;
            U.cursor=U.leaf=0;
            MN.offset=0;
            return;
        }
        if ((op==PG_CASES && U.page==PG_TREASURY) ||
            (op==PG_TREASURY && U.page==PG_CASES)) {
            uint8_t chapter=U.tab;
            /* The two books index one investigation. Keep the chapter
             * even after a horizontal switch and preserve B as a return. */
            if (U.depth && U.back[U.depth-1u].page==op &&
                U.back[U.depth-1u].tab==chapter) { back(); return; }
            menu_record();
            jump(op,0);
            U.tab=chapter;
            return;
        }
        /* A chapter clue always opens the corresponding Casebook or
         * Treasury tab. It never advances the case by itself. */
        if ((op==PG_CASES || op==PG_TREASURY) && U.page==PG_WELL && ref && ref<=3u) {
            menu_record();
            jump(op,0);
            U.tab=ref-1u;
            if (op==PG_CASES) U.cursor=1;
            return;
        }
        if (U.page==PG_OVERVIEW && U.ref==ST_CENTRAL_CELL && op==PG_SCIENCE) {
            push(PG_STATION,0);
            U.tab=1u;
            return;
        }
        /* Local hearings at Mount Orra share the register with city gaols.
         * Resolve the arrival tab only on entry. Back restores its own tab. */
        if (op==PG_APPEAL && U.page==PG_MOUNT && ref==NONE) {
            push(op,ref);
            U.tab=1;
            return;
        }
#endif
        if (op==PG_LETTERS) R.unread=R.letters=0;
        if (op==PG_ORIGIN) U.intro=R.tutor[0];
        uint8_t recover=op==PG_WARD && (U.page==PG_BLOCK || U.page==PG_PRECINCT) &&
            ref<WARDS && R.site[DISTRICT+ref].owned && !R.site[DISTRICT+ref].fault &&
            !R.votes[ref];
        push(op,ref);
        if (recover) U.cursor=1; /* Highlight Canvass without spending anything. */
        if (op==PG_WORLD
#ifdef MINE_HOURS
            && !MN.restoring
#endif
            ) R.focus=R.home;
    } else if (op>=OP_REVIEW) {
        push(PG_CONFIRM,ref);
        U.code=op-OP_REVIEW;
        U.arg=ref;
    } else if (op>=OP_ACTION) apply(op-OP_ACTION,ref);
    else switch (op) {
#ifdef MINE_HOURS
    case OP_CODEX: push(PG_CODEX,0); break;
    case OP_SAFE:
        /* Never start a local transaction from a remote desk. */
        if (R.where==CITY) push(PG_FINANCE,0);
        else push(PG_RIDE,R.posts[CITY]);
        break;
#elif defined(MINE_BANKED_ROM)
    case OP_CODEX: codex_journal(); break;
#endif
    case OP_ACCEPT: {
        uint8_t order=U.code,arg=U.arg;
        back();
        apply(order,arg);
        break;
    }
    case OP_BACK: back(); break;
    case OP_TUTOR:
#ifdef MINE_HOURS
        if (ref) { push(PG_LESSON,ref); break; }
#endif
        tutorial_option(ref); break;
    case OP_LOCATE:
#ifdef MINE_HOURS
        if (ref<TOWN_SIZE) {
#else
        if (R.where==CITY && ref<TOWN_SIZE) {
#endif
            push(PG_TOWN,0);
            U.city=ref;
        }
        break;
    case OP_TRACE:
        /* Visiting an itinerary is modal. No order, save or book may
         * overwrite the old focus before it is handed back. */
        U.arg=R.focus;
        push(PG_TRACE,ref);
        U.overlay=1;
        U.tint=40;
        break;
    case OP_STATION:
        if (ref<STATIONS) {
            push(PG_WORLD,0);
            R.focus=reach_hex(ref);
        }
        break;
    case OP_PLAN:
        if (ref>=STATIONS) break;
        if ((U.page==PG_RIDE
#ifdef MINE_HOURS
                || U.page==PG_REGION
#endif
            ) && U.depth && U.back[U.depth-1u].page==PG_WORLD) back();
        else push(PG_WORLD,0);
        U.anchor=ref;
        R.focus=reach_hex(ref);
        break;
    case OP_ENTER:
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        if (ref && R.active==R.where) ui_find_station(ref-1u);
        else if (!U.flags || R.where!=U.flags-1u) ui_find_lift();
        else ui_live_return();
#endif
        campaign_detail(R.where);
        break;
    case OP_DESK:
#ifdef MINE_HOURS
        push(PG_DESK,0);
#else
        root(PG_DESK,0);
#endif
        break;
    case OP_HERE: here(); break;
    case OP_ATLAS:
        push(PG_WORLD,0);
        R.focus=ref<PLACES ? R.posts[ref] : R.home;
        break;
    case OP_TOWN:
#ifdef MINE_HOURS
        if (R.where==CITY) push(PG_TOWN,0);
#else
        if (R.where==CITY) here();
#endif
        else push(PG_RIDE,R.posts[CITY]);
        break;
    case OP_STREET:
        if (R.where==CITY) push(PG_WARD,ref);
        else push(PG_RIDE,R.posts[CITY]);
        break;
    case OP_SOUND: R.muted^=1u; page_beep(6); break;
    case OP_SAVE:
#ifdef MINE_HOURS
        if (campaign_replacing()) {
            if (U.page!=PG_RESTORE || U.ref!=1u) {
                push(PG_RESTORE,1u);
                break;
            }
            back();
        }
#endif
        passage_start(TO_FILE);
        U.result=campaign_save();
        if (U.result) fail(U.result);
        else { push(PG_FILE,0); page_beep(3); }
        break;
    case OP_LOAD:
        passage_start(FROM_FILE);
        U.result=campaign_restore();
        if (U.result) fail(U.result);
        else {
#ifdef MINE_HOURS
            menu_attach();
            ui_live_return();
#endif
            U.city=street_address(4);
            U.wake=R.crisis;
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
            if (trial_imported()) {
                root(PG_TERMS,TERMS_IMPORT);
                U.mark=T_ALL;
                break;
            }
#endif
            if (R.ending) root(PG_END,0);
            else if (R.route) root(PG_CLASH,0);
            else here();
        }
        break;
    case OP_LEAVE: push(PG_ORIGIN,0); U.intro=ref; break;
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    case OP_NEW:
        push(PG_TERMS,ref==1 ? TERMS_REPLAY : TERMS_NEW);
        U.mark=ref==1 ? R.trial_rules : T_ALL;
        break;
    case OP_RULE:
        if (U.ref!=TERMS_BOOK) {
            if (ref) U.mark^=ref;
            else U.mark=U.mark ? 0 : T_ALL;
        }
        break;
    case OP_SIGN_RULES: {
        /* The pending mask lives on this page only. A new House clears
         * its books, so carry the signature on the stack over ui_init. */
        uint8_t terms=U.mark;
        if (U.ref==TERMS_IMPORT) {
            R.trial_rules=terms;
            trial_set_pace();
            here();
        } else {
            uint8_t guided=U.ref==TERMS_REPLAY ? R.tutor[0] : U.intro;
            sim_init(U.ref==TERMS_REPLAY ? R.seed : U.draft);
            ui_init();
            R.tutor[0]=guided;
            R.trial_rules=terms;
            trial_set_pace();
        }
        break;
    }
#else
    case OP_NEW: {
        uint16_t seed=ref==2 ? U.draft : ref ? R.seed : (uint16_t)(R.seed*25173u+13849u);
        uint8_t guided=ref==1 ? R.tutor[0] : U.page==PG_ORIGIN && U.intro;
        sim_init(seed);
        ui_init();
        R.tutor[0]=guided;
        break;
    }
#endif
    }
}

/* A seed assigns an address once. Art, signs and controls share it. */
uint8_t campaign_street(uint8_t cell) MINE_BANKED
{
    return street_at(cell);
}

/* Each bend on the foundry drawing has an explicit neighbour. The
 * shared Cinder feed goes directly to the Coil on the top rail. */
static uint8_t flow_key(uint8_t key)
{
    static const uint8_t pipes[4][GOODS]={
        {GLASS,GLASS,TONIC,COIL,SEAL,SEAL,SEAL},
        {CINDER,SALT,ICHOR,CINDER,ICHOR,GLASS,COIL},
        {ICHOR,CINDER,SALT,TONIC,GLASS,SEAL,COIL},
        {SALT,ICHOR,CINDER,TONIC,GLASS,SEAL,COIL}
    };
    uint8_t d=key&UI_RIGHT ? 0 : key&UI_LEFT ? 1 : key&UI_UP ? 2 : 3;
    return pipes[d][U.ref];
}

static void select_map(void)
{
    if (U.page==PG_RECIPES) {
        if (U.ref>=RAW && R.where==CITY) push(PG_MILL,U.ref-GLASS);
        else push(PG_PRIMER,PR_CINDER+U.ref);
    } else if (U.page==PG_WORLD) {
        uint8_t node=reach_node(R.focus);
        if (U.anchor<STATIONS) {
            uint8_t pair=rail_pair(U.anchor,node);
            if (pair!=NONE) push(PG_LINK,pair);
            else page_beep(4);
        }
#ifdef MINE_HOURS
        else push(PG_REGION,R.focus);
#else
        else if (R.focus!=R.home || node!=NONE) push(PG_RIDE,R.focus);
        else here();
#endif
    } else {
#ifdef MINE_HOURS
        if (R.where==CITY && !R.travelling && U.city==ST_WELL_CELL) push(PG_WELL,0);
        else if (R.where==CITY && !R.travelling && U.city==ST_CENTRAL_CELL) push(PG_STATION,0);
        else push(PG_OVERVIEW,U.city);
#else
        static const uint8_t offices[5]={PG_MARKET,PG_COUNCIL,PG_LAB,PG_BANK,PG_CLUB};
        uint8_t id=campaign_street(U.city);
        if (id==NONE) push(PG_BLOCK,U.city);
        else push(id<WARDS ? PG_WARD : offices[id-WARDS],id);
#endif
    }
}

/* A cartographer stops at the edge of the paper. There is no wrap from
 * the westernmost estate to its neighbour on the far eastern shore. */
static uint8_t steer(uint8_t pos,uint8_t city,uint8_t key)
{
    uint8_t x=city ? pos%TOWN_COLS : reach_x(pos);
    uint8_t y=city ? pos/TOWN_COLS : reach_y(pos);
    if (key&UI_UP) {
        if (y) --y;
    } else if (key&UI_DOWN) {
        if (y+1u<(city ? TOWN_ROWS : ATLAS_ROWS)) ++y;
    } else if (key&UI_LEFT) {
        if (x) --x;
    } else if ((key&UI_RIGHT) && x+1u<(city ? TOWN_COLS : ATLAS_COLS)) ++x;
    return city ? y*TOWN_COLS+x : reach_cell(x,y);
}

static void draw_lots(void)
{
    uint16_t time=R.seed;
#ifdef MINE_BANKED_ROM
    time^=sys_time^((uint16_t)DIV_REG<<8);
#endif
    U.draft=(uint16_t)(time*25173u+13849u);
    U.ref=0;
}

static void survey_key(uint8_t key)
{
    uint8_t shift=(3u-(U.ref&3u))*4u;
    uint16_t mask=(uint16_t)15u<<shift;
    if (key&UI_A) select_item(OP_NEW,2);
    else if (key&UI_B) {
        if (U.depth) back();
        else U.intro^=1u;
    } else if (key&UI_START) draw_lots();
    else if (key&UI_SELECT) { U.draft=MINE_DEFAULT_SEED; U.ref=0; }
    else if (key&UI_LEFT) U.ref=(U.ref+3u)&3u;
    else if (key&UI_RIGHT) U.ref=(U.ref+1u)&3u;
    else {
        uint16_t digit=(U.draft>>shift)+(key&UI_UP ? 1 : 15);
        U.draft=(U.draft&~mask)|((digit&15u)<<shift);
    }
    U.first=1;
    if (U.page==PG_ORIGIN) page_beep(0);
}

#ifdef MINE_HOURS
/* A held B never replays a row on release. Stop at the most recent live
 * map even when the player first opened Core from a different view. */
void menu_back_live(void) MINE_BANKED
{
    uint8_t live=MN.live,place=MN.place,lens=MN.lens;
    if (MN.intended) { U.page=PG_NONE; return; }
    if (!R.ready || R.ending || R.route || U.page==PG_ORIGIN) { back(); return; }
    menu_remember();
    if (live==PG_WORLD || live==PG_TOWN) {
        root(live,0);
        U.overlay=lens;
        if (live==PG_TOWN) U.city=place;
        else R.focus=place;
        U.anchor=NONE;
    } else if (R.where<PITS && R.site[R.where].owned && R.active==R.where) {
        if (!U.flags) ui_find_lift();
        ui_live_return();
        U.depth=0;
        campaign_detail(R.where);
    } else if (R.where==CITY) root(PG_TOWN,0);
    else {
        R.focus=R.home;
        root(PG_WORLD,0);
    }
    U.first=1;
    U.ready=0;
}

static uint8_t common_button(uint8_t key)
{
    if (key!=UI_SELECT && key!=UI_START) return 0;
    if (MN.intended && MN.intended<OPENING_CORE) {
        if (key==UI_START) {
            if (MN.intended==2u) R.tutor[0]=0;
            U.page=PG_NONE;
        }
        else { root(PG_CODEX,0); U.first=1; }
        return 1;
    }
    if (MN.intended!=OPENING_CORE && (!R.ready || R.ending || R.route || U.page==PG_ORIGIN)) return 0;
    uint8_t target=key==UI_SELECT ? PG_DESK : PG_GUIDE;
    if (U.page==target) {
        if (U.tab) {
            U.tab=U.leaf=U.cursor=MN.offset=MN.details=0;
            MN.turn=1;
        } else back();
    } else {
        /* A temporary hub keeps the current screen, even an unsigned
         * quote. Multiple visits never create a ring of Core pages. */
        for (uint8_t i=0;i<U.depth;++i)
            if (U.back[i].page==target && i) { menu_forget(i); break; }
        push(target,0);
    }
    U.first=1;
    page_beep(1);
    return 1;
}

static uint8_t reader_button(uint8_t key)
{
    if (U.page!=PG_LESSON && U.page!=PG_CODEX && (U.page!=PG_MANUAL || U.ref==HI_INDEX)) return 0;
    if (key&UI_B) {
        back();
        page_beep(2);
    } else if (key==UI_A && U.choices) {
        uint8_t n=U.cursor;
        uint8_t page=MN.paint==MENU_LIBRARY ? PG_CODEX : U.opcode[n];
        if (page==PG_MANUAL || page==PG_CODEX) push(page,U.param[n]);
        page_beep(1);
    } else if (key==UI_UP || key==UI_DOWN) {
        if (!hours_scroll_key(key)) return 1;
        page_beep(0);
        return 1;
    } else return 1;
    U.first=1;
    return 1;
}
#endif

void page_key(uint8_t key) MINE_BANKED
{
    uint8_t map=U.page==PG_WORLD || U.page==PG_TOWN || U.page==PG_RECIPES;
    U.ready=0;
#ifdef MINE_HOURS
    if (common_button(key) || reader_button(key)) return;
    if (hours_closing_open()) {
        if (key==UI_A || key==UI_B) {
            root(PG_END,0);
            U.first=1;
            page_beep(2);
        }
        return;
    }
    if ((key&UI_A) && (U.page==PG_ORIGIN || U.page==PG_RESTART || U.page==PG_RESTORE || U.page==PG_CONFIRM || U.page==PG_RIDE ||
                      (U.page==PG_LINK && !U.tab))) {
        if (key&UI_B) key=UI_B;
        else if (key!=UI_A) return;
    }
#endif
    if (U.page==PG_ORIGIN) { survey_key(key); return; }
#ifdef MINE_HOURS
    if ((MN.paint==MENU_LIST || MN.paint==MENU_FORM || MN.details) && menu_read_key(key)) return;
#endif
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    if (U.page==PG_CLAUSE) {
        if (key&(UI_B|UI_LEFT) || key==UI_A) {
            uint8_t terms=U.ref&T_ALL;
            back();
            U.mark=terms;
            U.first=1;
            page_beep(2);
        }
        return;
    }
    if (U.page==PG_TERMS) {
        /* Never let the House or the journal bypass an unsigned import.
         * Require a fresh A press, even when the pad repeats a direction. */
        if (key&UI_B) {
            if (U.ref==TERMS_IMPORT) U.mark=U.cursor=0;
            else back();
            page_beep(2);
        } else if (U.cursor && U.cursor<=5u &&
                  (key==UI_RIGHT || (key==UI_A && U.ref==TERMS_BOOK))) {
            /* Clause number and the as yet unsigned terms fit in one
             * reference. No permanent state changes while reading. */
            uint8_t terms=U.ref==TERMS_BOOK ? R.trial_rules : U.mark;
            push(PG_CLAUSE,(U.cursor<<5)|terms);
            page_beep(1);
        } else if (key==UI_A && U.choices) {
            page_beep(1);
            select_item(U.opcode[U.cursor],U.param[U.cursor]);
        } else if (!(key&0xf0u) && U.choices) {
            if (key&(UI_DOWN|UI_RIGHT)) U.cursor=(U.cursor+1u)%U.choices;
            else U.cursor=U.cursor ? U.cursor-1u : U.choices-1u;
            page_beep(0);
        } else return;
        U.first=1;
        return;
    }
#endif
#ifdef MINE_HOURS
    if (U.page==PG_GOOD && (U.mark || (U.cursor<U.choices &&
            (U.opcode[U.cursor]==OP_ACTION+ACT_BUY_GOOD ||
             U.opcode[U.cursor]==OP_ACTION+ACT_SELL_GOOD)))) {
#else
    if (U.page==PG_GOOD && (U.mark || U.cursor<2u)) {
#endif
        /* Signing is always its own press, including on a D-pad repeat. */
        if ((key&UI_A) && key!=UI_A && !(key&UI_B)) return;
#ifdef MINE_HOURS
        if (U.mark || key==UI_A) {
#else
        if (U.mark || key==UI_A || key==UI_LEFT || key==UI_RIGHT) {
#endif
#ifdef MINE_HOURS
            uint8_t prior=U.mark;
#endif
            exchange_key(key);
#ifdef MINE_HOURS
            if (prior && !(prior&128u) && (U.mark&128u)) menu_stop();
            /* Show the settled lot before handing over to the reckoning. */
            if (!U.mark && R.ending) {
                root(PG_END,0);
                U.first=1;
            } else if (!U.mark && R.crisis && !U.wake) {
                U.wake=1;
                push(PG_WOKE,0);
                U.first=1;
            }
#endif
            return;
        }
    }
    if (U.page==PG_WARD && U.mark) {
        U.mark=0;
        U.first=1;
    }
    if ((U.page==PG_WORLD || U.page==PG_TRACE || U.page==PG_TOWN) &&
        (key&(UI_A|UI_B))==(UI_A|UI_B)) {
        U.overlay^=1u;
        U.first=3;
        page_beep(1);
        return;
    }
    if (U.page==PG_TRACE) {
        if (key&UI_B) {
            R.focus=U.arg;
            U.anchor=NONE;
            U.overlay=0;
            back();
            U.first=1;
            page_beep(2);
        } else if (U.draft>1u && (key&(UI_A|UI_DOWN|UI_RIGHT|UI_UP|UI_LEFT))) {
            if (key&(UI_UP|UI_LEFT)) U.mark=U.mark ? U.mark-1u : U.draft-1u;
            else U.mark=U.mark+1u<U.draft ? U.mark+1u : 0;
            U.first=3;
            page_beep(0);
        }
        return;
    }
    if (key&0xf0u) {
        if ((key&UI_B) || !(key&UI_A) || !U.choices || U.opcode[U.cursor]!=OP_SOUND)
            page_beep(key&UI_B ? 2u : 1u);
        if ((key&UI_B) && U.page==PG_WORLD && U.anchor<STATIONS) {
            U.anchor=NONE;
            U.first=3;
            return;
        }
        if (key&UI_B) back();
        else if (key&UI_A) {
            if (map) select_map();
            else if (U.choices) select_item(U.opcode[U.cursor],U.param[U.cursor]);
        } else if (R.ready && !R.ending && !R.route && U.page!=PG_CONFIRM
#ifdef MINE_HOURS
                   && U.page!=PG_RESTORE
#endif
                   ) {
            /* A receipt is ephemeral. A later order can change all three
             * result fields, so never leave one on the return stack. */
            if (U.page==PG_NEWS || U.page==PG_FREIGHT) back();
            if (key&UI_START) {
                if (U.page==PG_GUIDE) back();
                else push(PG_GUIDE,0);
            } else if (desk_is_open()) back();
            else push(PG_DESK,0);
        }
        U.first=1;
    } else if (map) {
        if (U.page==PG_WORLD) R.focus=steer(R.focus,0,key);
        else if (U.page==PG_RECIPES) U.ref=flow_key(key);
        else U.city=steer(U.city,1,key);
        U.first=2;
        page_beep(0);
    }
#ifdef MINE_HOURS
    else if (hours_scroll_key(key)) page_beep(0);
#else
    else if (U.leaves>1 && (key&(UI_LEFT|UI_RIGHT))) {
        if (key&UI_LEFT) U.leaf=U.leaf ? U.leaf-1u : U.leaves-1u;
        else U.leaf=U.leaf+1u<U.leaves ? U.leaf+1u : 0;
        U.mark=U.cursor=0;
        U.first=1;
        page_beep(0);
    } else if (U.choices) {
        if (key&(UI_DOWN|UI_RIGHT)) U.cursor=(U.cursor+1u)%U.choices;
        else U.cursor=U.cursor ? U.cursor-1u : U.choices-1u;
        page_beep(0);
    }
#endif
}

void campaign_play(void) MINE_BANKED
{
#if !defined(MINE_HOURS) || !defined(MINE_BANKED_ROM)
    uint8_t previous=hal_pad(),repeat=14;
#endif
    memset(&U,0,sizeof U);
    U.city=street_address(4);
    U.anchor=NONE;
    U.wake=R.crisis;
    draw_lots();
#ifdef MINE_HOURS
    menu_attach();
    uint8_t ref=0, excursion=hours_field_route(&ref);
#endif
    if (!R.ready) root(campaign_slot() ? PG_RESUME : PG_ORIGIN,0);
    else if (R.ending) root(PG_END,0);
    else if (R.shown==2) { R.shown=1; root(PG_WOKE,0); }
#ifdef MINE_HOURS
    else if (excursion!=PG_NONE && R.where<PITS && R.site[R.where].owned) {
        root(excursion,ref);
        U.flags=R.where+1u;
        MN.live=PG_MINE;
        MN.place=R.where;
    }
#endif
    else if (!R.shown
#ifdef MINE_HOURS
             && R.where<PITS && R.active==R.where
#endif
        ) { R.shown=1; root(PG_INTRO,0); }
    else here();
    if (house.return_page==H_CAMPAIGN && !R.ending) {
        house.return_page=H_FIELD;
#ifdef MINE_HOURS
        if (!U.flags)
#endif
        push(PG_GUIDE,0);
    }
    U.first=1;
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    menu_listen();
#endif
    while (house.page==H_CAMPAIGN) {
        if (U.first) {
#ifdef MINE_BANKED_ROM
#ifdef MINE_HOURS
            if (R.tutor[0] && U.first==1u && !MN.restoring &&
                U.page!=PG_DESK && U.page!=PG_CODEX && U.page!=PG_MANUAL && U.page!=PG_LESSON) {
                uint8_t lesson=tutorial_house();
                if (lesson) {
                    push(PG_LESSON,lesson);
                    U.mark=1u;  /* B dismisses this tip into the chosen page. */
                }
            }
#else
            if (R.tutor[0] && U.first==1u && tutorial_house()) {
                previous=hal_pad();
                repeat=16;
            }
#endif
#endif
            page_build();
            page_render(U.first==2);
            U.first=0;
#ifdef MINE_HOURS
            MN.restoring=0;
#endif
        } else if (!U.ready) page_point();
        U.ready=1;
        hal_vsync();
        page_motion();
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        menu_poll();
#else
        uint8_t pad=hal_pad();
#ifdef MINE_BANKED_ROM
        if ((U.page==PG_WORLD || U.page==PG_TRACE || U.page==PG_TOWN) && (pad&LENS_KEYS))
            pad=lens_buttons(pad,previous);
#endif
        uint8_t pressed=pad&(uint8_t)~previous;
        if ((pad&15u)!=(previous&15u)) repeat=16;
        else if ((pad&15u) && !--repeat) { pressed|=pad&15u; repeat=6; }
        previous=pad;
        if (pressed) {
#ifdef MINE_HOURS
            page_key(pressed);
#else
            uint8_t reading_now=U.page==PG_GUIDE && (pressed&UI_A) && U.opcode[U.cursor]==OP_CODEX;
            page_key(pressed);
            if (reading_now) { previous=hal_pad(); repeat=16; }
#endif
        }
#endif
    }
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    menu_silence();
#endif
    U.ready=0;
    U.page=PG_NONE;
}
