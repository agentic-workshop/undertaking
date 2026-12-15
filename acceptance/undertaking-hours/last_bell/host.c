#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "rail.h"
#include "streets.h"
#include "tenders.h"
#include <assert.h>
#include <stdio.h>
#include "face.h"

static struct { uint8_t line[320],invalid; } video;
#define v video
#include "letterpress.h"

/* This harness links the actual campaign and receipt builders. The
 * LCD and unvisited expanded books have no role in this host check. */
void ui_init(void) {}
void page_beep(uint8_t sound) { (void)sound; }

const char *hours_person(uint8_t seat)
{
    static char name[16];
    hours_name(seat-1u,name);
    return name;
}
uint8_t hours_tabs(uint8_t page,uint8_t ref) { (void)page; (void)ref; return 1; }
uint8_t hours_chunks(uint8_t page,uint8_t ref,uint8_t tab)
{
    (void)page; (void)ref; (void)tab; return 1;
}
void hours_caption(uint8_t y,uint8_t tag) { (void)y; (void)tag; assert(0); }
void hours_page(void) { assert(0); }
void hours_review(uint8_t code,uint8_t arg) { (void)code; (void)arg; assert(0); }
void hours_receipt(uint8_t code,uint8_t arg) { (void)code; (void)arg; assert(0); }

static void card(uint8_t page,uint8_t ref)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
    U.anchor=NONE;
    page_build();
    assert(!U.invalid);
}

static void tap(uint8_t button)
{
    page_key(button);
    page_build();
    assert(!U.invalid && U.choices<=12);
}

static void city(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=800;
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    mine_sim.lift.hp=0;
    R.site[HOME_PIT].fault=RUIN;
    R.site[HOME_PIT].due=0;
    R.site[HOME_PIT].bag=R.site[HOME_PIT].remitted=0;
}

static void choose(uint8_t op)
{
    for (uint8_t i=0;i<U.choices;++i) {
        if (U.opcode[i]!=op) continue;
        U.cursor=i;
        tap(UI_A);
        return;
    }
    fprintf(stderr,"Control %u absent on page %u (%u)\n",op,U.page,U.ref);
    assert(0);
}

static void last_position(uint16_t funds,uint16_t at_signature,uint16_t final_cash,uint8_t quarter)
{
    assert(U.page==PG_NEWS && U.mark && !U.depth && !U.choices);
    assert(R.ending==DEVOURED && R.turn==6 && !R.clock && HRS.quarter==quarter);
    assert(U.open_cash==funds && R.cash==final_cash);
    assert(!strcmp(U.line[5],"THE LAST SIGNATURE"));
    for (uint8_t i=0;i<18;++i) {
        assert(measure(U.line[i])<=150);
        memset(&video,0,sizeof video);
        print(5,U.line[i],3);
        assert(!video.invalid);
    }
    char exact[40];
    snprintf(exact,sizeof exact,"At signature   $%u",at_signature);
    assert(!strcmp(U.line[13],exact));
    snprintf(exact,sizeof exact,"At last bell   $%u",final_cash);
    assert(!strcmp(U.line[14],exact));
}

static void exercise_lock(uint8_t exit_key)
{
    Realm settled=R;
    uint8_t journal=campaign_slot();
    const uint8_t ignored[]={UI_UP,UI_DOWN,UI_LEFT,UI_RIGHT,UI_SELECT,UI_START,
        UI_A|UI_START,UI_A|UI_DOWN,UI_A|UI_B};
    for (uint8_t i=0;i<sizeof ignored;++i) {
        tap(ignored[i]);
        assert(U.page==PG_NEWS && !U.depth && !memcmp(&settled,&R,sizeof R));
    }
    tap(exit_key);
    assert(U.page==PG_END && !U.depth && !U.mark);
    tap(UI_START);
    tap(UI_SELECT);
    tap(UI_B);
    assert(U.page==PG_END && campaign_slot()==journal && !memcmp(&settled,&R,sizeof R));
    choose(PG_SCORE);
    assert(U.page==PG_SCORE && !memcmp(&settled,&R,sizeof R));
    tap(UI_B);
    assert(U.page==PG_END);
}

static void service(void)
{
    city();
    assert(campaign_act(ACT_BUY,DISTRICT)==OKAY);
    uint8_t cell=street_next(0);
    assert(cell!=NONE && campaign_act(ACT_BLOCK,cell)==OKAY);
    StreetQuote q;
    street_quote(cell,&q);
    assert(q.tile.held && q.good==COIL);
    R.cash=300;
    R.turn=5;
    R.crisis=R.clock=1;
    HRS.quarter=3;
    R.inventory[q.good]=1;
    R.site[HOME_PIT].due=1;
    R.site[HOME_PIT].bag=23;
    card(PG_BLOCK,cell);
    Realm unsigned_order=R;
    choose(OP_REVIEW+ACT_IMPROVE);
    assert(U.page==PG_CONFIRM && strstr(U.line[17],"Last shift!"));
    tap(UI_B);
    assert(U.page==PG_BLOCK && !memcmp(&R,&unsigned_order,sizeof R));
    choose(OP_REVIEW+ACT_IMPROVE);
    choose(OP_ACCEPT);
    last_position(300,294,321,0);
    assert(!strcmp(U.line[7],"Paid   $6") && strstr(U.line[9],"Coil"));
    exercise_lock(UI_A);
}

static void invoice(void)
{
    city();
    R.turn=4;
    Tender quote;
    tender_quote(0,0,&quote);
    assert(campaign_act(ACT_CONNECT,rail_pair(CITY,quote.station))==OKAY);
    R.cash=300;
    R.crisis=R.clock=1;
    HRS.quarter=3;
    R.inventory[GLASS]=1;
    R.site[HOME_PIT].due=1;
    R.site[HOME_PIT].bag=17;
    tender_quote(0,0,&quote);
    card(PG_WAYBILL,(quote.station-PLACES)*WARDS);
    choose(OP_REVIEW+ACT_INVOICE);
    assert(U.page==PG_CONFIRM && strstr(U.line[17],"Last shift!"));
    choose(OP_ACCEPT);
    last_position(300,300u+quote.fee,318u+quote.fee,3);
    assert(!U.line[7][0] && strstr(U.line[8],"Received") && strstr(U.line[9],"Glass"));
    exercise_lock(UI_B);
}

static void summit(void)
{
    for (uint8_t outcome=SEALED;outcome<=DEVOURED;++outcome) {
        city();
        R.where=PEAK;
        R.victory=R.crisis=R.clock=1;
        R.route=outcome==DEVOURED ? SEALED : outcome;
        R.round=2;
        R.strength=outcome==DEVOURED ? 1 : 15;
        R.inventory[SEAL]=1;
        card(PG_CLASH,0);
        U.cursor=outcome==DEVOURED ? 2 : 0;
        tap(UI_A);
        assert(R.ending==outcome && U.page==PG_END && !U.mark);
    }
}

static void ordinary_wait(void)
{
    city();
    R.turn=5;
    R.crisis=R.clock=1;
    HRS.quarter=3;
    card(PG_SHIFT,0);
    choose(OP_ACTION+ACT_WAIT);
    assert(U.page==PG_END && !U.mark && R.ending==DEVOURED);
    assert(R.turn==6 && HRS.quarter==3);
}

int main(void)
{
    service();
    invoice();
    summit();
    ordinary_wait();
    puts("PASS terminal service and invoice cards, controls, funds, both exits, four summit outcomes and ordinary wait");
}
