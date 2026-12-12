/* Controlled examples for the public entries. Link with campaign.mk's C_HOST. */
#include "album.h"
#include <assert.h>
#include <stdio.h>

Album album;

static void begin(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    campaign_open();
    R.cash=400;
}

static void survey(uint16_t seed)
{
    begin(seed);
    assert(R.street[4]==4);
    if (seed==0x51a7) {
        assert(R.posts[0]==23 && R.posts[CITY]==17 && R.posts[CHAPEL]==30 && R.street[0]==0);
    } else {
        assert(R.posts[0]==12 && R.posts[CITY]==18 && R.posts[CHAPEL]==4 && R.street[0]==8);
    }
    unsigned wild=0;
    for (unsigned i=0;i<HEXES;++i) wild+=campaign_at(i)==NONE;
    assert(wild==27);
    for (unsigned i=0;i<PLACES;++i) assert(campaign_at(R.posts[i])==i);
    printf("%04X   pit %u   city %u   chapel %u   corner %u\n",seed,
           R.posts[0],R.posts[CITY],R.posts[CHAPEL],R.street[0]);
}

static void incident(unsigned on_duty,unsigned till)
{
    begin(0x51a7);
    assert(campaign_act(ACT_HIRE,0)==OKAY && R.cash==392);
    assert(campaign_act(ACT_ASSIGN,1)==OKAY && campaign_grade(HOME_PIT)==4);
    if (!on_duty) assert(campaign_act(ACT_ASSIGN,0)==OKAY && campaign_grade(HOME_PIT)==0);
    mine_sim.cash=till;
    R.rng=6; /* The same severity-four emergency in each run. */
    R.site[0].timer=1;
    campaign_incident(HOME_PIT);
    campaign_report(HOME_PIT,1);
    Ledger *l=&R.site[0].known;
    printf("%s   till %u to %u   severity %u   %s\n",on_duty ? "Inez" : "Vacant",
           till,l->till,l->strength,l->fault ? "stopped" : "resolved");
    assert(l->strength==4 && l->charge==11 && R.cash==392);
    if (on_duty && till>=17) {
        assert(!l->fault && l->incident==EV_FIX && l->till==6 && R.officer[0].victories==1);
    } else {
        assert(l->fault && l->incident==EV_ESCALATE && l->till==till && !R.officer[0].victories);
    }
}

static void statement(void)
{
    begin(0x51a7);
    /* Isolate the dividend. Leave the home lift out of service and
     * begin near the dates in the example. All ore is seed-generated. */
    mine_sim.lift.hp=0;
    R.site[0].fault=BELT;
    R.turn=27-campaign_turns(R.home,R.posts[DEEP_PIT]);
    assert(campaign_act(ACT_TRAVEL,R.posts[DEEP_PIT])==OKAY);
    assert(campaign_act(ACT_BUY,DEEP_PIT)==OKAY);
    assert(campaign_act(ACT_LOCAL_BUILD,DEEP_PIT)==OKAY);
    Holding *h=&R.site[DEEP_PIT];
    assert(R.name[DEEP_PIT]==9 && h->product==SALT && campaign_yield(DEEP_PIT)==2);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.turn==30 && h->known.stock==80);
    assert(campaign_act(ACT_TRAVEL,R.posts[RED_PIT])==OKAY);
    assert(R.turn==32 && campaign_delay(DEEP_PIT)==3);
    unsigned cash=0,salt=0;
    for (unsigned i=33;i<=36;++i) {
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        Ledger *l=&h->known;
        printf("Now %u   report %u   ore %u   next %u   cash %u   salt %u\n",
               R.turn,l->tick,l->stock,h->due,R.cash,R.inventory[SALT]);
        if (i==33) { cash=R.cash; salt=R.inventory[SALT]; }
        assert(R.cash==cash+(i==36 ? 26 : 0));
        assert(R.inventory[SALT]==salt+(i==36 ? 2 : 0));
        assert(h->due==(i<36 ? 36-i : 3));
        assert(R.turn==i && l->tick==(i<36 ? 32 : 33));
        assert(l->units==6 && l->gross==30 && l->cost==4 && l->till==28 && l->cargo==2);
        assert(l->stock==(i<36 ? 68 : 62));
    }
}

int main(void)
{
    survey(0x51a7);
    survey(0xcafe);
    incident(1,17);
    incident(0,17);
    incident(1,16);
    statement();
}
