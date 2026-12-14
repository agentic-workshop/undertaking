#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "face.h"
#include "ui.h"

#ifndef TRIAL_CHAPEL_CAP
#define TRIAL_CHAPEL_CAP TRIAL_CHAPEL_MAX
#endif

void ui_init(void) {}
void page_beep(uint8_t n) {(void)n;}
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) {(void)n;}
void hal_vsync(void) {}
uint8_t hal_pad(void) {return 0;}

static void start(uint8_t rules)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    campaign_open();
    memset(&U,0,sizeof U);
    R.trial_rules=rules;
    assert(!R.trial_chapel);
}

static void travel(uint8_t to)
{
    assert(campaign_act(ACT_TRAVEL,R.posts[to])==OKAY);
    assert(R.where==to && R.home==R.posts[to]);
}

static void at_chapel(void)
{
    travel(CHAPEL);
    U.page=PG_CHAPEL;
    U.depth=0;
    U.wake=R.crisis;
}

static void wake(uint8_t clock)
{
    R.crisis=U.wake=1;
    R.clock=clock;
}

static void at_most(uint8_t clock)
{
    while (R.clock>clock) assert(campaign_act(ACT_WAIT,1)==OKAY);
}

static uint8_t cap(uint8_t price)
{
    return price>TRIAL_CHAPEL_CAP ? TRIAL_CHAPEL_CAP : price;
}

static void choose(uint8_t op)
{
    page_build();
    for (uint8_t i=0;i<U.choices;++i) {
        if (U.opcode[i]!=op) continue;
        U.cursor=i;
        page_key(UI_A);
        return;
    }
    fprintf(stderr,"missing option %u on page %u\n",op,U.page);
    assert(0);
}

static void quote(uint8_t price, uint8_t next)
{
    char expect[40];
    assert(U.page==PG_CHAPEL);
    page_build();
    assert(!U.invalid);
    snprintf(expect,sizeof expect,"%u Tonic for 5 shifts",price);
    assert(!strcmp(U.line[14],expect));
    assert(trial_ward_price()==price && trial_next_ward_price()==next);
    snprintf(expect,sizeof expect,R.pact ? "Tonic held %u" : "Oath 1 Tonic   Held %u",R.inventory[TONIC]);
    assert(!strcmp(U.line[13],expect));
    if (R.trial_chapel&TRIAL_OFFERED) {
        snprintf(expect,sizeof expect,"T%u   Next visit %u Tonic",R.clock,next);
        assert(!strcmp(U.line[11],expect));
    }
    for (uint8_t y=10;y<18;++y) {
        unsigned width=U.style[y]==4 ? 14 : 5;
        for (const char *s=U.line[y];*s;++s) width+=advance[*s-32];
        assert(width<=160);
    }
}

static void ward(uint8_t reason,uint8_t charge,uint8_t visit)
{
    uint8_t tonic=R.inventory[TONIC],clock=R.clock,index=R.index;
    uint16_t turn=R.turn,rng=R.rng;
    choose(OP_ACTION+ACT_WARD);
    if (reason==OKAY) assert(U.page==PG_CHAPEL);
    else {
        assert(U.page==PG_BAD && U.result==reason);
        page_key(UI_B);
        assert(U.page==PG_CHAPEL);
    }
    assert(R.inventory[TONIC]==tonic-charge && R.trial_chapel==visit);
    assert(R.clock==clock+(reason==OKAY ? 5 : 0));
    assert(R.turn==turn && R.rng==rng && R.index==index);
}

static void visits(void)
{
    start(T_CHAPEL);
    assert(campaign_act(ACT_WARD,0)==NOT_READY);
    at_chapel();
    assert(campaign_act(ACT_WARD,0)==NOT_READY);
    wake(29);
    quote(1,1);
    ward(NOT_READY,0,0);
    at_most(28);
    ward(NEED_GOODS,0,0);
    choose(OP_TOWN);
    assert(U.page==PG_RIDE);
    page_key(UI_B);
    assert(U.page==PG_CHAPEL && !R.trial_chapel);
    travel(CITY);
    at_chapel();
    assert(!R.trial_chapel);

    R.inventory[TONIC]=1;
    ward(OKAY,1,TRIAL_OFFERED|1);
    quote(1,cap(2));
    assert(campaign_act(ACT_TRAVEL,ATLAS_SIZE)==BAD_SITE);
    travel(CHAPEL);
    assert(R.trial_chapel==(TRIAL_OFFERED|1));
    at_most(28);
    ward(NEED_GOODS,0,TRIAL_OFFERED|1);
    R.inventory[TONIC]=99;
    quote(1,cap(2));
    ward(OKAY,1,TRIAL_OFFERED|1);
    assert(R.clock==33);
    ward(NOT_READY,0,TRIAL_OFFERED|1);

    assert(campaign_save()==OKAY);
    choose(OP_TOWN);
    choose(OP_ACTION+ACT_TRAVEL);
    assert(R.where==CITY && R.trial_chapel==1);
    campaign_files();
    assert(campaign_restore()==OKAY);
    assert(R.where==CHAPEL && R.trial_chapel==(TRIAL_OFFERED|1) && R.clock==33);
    assert(R.inventory[TONIC]==98);

    travel(CITY);
    assert(campaign_save()==OKAY);
    at_chapel();
    assert(campaign_restore()==OKAY);
    assert(R.where==CITY && R.trial_chapel==1);
    at_chapel();
    at_most(28);
    quote(cap(2),cap(2));
    R.inventory[TONIC]=cap(2)-1u;
    ward(NEED_GOODS,0,1);
    travel(CITY);
    at_chapel();
    at_most(28);
    quote(cap(2),cap(2));
    R.inventory[TONIC]=cap(2);
    ward(OKAY,cap(2),TRIAL_OFFERED|2);

    R.inventory[TONIC]=99;
    for (uint8_t i=0;i<5u;++i) {
        travel(CITY);
        at_chapel();
        at_most(28);
        quote(cap(3),cap(3));
        ward(OKAY,cap(3),TRIAL_OFFERED|TRIAL_CHAPEL_MAX);
    }
}

static void pledge(void)
{
    start(T_CHAPEL);
    at_chapel();
    wake(28);
    R.inventory[TONIC]=1;
    ward(OKAY,1,TRIAL_OFFERED|1);
    travel(CITY);
    at_chapel();
    wake(29);
    choose(PG_OATH);
    choose(OP_REVIEW+ACT_PACT);
    assert(U.page==PG_CONFIRM);
    choose(OP_BACK);
    assert(U.page==PG_OATH && !R.pact && R.trial_chapel==1);
    choose(OP_REVIEW+ACT_PACT);
    choose(OP_ACCEPT);
    assert(U.page==PG_BAD && U.result==NEED_GOODS);
    page_key(UI_B);
    assert(U.page==PG_OATH && !R.pact && R.trial_chapel==1);
    R.inventory[TONIC]=3;
    uint16_t turn=R.turn,rng=R.rng;
    choose(OP_REVIEW+ACT_PACT);
    choose(OP_ACCEPT);
    assert(U.page==PG_NEWS && R.pact && R.inventory[TONIC]==2);
    assert(R.clock==29 && R.turn==turn && R.rng==rng && R.trial_chapel==1);
    assert(campaign_act(ACT_PACT,R.patron)==ALREADY);
    assert(R.inventory[TONIC]==2);
    page_key(UI_B);
    page_key(UI_B);
    at_most(28);
    quote(2,2);
    ward(OKAY,2,TRIAL_OFFERED|2);
}

static void conclusions(void)
{
    for (uint8_t route=SEALED;route<=ASCENDED;++route) {
        start(T_CHAPEL);
        at_chapel();
        wake(28);
        memset(R.inventory,5,sizeof R.inventory);
        ward(OKAY,1,TRIAL_OFFERED|1);
        if (route==USURPED)
            assert(campaign_act(ACT_PACT,(R.sleeper+1u)%SPIRITS)==OKAY);
        travel(PEAK);
        R.victory=1;
        if (route!=USURPED) assert(campaign_act(ACT_RITE,USURPED)==NEED_PACT);
        assert(campaign_act(ACT_RITE,route)==OKAY);
        for (uint8_t i=0;i<3u;++i) assert(campaign_act(ACT_ADVANCE,0)==OKAY);
        assert(R.ending==route);
        U.page=PG_END;
        page_build();
        assert(!U.invalid && U.art==I_SEALED+route-1u);
    }

    start(T_CHAPEL);
    at_chapel();
    wake(1);
    R.inventory[TONIC]=2;
    ward(OKAY,1,TRIAL_OFFERED|1);
    assert(R.clock==6 && !R.ending);
    assert(campaign_act(ACT_WAIT,3)==OKAY);
    assert(campaign_act(ACT_WAIT,3)==OKAY);
    assert(!R.clock && R.ending==DEVOURED);
    assert(campaign_act(ACT_WARD,0)==CLOSED && R.inventory[TONIC]==1);
}

static void control(void)
{
    start(0);
    at_chapel();
    wake(28);
    R.inventory[TONIC]=2;
    page_build();
    assert(!strcmp(U.line[14],"1 Tonic for 5 shifts   T28"));
    ward(OKAY,1,0);
    travel(CITY);
    at_chapel();
    at_most(28);
    ward(OKAY,1,0);
}

int main(void)
{
    visits();
    pledge();
    conclusions();
    control();
    printf("PASS Chapel cap %u, paid visits, clock and stock, quotes and controls, journal, pact and four endings\n",
           TRIAL_CHAPEL_CAP);
    return 0;
}
