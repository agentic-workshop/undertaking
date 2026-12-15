#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "hours/clock.h"
#include "hours/leaders.h"
#include "hours/market.h"
#include "hours/regional.h"
#include "hours/standing.h"
#include "hours/talents.h"
#include "tenders.h"
#include "face.h"

static struct { uint8_t line[320], invalid; } video;
#define v video
#define HOUSE_LETTERPRESS_MARKS
#include "letterpress.h"

Realm realm;
Claim claims[PITS];
Album album;

/* Retain the real seed, vote defence, collectors, prices, page builders,
 * skill checks and quarter clock without running a live mine. */
void hours_init(uint8_t legacy)
{
    assert(!legacy);
    R.trial_rules=HOURS_RULES;
    memset(HRS.standing,50,sizeof HRS.standing);
    for (uint8_t i=0;i<STAFF;++i) HRS.leader[i].loyalty=60;
}

uint8_t campaign_next(void)
{
    ++R.turn;
    tender_bell();
    campaign_politics();
    return OKAY;
}

uint8_t hours_candidate_quirk(uint8_t id) { (void)id; return HQ_PRACTICAL; }
uint8_t hours_appointment(uint8_t slot) { (void)slot; return NONE; }
const char *hours_person(uint8_t slot) { (void)slot; return "Inez Shaw"; }
uint8_t world_ore_remaining(uint8_t x,uint8_t y) { (void)x; (void)y; return 0; }
uint8_t hours_mix(uint16_t seed,uint8_t key,uint8_t stream) { (void)seed; (void)key; (void)stream; return 0; }

static void opening(void)
{
    campaign_start(0x51a7u);
    R.ready=1;
    R.where=CITY;
    R.cash=100;
    memset(HRS.standing,50,sizeof HRS.standing);
    memset(HRS.pressure,18,sizeof HRS.pressure);
    for (uint8_t i=GLASS;i<GOODS;++i) R.inventory[i]=2;
}

static uint8_t sign(uint8_t faction)
{
    uint8_t result=hours_favour(faction);
    if (result==OKAY) hours_spend_time(hours_time(ACT_FAVOUR,faction));
    return result;
}

static uint8_t cause(uint8_t faction)
{
    return HRS.audience[faction]>>HF_CAUSE_SHIFT;
}

static void opposite_choices(void)
{
    HoursFavour q;
    opening();
    HRS.standing[HF_GLASS]=60;
    HRS.standing[HF_ENGINE]=38;
    R.site[DISTRICT].owned=R.site[DISTRICT+HF_ENGINE].owned=1;
    R.votes[HF_GLASS]=R.votes[HF_ENGINE]=3;
    R.month=0;
    Realm initial=R;

    hours_favour_quote(HF_GLASS,&q);
    assert(!memcmp(&initial,&R,sizeof R));
    assert(q.result==OKAY && q.good==GLASS && !q.cash && q.after==72);
    assert(q.rival==HF_ENGINE && q.rival_after==34 && q.leverage==1);
    assert(sign(HF_GLASS)==OKAY);
    assert(R.act_value==12 && R.act_good==GLASS && !R.act_cost);
    assert(HRS.quarter==1 && !R.turn && R.leverage==1 && R.inventory[GLASS]==1);
    assert(cause(HF_GLASS)==HF_CAUSE_AUDIENCE && cause(HF_ENGINE)==HF_CAUSE_RIVAL);
    assert(HRS.audience[HF_GLASS]&HF_ONCE_ALLIED);
    assert(HRS.audience[HF_ENGINE]&HF_ONCE_HOSTILE);
    Realm signed_book=R;
    assert(sign(HF_GLASS)==NOT_READY);
    assert(!memcmp(&signed_book,&R,sizeof R));
    assert(campaign_canvass_price(HF_GLASS)==13 && campaign_canvass_price(HF_ENGINE)==19);
    assert(hours_ward_guard(HF_GLASS)==5 && hours_ward_guard(HF_ENGINE)==1);
    R.votes[HF_GLASS]=0;
    R.turn=6;
    campaign_politics();
    assert(R.votes[HF_ENGINE]==2 && cause(HF_ENGINE)==HF_CAUSE_INTRIGUE);

    R=signed_book;
    R.votes[HF_ENGINE]=0;
    R.turn=6;
    campaign_politics();
    assert(R.votes[HF_GLASS]==3 && R.site[DISTRICT].last==EV_GUARD);

    R=initial;
    hours_favour_quote(HF_ENGINE,&q);
    assert(q.result==OKAY && q.good==COIL && q.after==50 && q.rival_after==56);
    assert(sign(HF_ENGINE)==OKAY && !R.leverage);
    assert(HRS.standing[HF_ENGINE]==50 && HRS.standing[HF_GLASS]==56);
    assert(hours_ward_guard(HF_ENGINE)==3 && campaign_canvass_price(HF_ENGINE)==16);
    printf("Deed %04X: Glass audience 72/34, guard 5/1, fees $13/$19; Engine audience 56/50, guard 3, fee $16.\n",R.seed);
}

static void amends(void)
{
    HoursFavour q;
    opening();
    hours_repute_for(HF_BANK,120,HF_CAUSE_BARGAIN);
    hours_repute_for(HF_BANK,-128,HF_CAUSE_AUDIT);
    hours_repute_for(HF_BANK,-1,HF_CAUSE_RIVAL);
    assert(HRS.standing[HF_BANK]==0 && cause(HF_BANK)==HF_CAUSE_AUDIT);
    assert((HRS.audience[HF_BANK]&(HF_ONCE_ALLIED|HF_ONCE_HOSTILE))==12);
    R.cash=0;
    memset(R.inventory,0,sizeof R.inventory);
    for (uint8_t step=1;step<=5;++step) {
        hours_favour_quote(HF_BANK,&q);
        assert(q.result==OKAY && q.amends && q.after==8u*step && q.rival==NONE);
        assert(!q.cash && q.good==NONE && !q.leverage);
        assert(sign(HF_BANK)==OKAY && cause(HF_BANK)==HF_CAUSE_AMENDS);
        while (HRS.audience[HF_BANK]&HF_WAIT_MASK) campaign_next();
    }
    hours_favour_quote(HF_BANK,&q);
    assert(HRS.standing[HF_BANK]==40 && HRS.standing[HF_UNION]==50);
    assert(q.result==SHORT_CASH && !q.amends && q.cash==12);
    R.where=CHAPEL;
    assert(sign(HF_BANK)==BAD_SITE && sign(HOURS_FACTIONS)==BAD_SITE);
    assert(sign(HF_CHAPEL)==NEED_GOODS);
    R.inventory[TONIC]=1;
    assert(sign(HF_CHAPEL)==OKAY && HRS.standing[HF_CHAPEL]==64 && !R.inventory[TONIC]);
    puts("Five no-cash amends restored 0 to 40. Cooldown enforced at each bell; Chapel received one Tonic.");
}

static void influence_and_deals(void)
{
    HoursFavour q;
    opening();
    HRS.science[HX_PATRONAGE]=4;
    HRS.science[HX_DIPLOMACY]=4;
    R.officer[0].hired=1;
    R.officer[0].trade=HV_WARD;
    HRS.office[HO_VOICE]=1;
    HRS.leader[0].rank=2;
    HRS.leader[0].xp=48;
    HRS.kit[0]=HS_PETITION_DOCKET;
    hours_favour_quote(HF_GLASS,&q);
    assert(q.after==67 && q.rival_after==48 && q.leverage==1);
    assert(hours_ward_guard(HF_GLASS)==7);
    R.officer[0].dead=DEAD;
    hours_favour_quote(HF_GLASS,&q);
    assert(q.after==66 && hours_ward_guard(HF_GLASS)==5);

    R.deal=HF_GLASS;
    R.supply[GLASS]=4;
    assert(hours_commission_quote()==15);
    hours_repute_for(HF_CLUB,-20,HF_CAUSE_AUDIT);
    assert(hours_commission_quote()==12);
    hours_repute_for(HF_CLUB,70,HF_CAUSE_FREIGHT);
    assert(hours_commission_quote()==18);
    R.site[DISTRICT+HF_GLASS].owned=1;
    hours_workshop_dispatch(HF_GLASS);
    assert(hours_commission_quote()==21 && hours_market_resale_ceiling(GLASS)==21);
    ++R.supply[GLASS];
    assert(hours_market_ask(GLASS)==22);
    --R.supply[GLASS];
    U.page=PG_DEMAND;
    page_finance();
    assert(!strcmp(U.line[9],"[i] Payment $21"));
    assert(campaign_finance(ACT_CONTRACT,0)==OKAY && R.act_value==21 && R.cash==121);
    assert(R.inventory[GLASS]==1 && R.leverage==1);
    R.deal=HF_GLASS;
    Realm stamped=R;
    assert(campaign_finance(ACT_CONTRACT,0)==ALREADY && !memcmp(&stamped,&R,sizeof R));

    R.cash=0;
    R.creditor=1;
    R.debt=20;
    R.deadline=1;
    R.hearing=1;
    R.strikes=2;
    R.heat=8;
    campaign_politics();
    assert(HRS.standing[HF_BANK]==37 && cause(HF_BANK)==HF_CAUSE_AUDIT);
    assert(HRS.standing[HF_CLUB]==96 && cause(HF_CLUB)==HF_CAUSE_AUDIT);
    assert(R.fine && R.debt==25);
    R.cash=100;
    assert(campaign_finance(ACT_SETTLE,0)==OKAY && HRS.standing[HF_BANK]==43);
    assert(cause(HF_BANK)==HF_CAUSE_NOTE);
    assert(hours_bank_surety(18)==18);
    hours_repute_for(HF_BANK,22,HF_CAUSE_TESTIMONY);
    assert(hours_bank_surety(18)==15);
    hours_repute_for(HF_BANK,-31,HF_CAUSE_BARGAIN);
    assert(hours_bank_surety(18)==21);
    puts("Voice +2 guard, Docket +1 gain. Club pays $12/$15/$18, $21 with output and one stamp; Bank $21/$18/$15.");
}

static unsigned cards,wide;

static void verify_card(void)
{
    assert(!U.invalid && U.choices<=12u);
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]>0 && U.row[i]<17u);
        assert(!i || U.row[i-1u]<U.row[i]);
        assert(U.style[U.row[i]]==4u);
    }
    for (uint8_t y=0;y<18u;++y) {
        memset(&video,0,sizeof video);
        uint8_t width=measure(U.line[y]);
        uint8_t limit=U.style[y]==4u ? 138u : 150u;
        if (width>limit) fprintf(stderr,"Card %u.%u tab %u row %u is %u px: %s\n",
                                 U.page,U.ref,U.tab,y,width,U.line[y]);
        assert(width<=limit);
        print(U.style[y]==4u ? 14u : 5u,U.line[y],3u);
        assert(!video.invalid);
        if (width>wide) wide=width;
    }
    ++cards;
}

static void pages(void)
{
    static const uint8_t scores[]={0,34,35,49,50,64,65,100};
    for (uint8_t n=0;n<sizeof scores;++n) {
        opening();
        memset(HRS.standing,scores[n],sizeof HRS.standing);
        for (uint8_t f=0;f<HOURS_FACTIONS;++f)
            HRS.audience[f]=(((n*3u+f)&15u)<<HF_CAUSE_SHIFT)|HF_ONCE_ALLIED|HF_ONCE_HOSTILE|(n%4u);
        for (uint8_t i=0;i<WARDS;++i) {
            R.site[DISTRICT+i].owned=n&1u;
            R.votes[i]=R.site[DISTRICT+i].known.sway=5;
        }
        for (uint8_t tab=0;tab<2u;++tab) {
            memset(&U,0,sizeof U);
            U.page=PG_FACTIONS;
            U.tab=tab;
            hours_page_factions();
            assert(U.choices==6 && U.param[0]==tab*WARDS);
            verify_card();
        }
        for (uint8_t f=0;f<HOURS_FACTIONS;++f) {
            R.where=n&1u ? CITY : HOME_PIT;
            for (uint8_t tab=0;tab<2u;++tab) {
                memset(&U,0,sizeof U);
                U.page=PG_FACTION;
                U.ref=f;
                U.tab=tab;
                hours_page_factions();
                verify_card();
            }
            memset(&U,0,sizeof U);
            U.page=PG_HOURS_REVIEW;
            U.ref=f;
            hours_favour_review(ACT_FAVOUR,f);
            verify_card();
            memset(&U,0,sizeof U);
            U.page=PG_HOURS_RECEIPT;
            U.ref=f;
            R.act_good=GLASS;
            R.act_cost=0;
            R.act_value=20;
            hours_favour_receipt(f);
            verify_card();
        }
    }
    opening();
    for (uint8_t tested=0;tested<2u;++tested) {
        memset(&U,0,sizeof U);
        U.page=PG_DEMAND;
        if (tested) R.loan_terms|=hours_commission_stamp();
        page_finance();
        verify_card();
    }
    printf("Composed %u faction cards with production letterpress, widest %u px.\n",cards,wide);
}

int main(void)
{
    opposite_choices();
    amends();
    influence_and_deals();
    pages();
    return 0;
}
