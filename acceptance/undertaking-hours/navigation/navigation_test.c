#include <assert.h>
#include <stdio.h>
#include "type.h"
#include "reach.h"
#include "hours/field.h"

static unsigned starts, quotes, receipts;
static uint8_t pad_step, excursion_draws;
static const uint8_t excursion_pad[]={0,UI_SELECT,0,UI_B,0,UI_B};

/* Test substitutes for the unavailable LCD and the feature-owned cards.
 * Page construction, handling, railway pages and Exchange are real. */
void ui_init(void) { ++starts; }
void page_beep(uint8_t sound) { (void)sound; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t partial)
{
    (void)partial;
    if (!pad_step) return;
    assert(U.page==(excursion_draws==1u ? PG_DESK : PG_MANUAL));
    ++excursion_draws;
}
void hal_vsync(void) {}
uint8_t hal_pad(void)
{
    assert(pad_step<sizeof excursion_pad);
    return excursion_pad[pad_step++];
}

const char *hours_person(uint8_t seat)
{
    static char name[16];
    hours_name(seat-1u,name);
    return name;
}

uint8_t hours_tabs(uint8_t page,uint8_t ref)
{
    (void)ref;
    return page==PG_CANDIDATES ? 2u : 1u;
}

uint8_t hours_chunks(uint8_t page,uint8_t ref,uint8_t tab)
{
    (void)ref;
    return page==PG_CANDIDATES && tab ? 3u : 1u;
}

void hours_caption(uint8_t y,uint8_t tag)
{
    assert(tag==PG_CANDIDATES);
    row(y,U.tab ? "Intake  [Registry]" : "[Intake]  Registry");
}

void hours_page(void)
{
    if (U.page==PG_CANDIDATES) {
        headline(1,"Applicant register");
        if (U.leaf!=1u) {
            option(4,PG_MANUAL,9,"[i] Read the register");
            review(5,ACT_RECRUIT,42,"Review the bond");
        }
    } else if (U.page==PG_MANUAL) {
        headline(0,"Terms");
        option(9,PG_MANUAL,U.ref+1u,"[i] Continue reading");
    } else {
        assert(U.page==PG_DESK);
        headline(0,"Desk fixture");
    }
}

void hours_review(uint8_t code,uint8_t arg)
{
    ++quotes;
    assert(code==ACT_RECRUIT && arg==42);
    option(15,OP_BACK,0,"Leave unsigned");
    option(16,OP_ACCEPT,0,"Sign");
}

void hours_receipt(uint8_t code,uint8_t arg)
{
    assert(code==ACT_RECRUIT && arg==42);
    ++receipts;
}

static void card(uint8_t page,uint8_t ref)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
    U.anchor=NONE;
    page_build();
}

static void tap(uint8_t key)
{
    page_key(key);
    page_build();
    assert(U.choices<=12u && U.cursor<(U.choices ? U.choices : 1u));
    assert(!U.invalid);
}

static void position(uint8_t page,uint8_t tab,uint8_t leaf,uint8_t cursor)
{
    assert(U.page==page && U.tab==tab && U.leaf==leaf && U.cursor==cursor);
}

static void rail_and_letters(void)
{
    card(PG_LINES,CITY);
    assert(U.tabs==2 && U.style[5]==7 && !U.bar);
    tap(UI_RIGHT);
    position(PG_LINES,1,0,0);
    assert(U.leaves==3 && U.bar && U.marker>U.scroll);
    uint8_t top=U.scroll;
    for (uint8_t i=0;i<7u;++i) tap(UI_DOWN);
    position(PG_LINES,1,1,0);
    assert(U.scroll>top);
    tap(UI_UP);
    position(PG_LINES,1,0,6);
    tap(UI_DOWN);
    tap(UI_DOWN);
    uint8_t pair=U.param[U.cursor];
    tap(UI_A);
    assert(U.page==PG_LINK && U.ref==pair);
    tap(UI_RIGHT);
    position(PG_LINK,1,0,0);
    tap(UI_B);
    position(PG_LINES,1,1,1);
    assert(U.ref==CITY && U.param[U.cursor]==pair && U.bar);
    tap(UI_LEFT);
    position(PG_LINES,0,0,0);
    assert(!U.bar && !U.marker);

    for (uint8_t i=0;i<6u;++i) campaign_record(EV_LEASE,i,0);
    card(PG_LETTERS,0);
    assert(U.tabs==1 && U.leaves==2 && U.bar);
    tap(UI_RIGHT);
    position(PG_LETTERS,0,0,0);
    for (uint8_t i=0;i<5u;++i) tap(UI_DOWN);
    position(PG_LETTERS,0,1,0);
    assert(U.marker==136u);
}

static void expanded_cards(void)
{
    card(PG_CANDIDATES,0);
    tap(UI_RIGHT);
    assert(U.bar && U.tabs==2 && !strcmp(U.line[0],"Intake  [Registry]"));
    tap(UI_DOWN);
    tap(UI_DOWN);
    position(PG_CANDIDATES,1,1,0);
    assert(!U.choices);
    tap(UI_UP);
    position(PG_CANDIDATES,1,0,1);
    tap(UI_DOWN);
    tap(UI_DOWN);
    position(PG_CANDIDATES,1,2,0);
    Realm before=R;
    tap(UI_A);
    assert(U.page==PG_MANUAL && U.ref==9 && !U.bar);
    tap(UI_B);
    position(PG_CANDIDATES,1,2,0);
    tap(UI_SELECT);
    assert(U.page==PG_DESK);
    tap(UI_B);
    position(PG_CANDIDATES,1,2,0);
    tap(UI_DOWN);
    tap(UI_A);
    position(PG_CONFIRM,0,0,0);
    tap(UI_DOWN);
    tap(UI_A|UI_DOWN);
    position(PG_CONFIRM,0,0,1);
    tap(UI_B);
    position(PG_CANDIDATES,1,2,1);
    assert(!memcmp(&before,&R,sizeof R) && quotes);

    card(PG_MANUAL,0);
    for (uint8_t i=0;i<20u;++i) tap(UI_A);
    assert(U.depth==12u && U.ref==20u);
    for (uint8_t i=0;i<12u;++i) {
        tap(UI_B);
        assert(U.ref==19u-i);
    }
    assert(!U.depth);

    U.page=PG_NEWS;
    U.ref=ACT_RECRUIT;
    U.arg=42;
    page_build();
    assert(receipts==1u);
}

static void local_controls(void)
{
    R.focus=reach_cell(7,6);
    card(PG_WORLD,0);
    tap(UI_RIGHT);
    assert(U.page==PG_WORLD && R.focus==reach_cell(8,6));
    tap(UI_UP);
    assert(R.focus==reach_cell(8,5));

    R.where=CITY;
    R.cash=200;
    card(PG_GOOD,CINDER);
    Realm before=R;
    tap(UI_LEFT);
    assert(U.page==PG_GOOD && !U.mark && !U.cursor);
    tap(UI_RIGHT);
    assert(U.page==PG_GOOD && !U.mark && !U.cursor);
    tap(UI_A);
    assert(U.page==PG_GOOD && U.mark==1u);
    tap(UI_UP);
    assert(U.mark>1u);
    tap(UI_B);
    assert(U.page==PG_GOOD && !U.mark && !U.cursor && !memcmp(&before,&R,sizeof R));

    card(PG_ORIGIN,0);
    assert(!strcmp(U.line[16],"Sign the deed"));
    tap(UI_SELECT);
    tap(UI_RIGHT);
    assert(U.ref==1u && U.draft==0x51a7u);
    tap(UI_A);
    assert(mine_sim.seed==0x51a7u && starts==1);
}

static void field_excursion(void)
{
    R.where=R.active=HOME_PIT;
    house.page=H_FIELD;
    house.condition=WORKING;
    assert(hours_field_open(FIELD_ORDER_COST));
    campaign_play();
    assert(pad_step==sizeof excursion_pad && excursion_draws==3);
    assert(house.page==H_FIELD && R.where==HOME_PIT && R.looking);
    assert(house.return_page==H_FIELD);
}

int main(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    campaign_open();
    assert(sizeof(Album)<=1280u);
    rail_and_letters();
    expanded_cards();
    local_controls();
    field_excursion();
    puts("Hours navigation: tabs, reading, back trail, reviews, maps, lots, deed and field return passed");
}
