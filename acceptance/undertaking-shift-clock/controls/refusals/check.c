#include "album.h"
#include "face.h"
#include "hours/hours.h"
#include "hours/standing.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;
extern uint8_t wages_owed;

static void opening(uint8_t location)
{
    sim_init(0x51a7u);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.where=location;
    R.cash=40u;
    HRS.quarter=0;
}

static uint8_t has_choice(uint8_t opcode)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==opcode) return 1;
    return 0;
}

static uint8_t has_text(const char *expected)
{
    for (uint8_t y=0;y<18u;++y)
        if (strstr(U.line[y],expected)) return 1;
    return 0;
}

static void review_order(uint8_t code,uint8_t arg)
{
    const Realm before=R;
    const House note=house;
    const SimState pit=mine_sim;
    memset(&U,0,sizeof U);
    hours_review(code,arg);
    assert(!memcmp(&R,&before,sizeof R));
    assert(!memcmp(&house,&note,sizeof house));
    assert(!memcmp(&mine_sim,&pit,sizeof mine_sim));
    assert(!U.invalid);
    for (uint8_t y=0;y<18u;++y) {
        unsigned width=5;
        for (const unsigned char *p=(const unsigned char *)U.line[y];*p;++p)
            width+=advance[*p-32u];
        if (width>=160u) fprintf(stderr,"Width %u at row %u: %s\n",width,y,U.line[y]);
        assert(width<160u);
    }
}

static void refused(uint8_t code,uint8_t arg,uint8_t reason,const char *caption,uint8_t remedy)
{
    review_order(code,arg);
    assert(!has_choice(OP_ACCEPT));
    assert(has_choice(OP_BACK));
    if (!has_text(caption)) fprintf(stderr,"Missing %s for action %u\n",caption,code);
    assert(has_text(caption));
    assert(has_choice(remedy));
    assert(!U.line[14][0]);
    const Realm before=R;
    const House note=house;
    const SimState pit=mine_sim;
    assert(campaign_act(code,arg)==reason);
    if (memcmp(&R,&before,sizeof R))
        for (unsigned i=0;i<sizeof R;++i)
            if (((const unsigned char *)&R)[i]!=((const unsigned char *)&before)[i])
                fprintf(stderr,"Failed action %u changed Realm byte %u from %u to %u\n",code,i,
                    ((const unsigned char *)&before)[i],((const unsigned char *)&R)[i]);
    assert(!memcmp(&R,&before,sizeof R));
    assert(!memcmp(&house,&note,sizeof house));
    assert(!memcmp(&mine_sim,&pit,sizeof mine_sim));
}

static void signable(uint8_t code,uint8_t arg,uint8_t quarters)
{
    review_order(code,arg);
    assert(has_choice(OP_ACCEPT) && !has_choice(OP_BACK));
    assert(campaign_act(code,arg)==OKAY);
    assert(HRS.quarter==quarters);
}

static void workshops(void)
{
    opening(CITY);
    R.site[DISTRICT].owned=0;
    R.inventory[CINDER]=0;
    R.inventory[SALT]=1;
    R.inventory[GLASS]=0;
    refused(ACT_MAKE,0,NEED_GOODS,"Recipe inputs are missing",PG_MARKET);
    R.inventory[CINDER]=1;
    R.inventory[GLASS]=99;
    refused(ACT_MAKE,0,FULL,"No room for this batch",PG_MARKET);
    R.inventory[GLASS]=98;
    R.cash=3;
    refused(ACT_MAKE,0,SHORT_CASH,"House cash is too low",PG_SHIFT);
    R.cash=4;
    signable(ACT_MAKE,0,2);
    assert(R.inventory[GLASS]==99 && !R.inventory[CINDER] && !R.inventory[SALT] && !R.cash);

    opening(CITY);
    R.research=0;
    refused(ACT_MAKE,3,NEED_TECH,"Need Binding I",PG_TECHNIQUE);
    R.site[DISTRICT+3].fault=RAID;
    R.research=2;
    refused(ACT_MAKE,3,CLOSED,"Restore service",PG_UPKEEP);
    R.site[DISTRICT+3].owned=1;
    R.site[DISTRICT+3].officer=0;
    refused(ACT_AUTOMATE,3,NO_OFFICER,"Appoint a steward first",PG_POST);
    R.site[DISTRICT+3].officer=1;
    HRS.quarter=0;
    signable(ACT_AUTOMATE,3,1);
    assert(R.site[DISTRICT+3].autonomous);
}

static void notes(void)
{
    opening(CITY);
    R.debt=0;
    refused(ACT_SETTLE,0,ALREADY,"No city debt remains",OP_BACK);
    R.debt=41;
    R.creditor=1;
    refused(ACT_SETTLE,0,SHORT_CASH,"House cash is too low",PG_SHIFT);
    R.cash=41;
    signable(ACT_SETTLE,0,1);
    assert(!R.debt && !R.creditor && !R.cash);

    opening(HOME_PIT);
    house.loan=TITHES;
    house.balance=1;
    refused(ACT_RETIRE,0,CLOSED,"Tithes run with the deed",OP_BACK);
    house.loan=REPAIR_NOTE;
    house.balance=41;
    refused(ACT_RETIRE,0,SHORT_CASH,"House cash is too low",PG_SHIFT);
    R.cash=41;
    signable(ACT_RETIRE,0,1);
    assert(!house.balance && !R.cash && house.paid==41);
}

static void audiences(void)
{
    opening(HOME_PIT);
    HRS.standing[0]=50;
    HRS.audience[0]=2;
    refused(ACT_FAVOUR,0,BAD_SITE,"Visit Saint Orra first",OP_ATLAS);
    R.where=CITY;
    refused(ACT_FAVOUR,0,NOT_READY,"Reopens in 2 bells",OP_BACK);
    HRS.audience[0]=0;
    R.inventory[GLASS]=0;
    refused(ACT_FAVOUR,0,NEED_GOODS,"The warehouse lacks the gift",PG_BAG);
    R.inventory[GLASS]=1;
    signable(ACT_FAVOUR,0,1);
    assert(!R.inventory[GLASS] && (HRS.audience[0]&HF_WAIT_MASK)==3u);
    refused(ACT_FAVOUR,0,NOT_READY,"Reopens in 3 bells",OP_BACK);
}

static void repairs_and_patrols(void)
{
    opening(HOME_PIT);
    R.site[HOME_PIT].fault=CLEAR;
    campaign_report(HOME_PIT,1);
    refused(ACT_REPAIR,HOME_PIT,ALREADY,"Service is already running",OP_BACK);
    R.site[HOME_PIT].fault=DRY;
    campaign_report(HOME_PIT,1);
    refused(ACT_REPAIR,HOME_PIT,NO_DRILL,"Open a new working face",OP_BACK);
    R.site[HOME_PIT].fault=STRIKE;
    campaign_report(HOME_PIT,1);
    mine_sim.debt=wages_owed=17;
    R.cash=40;
    refused(ACT_RELIEVE,HOME_PIT,SHORT_CASH,"House cash is too low",PG_SHIFT);
    R.cash=41;
    signable(ACT_RELIEVE,HOME_PIT,1);
    assert(!R.site[HOME_PIT].fault && !mine_sim.debt && !R.cash);

    R.site[HOME_PIT].patrol=1;
    refused(ACT_GUARD,HOME_PIT,ALREADY,"Patrols already in service",OP_BACK);
    R.site[HOME_PIT].patrol=0;
    refused(ACT_GUARD,HOME_PIT,SHORT_CASH,"Insufficient House cash",PG_SHIFT);
    R.cash=12;
    signable(ACT_GUARD,HOME_PIT,2);
    assert(R.site[HOME_PIT].patrol==2 && !R.cash);
    R.site[HOME_PIT].rank=3;
    refused(ACT_UPGRADE,HOME_PIT,FULL,"Highest grade already held",OP_BACK);
}

int main(void)
{
    workshops();
    notes();
    audiences();
    repairs_and_patrols();
    puts("PASS known refusals use the settlement result, preserve state and return a remedy");
    puts("PASS restored eligibility signs at the existing price, with the existing clock cost");
    return 0;
}
