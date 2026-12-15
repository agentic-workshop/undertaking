#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "face.h"
#include "hours/leaders.h"
#include "hours/loyalty.h"
#include "hours/talents.h"

Realm realm;
Album album;
static unsigned widest, cards;

/* The test deed uses Shaw's fixed profile, so no candidate quirk is drawn. */
uint8_t hours_mix(uint16_t deed,uint8_t key,uint8_t stream)
{
    (void)deed;
    (void)key;
    (void)stream;
    assert(!"unexpected deed roll");
    return 0;
}

static void setup(void)
{
    memset(&R,0,sizeof R);
    R.cash=100;
    R.ready=1;
    R.officer[0].hired=1;
    R.officer[0].grade=3;
    HRS.leader[0].loyalty=60;
    HRS.leader[0].corruption=20;
    R.site[HOME_PIT].owned=R.site[HOME_PIT].officer=1;
    R.site[HOME_PIT].gross=6;
    R.where=CITY;
}

static void immutable_order(uint8_t arg,uint8_t reason)
{
    Realm before=R;
    assert(hours_training(arg)==reason);
    assert(memcmp(&R,&before,sizeof R)==0);
}

static void lesson(uint8_t kind,uint8_t fee)
{
    uint8_t arg=HOURS_TRAIN_ARG(0,kind);
    HoursTrainingQuote quote;
    Realm before=R;
    assert(hours_training_quote(arg,&quote)==OKAY);
    assert(quote.cost==fee && quote.training==(before.hours.leader[0].training|(1u<<kind)));
    assert(memcmp(&R,&before,sizeof R)==0);
    assert(hours_training(arg)==OKAY);
    assert(R.cash==before.cash-fee && R.expenses==before.expenses+fee);
    assert(HRS.leader[0].training==quote.training && R.act_cost==fee);
    immutable_order(arg,ALREADY);
}

static void orders(void)
{
    setup();
    HoursLeader *p=&HRS.leader[0];
    uint8_t praise=HOURS_TRAIN_ARG(0,HCT_PRAISE),audit=HOURS_TRAIN_ARG(0,HCT_AUDIT);
    R.cash=7;
    immutable_order(praise,SHORT_CASH);
    R.cash=100;
    immutable_order(HOURS_TRAIN_ARG(STAFF,HCT_COMMAND),NO_OFFICER);
    immutable_order(HOURS_TRAIN_ARG(0,HCT_COUNT),BAD_SITE);
    R.looking=1;
    immutable_order(praise,CLOSED);
    R.looking=0;
    R.travelling=1;
    immutable_order(praise,CLOSED);
    R.travelling=0;
    R.route=1;
    immutable_order(audit,CLOSED);
    R.route=0;

    assert(hours_loyalty_effect(0)==0 && hours_leader_bonus(0,HOME_PIT)==4);
    lesson(HCT_COMMAND,22);
    assert(hours_loyalty_effect(0)==1 && hours_leader_bonus(0,HOME_PIT)==5);
    R.site[HOME_PIT].officer=0;
    R.site[RED_PIT].owned=R.site[RED_PIT].officer=1;
    assert(hours_loyalty_effect(0)==1 && hours_leader_bonus(0,RED_PIT)==5);
    immutable_order(HOURS_TRAIN_ARG(0,HCT_COMMAND),ALREADY);
    lesson(HCT_BOOKS,18);
    lesson(HCT_STEWARD,16);

    p->loyalty=30; p->corruption=75; p->training=0;
    assert(hours_loyalty_effect(0)==-3 && hours_leader_bonus(0,RED_PIT)==1);
    assert(hours_training(audit)==OKAY);
    assert(p->loyalty==24 && p->corruption==51 && R.act_value==24);
    assert(hours_loyalty_effect(0)==-2);
    assert(hours_training(praise)==OKAY);
    assert(p->loyalty==44 && p->corruption==51 && R.act_value==20);
    assert(hours_loyalty_effect(0)==-1);
    p->loyalty=74; p->corruption=0;
    p->xp=8;
    assert(hours_career_order(ACT_RANK,0)==OKAY);
    assert(p->rank==1 && p->loyalty==82 && hours_loyalty_effect(0)==1);
    immutable_order(audit,ALREADY);
    p->loyalty=97;
    assert(hours_training(praise)==OKAY);
    assert(p->loyalty==100 && R.act_value==3);
    immutable_order(praise,ALREADY);

    p->loyalty=60; p->corruption=35;
    R.officer[0].dead=UNREPORTED;
    HoursTrainingQuote q;
    assert(hours_training_quote(praise,&q)==OKAY && q.loyalty==80);
    assert(hours_loyalty_estimate(0)==-1 && hours_loyalty_effect(0)==0);
    immutable_order(praise,NO_OFFICER);
    R.officer[0].dead=DEAD;
    assert(hours_training_quote(praise,&q)==NO_OFFICER);
}

static void shifts(void)
{
    setup();
    HoursLeader *p=&HRS.leader[0];
    Realm remote=R;
    hours_loyalty_shift();
    assert(p->loyalty==61 && p->corruption==21);
    R=remote;
    R.looking=1;
    hours_loyalty_shift();
    assert(p->loyalty==61 && p->corruption==19);
    R=remote;
    HRS.office[HO_WORKS]=1;
    hours_loyalty_shift();
    assert(p->loyalty==61 && p->corruption==21);

    R=remote;
    p->loyalty=36; p->corruption=34;
    R.site[HOME_PIT].fault=BELT;
    R.site[HOME_PIT].gross=0;
    hours_loyalty_shift();
    assert(p->loyalty==33 && p->corruption==36 && hours_loyalty_effect(0)==-2);
    Realm troubled=R;
    p->training=1u<<HCT_BOOKS;
    hours_loyalty_shift();
    assert(p->loyalty==30 && p->corruption==37);
    R=troubled;
    HRS.science[HX_DISCIPLINE]=2;
    hours_loyalty_shift();
    assert(p->corruption==37);
    R=troubled;
    R.officer[0].trade=HV_WARD;
    p->rank=1; p->xp=8;
    HRS.science[HX_ACCOUNTING]=HRS.science[HX_MENTORING]=1;
    assert(hours_equip(HOURS_KIT_ARG(0,HS_OPEN_BOOKS))==OKAY);
    Realm equipped=R;
    assert(hours_talent(0,HS_OPEN_BOOKS)==2);
    hours_loyalty_shift();
    assert(p->loyalty==30 && p->corruption==37);
    R=equipped;
    assert(hours_equip(HOURS_KIT_ARG(0,HS_SHARED_TABLE))==OKAY);
    assert(!hours_talent(0,HS_OPEN_BOOKS) && hours_talent(0,HS_SHARED_TABLE)==2);
    hours_loyalty_shift();
    assert(p->loyalty==32 && p->corruption==38);

    R=remote;
    R.site[HOME_PIT].officer=0;
    R.turn=4;
    HRS.science[HX_DISCIPLINE]=3;
    hours_loyalty_shift();
    assert(p->loyalty==59 && p->corruption==19);
    R.site[RED_PIT].owned=R.site[RED_PIT].officer=1;
    p->training=1u<<HCT_STEWARD;
    hours_loyalty_shift();
    assert(p->loyalty==61 && p->corruption==18);

    R=remote;
    R.crisis=1;
    R.debt=20;
    R.site[HOME_PIT].fault=STRIKE;
    for (uint8_t i=0;i<100u;++i) hours_loyalty_shift();
    assert(p->loyalty==0 && p->corruption==100 && hours_loyalty_effect(0)==-3);
    R=remote;
    R.looking=1;
    for (uint8_t i=0;i<100u;++i) hours_loyalty_shift();
    assert(p->loyalty==100 && p->corruption==0 && hours_loyalty_effect(0)==1);
    R.officer[0].dead=UNREPORTED;
    Realm before=R;
    hours_loyalty_shift();
    hours_loyalty_promote(0);
    assert(memcmp(&R,&before,sizeof R)==0);
}

static unsigned width(const char *s)
{
    unsigned pixels=0;
    while (*s) {
        if (strncmp(s,"[i]",3)==0) {
            pixels+=8;
            s+=3;
        } else {
            assert(*s>=32 && (size_t)(*s-32)<sizeof advance);
            pixels+=advance[*s++-32];
        }
    }
    return pixels ? pixels-1u : 0;
}

static void validate_card(void)
{
    assert(!U.invalid && U.choices<=12);
    for (uint8_t i=0;i<U.choices;++i) {
        uint8_t y=U.row[i];
        assert(y<17 && U.style[y]==4 && (i==0 || y>U.row[i-1u]));
    }
    for (uint8_t y=0;y<17;++y) {
        unsigned pixels=width(U.line[y]);
        assert(pixels<=(U.style[y]==4u ? 138u : 150u));
        if (pixels>widest) widest=pixels;
    }
    ++cards;
}

static void pages(void)
{
    setup();
    HRS.leader[0].identity=47;
    Realm before=R;
    for (uint8_t slot=0;slot<=STAFF;++slot) {
        memset(&U,0,sizeof U);
        U.ref=slot;
        hours_page_training();
        validate_card();
        if (!slot) {
            for (uint8_t i=0;i<4u;++i) assert(U.opcode[i]==PG_MANUAL);
            for (uint8_t i=4;i<9u;++i) {
                assert(U.opcode[i]==OP_REVIEW+ACT_TRAIN);
                assert(U.param[i]==HOURS_TRAIN_ARG(slot,i-4u));
            }
        }
    }
    for (uint8_t kind=0;kind<HCT_COUNT;++kind) {
        memset(&U,0,sizeof U);
        hours_training_review(ACT_TRAIN,HOURS_TRAIN_ARG(0,kind));
        validate_card();
    }
    assert(memcmp(&before,&R,sizeof R)==0);
    assert(hours_training(HOURS_TRAIN_ARG(0,HCT_AUDIT))==OKAY);
    memset(&U,0,sizeof U);
    hours_training_receipt(ACT_TRAIN,HOURS_TRAIN_ARG(0,HCT_AUDIT));
    validate_card();
}

int main(void)
{
    orders();
    shifts();
    pages();
    printf("Conduct bounds, transfers, prices, recovery, hidden loss and unsigned orders PASS\n");
    printf("%u training, review and receipt cards; longest line %u px PASS\n",cards,widest);
    return 0;
}
