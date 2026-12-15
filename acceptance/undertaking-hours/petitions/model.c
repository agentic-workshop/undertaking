#include "cases.h"
#include "standing.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Run the cartridge case engine against the generated petition bank.
 * The fixture supplies travel arrivals, research and acquisition of heirlooms.
 * The game supplies the title count, cash ledger and faction standing. */
Realm realm;

static const char *const faction[]={
    "Glassworks", "Physic Row", "Engine Hall", "Seal Court",
    "Union", "Bank", "Club", "Chapel"
};

uint8_t rail_count(void) { return 0; }
uint8_t hours_level(uint8_t tech) { return HRS.science[tech]; }
uint8_t hours_relic(uint8_t id) { return (HRS.relic[id>>3]>>(id&7u))&1u; }

uint8_t hours_award(uint8_t id,uint8_t choice)
{
    assert(id>=18 && id<24 && HRS.cases[id]==4u+choice);
    HRS.relic[id>>3]|=1u<<(id&7u);
    return 1;
}

#define OTHER_CYCLE(cycle) \
    void hours_docket_##cycle(uint8_t id,uint8_t field,uint8_t step,uint8_t line,void *out) \
    { (void)id; (void)field; (void)step; (void)line; (void)out; assert(0); }
OTHER_CYCLE(bell)
OTHER_CYCLE(stag)
OTHER_CYCLE(moth)

static void reach(uint8_t id,uint8_t step)
{
    HoursCaseRule rule;
    hours_case_rule(id,step,&rule);
    R.where=rule.at;
}

static void refuse(uint8_t id,uint8_t step,uint8_t expected)
{
    Realm saved=R;
    uint8_t order=HOURS_CASE_ARG(id,step);
    assert(hours_case_check(order)==expected);
    assert(hours_case_order(order)==expected);
    assert(memcmp(&saved,&R,sizeof R)==0);
}

static void transact(uint8_t id,uint8_t step)
{
    HoursCaseRule rule;
    reach(id,step);
    hours_case_rule(id,step,&rule);
    Realm before=R;
    uint8_t order=HOURS_CASE_ARG(id,step);
    uint8_t price=hours_case_price(&rule);
    assert(!R.crisis && !R.route && !R.ending);
    assert(hours_case_check(order)==OKAY);
    assert(memcmp(&before,&R,sizeof R)==0);
    assert(hours_case_order(order)==OKAY);
    assert(R.cash+price==before.cash && R.expenses==before.expenses+price);
    for (uint8_t i=0;i<GOODS;++i)
        assert(R.inventory[i]+(rule.good==i ? rule.amount : 0)==before.inventory[i]);
    for (uint8_t i=0;i<HOURS_FACTIONS;++i) {
        int want=before.hours.standing[i];
        for (uint8_t n=0;n<2;++n) {
            if (rule.patron[n]!=i) continue;
            want+=rule.change[n];
            uint8_t cause=step==3 ? HF_CAUSE_TESTIMONY : HF_CAUSE_BARGAIN;
            assert((HRS.audience[i]&HF_CAUSE_MASK)>>HF_CAUSE_SHIFT==cause);
        }
        if (want<0) want=0;
        if (want>100) want=100;
        assert(R.hours.standing[i]==want);
    }
    assert(HRS.cases[id]==step+1u);
    assert(hours_relic(id)==(step>=3));
    ++R.turn;
    campaign_reckoning();
    assert(!R.crisis && !R.route && !R.ending);
    if (step>=3) {
        char relic[CASE_TEXT_BYTES];
        hours_case_relic_name(id,relic);
        printf("%u.%u $%u %s",id,step-3,price,relic);
        for (uint8_t i=0;i<2;++i)
            if (rule.change[i]) printf(" | %s %+d",faction[rule.patron[i]],rule.change[i]);
        puts("");
        refuse(id,step,ALREADY);
        refuse(id,step==3 ? 4 : 3,ALREADY);
    }
}

static void prove_aid(uint8_t id,uint8_t step,uint8_t precedent,
                      uint8_t base,uint8_t discounted)
{
    HoursCaseRule rule;
    hours_case_rule(id,step,&rule);
    assert(!HRS.cases[precedent]);
    assert(hours_case_price(&rule)==base);
    HRS.cases[precedent]=5;
    assert(hours_case_price(&rule)==base);
    HRS.cases[precedent]=4;
    assert(hours_case_price(&rule)==discounted);
    HRS.cases[precedent]=0;
    printf("%u step %u: precedent %u.0, $%u to $%u\n",
           id,step,precedent,base,discounted);
}

static void journey(uint8_t choice)
{
    printf("Verdict path %u\n",choice);
    memset(&R,0,sizeof R);
    memset(HRS.standing,50,sizeof HRS.standing);
    R.ready=1;
    R.cash=120;
    R.site[HOME_PIT].owned=1;

    reach(19,0);
    assert(hours_case_check(HOURS_CASE_ARG(19,0))==OKAY);
    reach(18,0);
    assert(hours_case_check(HOURS_CASE_ARG(18,0))==OKAY);
    puts("Both openings quote on an untouched book after arrival.");
    R.travelling=1;
    refuse(18,0,BAD_SITE);
    R.travelling=0;
    R.cash=1;
    refuse(18,0,SHORT_CASH);
    R.cash=120;
    transact(18,0);
    reach(18,1);
    refuse(18,1,NEED_GOODS);
    R.inventory[CINDER]=1;
    transact(18,1);
    transact(18,2);
    transact(18,3+choice);
    transact(19,0);
    R.inventory[SALT]=1;
    transact(19,1);
    transact(19,2);
    transact(19,3+choice);
    puts("18 and 19 complete with zero other cases, no Council vote, charter or rail line.");

    R.inventory[GLASS]=2;
    R.inventory[TONIC]=1;
    R.inventory[COIL]=1;
    R.inventory[SEAL]=1;
    transact(20,0);
    transact(20,1);
    prove_aid(20,2,4,6,3);
    HRS.cases[4]=4+choice;
    transact(20,2);
    transact(20,3+choice);

    transact(21,0);
    reach(21,1);
    HRS.cases[18]=3;
    refuse(21,1,NEED_BOOKS);
    HRS.cases[18]=4+choice;
    transact(21,1);
    transact(21,2);
    reach(21,3);
    HRS.standing[HF_SEAL]=41;
    refuse(21,3,INSUFFICIENT);
    HRS.standing[HF_SEAL]=42;
    assert(hours_case_check(HOURS_CASE_ARG(21,3))==OKAY);
    puts("21.0: Seal Court standing 41 refused, 42 accepted.");
    HRS.standing[HF_SEAL]=50;
    prove_aid(21,3,11,8,5);
    HRS.cases[11]=4+choice;
    transact(21,3+choice);

    transact(22,0);
    transact(22,1);
    transact(22,2);
    reach(22,3);
    refuse(22,3,NEED_BOOKS);
    reach(22,4);
    assert(hours_case_check(HOURS_CASE_ARG(22,4))==OKAY);
    prove_aid(22,3,14,8,5);
    HRS.cases[14]=4+choice;
    transact(22,3+choice);

    reach(23,0);
    refuse(23,0,NOT_READY);
    R.site[RED_PIT].owned=1;
    R.chartered=1;
    transact(23,0);
    reach(23,1);
    HRS.cases[19]=3;
    refuse(23,1,NEED_BOOKS);
    HRS.cases[19]=4+choice;
    transact(23,1);
    reach(23,2);
    HRS.cases[22]=3;
    refuse(23,2,NEED_BOOKS);
    HRS.cases[22]=4+choice;
    HRS.science[HX_ARCHIVES]=2;
    HoursCaseRule archive;
    hours_case_rule(23,2,&archive);
    assert(hours_case_price(&archive)==3);
    transact(23,2);
    reach(23,3);
    refuse(23,3,NEED_BOOKS);
    reach(23,4);
    assert(hours_case_check(HOURS_CASE_ARG(23,4))==OKAY);
    prove_aid(23,3,2,9,5);
    HRS.cases[2]=4+choice;
    transact(23,3+choice);

    for (uint8_t i=18;i<24;++i) {
        assert(HRS.cases[i]==4u+choice);
        assert(hours_relic(i));
    }
    printf("Finished at turn %u before crisis, paid $%u, cash $%u\n\n",
           R.turn,R.expenses,R.cash);
}

int main(void)
{
    journey(0);
    journey(1);
    return 0;
}
