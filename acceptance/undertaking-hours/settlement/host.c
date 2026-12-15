#include "album.h"
#include "hours/clock.h"
#include "hours/market.h"
#include "hours/regional.h"
#include "hours/standing.h"
#include "rail.h"
#include "streets.h"
#include "tenders.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;

static void city(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=800;
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY && R.where==CITY);
    assert(R.ready && !R.looking && !HRS.quarter);
    /* Stop new home-pit production. Each case installs just the mail it expects. */
    mine_sim.lift.hp=0;
    R.site[HOME_PIT].fault=RUIN;
    R.site[HOME_PIT].due=0;
    R.site[HOME_PIT].bag=R.site[HOME_PIT].remitted=0;
}

static void same(const Realm *expected)
{
    assert(!memcmp(&R,expected,sizeof R));
}

static unsigned entries(uint8_t event,uint8_t ref)
{
    unsigned count=0;
    for (uint8_t i=0;i<LOG_SIZE;++i) {
        const Chronicle *c=&R.log[i];
        count+=c->kind==event && c->ref==ref && c->tick==R.turn;
    }
    return count;
}

static void closed(uint16_t turn,uint8_t quarter)
{
    assert(R.turn==turn && HRS.quarter==quarter && !R.clock && R.ending==DEVOURED);
    assert(entries(EV_DARK,R.sleeper)==1);
    Realm final=R;
    assert(campaign_act(ACT_WAIT,3)==CLOSED);
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==CLOSED);
    assert(campaign_lot(ACT_SELL_GOOD,CINDER,1)==CLOSED);
    same(&final);
}

static void matched_service(void)
{
    city(0x51a7);
    assert(campaign_act(ACT_BUY,DISTRICT)==OKAY);
    StreetQuote quote;
    uint8_t cell=street_next(0);
    assert(cell!=NONE && campaign_act(ACT_BLOCK,cell)==OKAY);
    street_quote(cell,&quote);
    const uint8_t ware=quote.good;
    assert(quote.tile.held && ware<GOODS && ware!=CINDER);

    R.turn=5;
    R.crisis=R.clock=1;
    R.cash=300;
    R.receipts=R.expenses=0;
    R.debt=12;
    R.creditor=1;
    R.deadline=5;
    R.loan_terms=0x20;
    R.inventory[ware]=0;
    R.inventory[CINDER]=0;
    Holding *mine=&R.site[HOME_PIT];
    mine->bag=23;
    mine->due=1;
    mine->letter.cargo=2;
    mine->product=CINDER;
    HRS.quarter=3;
    Realm refusal=R;
    assert(campaign_act(ACT_IMPROVE,cell)==NEED_GOODS);
    same(&refusal);
    R.inventory[ware]=1;
    Realm unsigned_order=R;
    street_quote(cell,&quote);
    same(&unsigned_order);

    HRS.quarter=0;
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
    assert(R.cash==294 && R.expenses==6 && R.act_cost==6 && R.act_good==ware);
    assert(R.turn==5 && HRS.quarter==1 && R.clock==1);
    assert(HRS.standing[0]==unsigned_order.hours.standing[0]+5);
    assert(HRS.standing[HF_UNION]==unsigned_order.hours.standing[HF_UNION]+2);
    HRS.quarter=0;
    assert(campaign_next()==OKAY);
    Realm ordinary=R;

    R=unsigned_order;
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
    same(&ordinary);
    assert(R.cash==317 && R.expenses==10 && R.receipts==27 && R.site[DISTRICT].gross==4);
    assert(R.debt==8 && R.deadline==4 && !R.loan_terms && !R.inventory[ware]);
    assert(R.inventory[CINDER]==2 && mine->bag==0 && entries(EV_DARK,R.sleeper)==1);
    closed(6,0);
    printf("PASS service $6 and ware %u, then $23/two Cinder, $4 rent and $4 payment; last shift count one\n",ware);
}

static void note_and_audience(void)
{
    city(0x51a7);
    R.turn=7;
    HRS.quarter=2;
    R.cash=300;
    R.receipts=R.expenses=0;
    assert(campaign_act(ACT_CREDIT,1)==OKAY);
    assert(R.cash==348 && R.debt==56 && R.deadline==16 && HRS.quarter==3);
    Realm pending=R;
    assert(campaign_act(ACT_CREDIT,2)==WAIT_DUE);
    same(&pending);
    uint8_t face=campaign_lending_quote(0);
    assert(campaign_act(ACT_LEND,0)==OKAY);
    assert(R.turn==8 && HRS.quarter==0 && R.cash==318);
    assert(R.expenses==30 && R.debt==52 && R.deadline==15 && R.maturity[0]==3);
    assert(R.claim[0]==face && R.act_cost==26 && R.act_good==NONE);
    pending=R;
    assert(campaign_act(ACT_LEND,0)==WAIT_DUE);
    same(&pending);

    HoursFavour favour;
    hours_favour_quote(HF_BANK,&favour);
    assert(favour.result==OKAY && favour.cash==12 && favour.after==62);
    same(&pending);
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==OKAY);
    assert(R.cash==306 && HRS.quarter==1 && HRS.standing[HF_BANK]==62);
    assert(HRS.standing[HF_UNION]==46 && R.act_cost==12 && R.act_value==12);
    pending=R;
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==NOT_READY);
    same(&pending);
    assert(campaign_act(ACT_WAIT,2)==OKAY && R.maturity[0]==1);
    assert(R.cash==298 && R.debt==44 && HRS.quarter==1);
    assert(campaign_act(ACT_WAIT,1)==OKAY && !R.maturity[0] && !R.claim[0]);
    assert(R.cash==294u+face && R.debt==40 && R.leverage==1);
    assert(R.receipts==48u+face && entries(EV_REPAID,DISTRICT)==1);
    assert(HRS.standing[0]==55 && (R.loan_terms&1u));
    assert(campaign_lending_quote(0)==22);
    assert(campaign_act(ACT_LEND,0)==OKAY);
    assert(R.claim[0]==22 && HRS.quarter==2 && R.cash==268u+face);
    assert(campaign_act(ACT_SETTLE,0)==OKAY);
    assert(R.cash==228u+face && HRS.standing[HF_BANK]==68);
    assert(!R.debt && !R.creditor && !R.deadline && HRS.quarter==3);
    pending=R;
    assert(campaign_act(ACT_SETTLE,0)==ALREADY);
    same(&pending);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.maturity[0]==1);
    assert(campaign_act(ACT_WAIT,1)==OKAY && !R.maturity[0]);
    assert(R.cash==250u+face && R.receipts==70u+face && R.expenses==120);
    printf("PASS bank $48 for $56; family $26 matures once at $%u, unbacked repeat lower at $22; audience $12\n",face);
}

static void default_recovery(void)
{
    city(0x51a7);
    R.cash=0;
    R.expenses=R.receipts=0;
    R.debt=4;
    R.creditor=1;
    R.deadline=1;
    uint16_t start=R.turn;
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    for (uint8_t i=0;i<3;++i) assert(campaign_act(ACT_WAIT,3)==OKAY);
    assert(R.turn==start+10u && R.debt==24 && R.deadline==3);
    assert(!R.cash && HRS.standing[HF_BANK]==30);
    assert(entries(EV_BREACH,1)==1);

    HRS.quarter=3;
    HoursFavour amends;
    Realm original=R;
    hours_favour_quote(HF_BANK,&amends);
    assert(amends.result==OKAY && amends.amends && !amends.cash && amends.after==38);
    same(&original);
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==OKAY);
    assert(HRS.standing[HF_BANK]==38 && R.turn==start+11u && !HRS.quarter);
    assert(!R.cash && !R.receipts && !R.expenses && !R.leverage && R.deadline==2);
    original=R;
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==NOT_READY);
    same(&original);
    assert(campaign_act(ACT_WAIT,2)==OKAY && HRS.standing[HF_BANK]==33);
    hours_favour_quote(HF_BANK,&amends);
    assert(amends.result==OKAY && amends.amends && amends.after==41);
    assert(campaign_act(ACT_FAVOUR,HF_BANK)==OKAY && HRS.quarter==1);
    assert(HRS.standing[HF_BANK]==41 && !R.cash && !R.leverage && !R.expenses);
    assert(R.debt==29 && R.deadline==3);
    uint16_t recovery=R.turn;
    for (uint8_t i=1;i<=8;++i) {
        assert(campaign_act(ACT_WORK,0)==OKAY);
        assert(R.turn==recovery+i && HRS.quarter==1);
    }
    assert(!R.debt && !R.creditor && R.cash==43 && R.receipts==72 && R.expenses==29);
    assert(HRS.standing[HF_BANK]==47 && entries(EV_REPAID,1)==1);
    puts("PASS amends 30 to 38 and 33 to 41 after defaults; eight $9 work shifts retire $29 debt once");
}

static void market_reversal(void)
{
    static const uint16_t seeds[]={0x51a7,0x8fff,0x117a};
    uint16_t pairs=0;
    unsigned max_benefit=0;
    for (uint8_t d=0;d<sizeof seeds/sizeof *seeds;++d) {
        city(seeds[d]);
        HRS.science[HX_BROKERAGE]=5;
        R.turn=24;
        R.research=2;
        hours_market_refresh();
        Realm opening=R;
        for (uint8_t good=0;good<GOODS;++good) {
            for (uint8_t stock=1;stock<=99;++stock) {
                R=opening;
                R.cash=30000;
                R.supply[good]=stock;
                R.inventory[good]=0;
                uint8_t size=stock;
                HoursLot buy,sell;
                assert(hours_lot_quote(ACT_BUY_GOOD,good,size,&buy)==OKAY);
                assert(campaign_lot(ACT_BUY_GOOD,good,size)==OKAY);
                assert(R.cash==30000u-buy.total && HRS.quarter==1 && R.turn==24);
                assert(hours_lot_quote(ACT_SELL_GOOD,good,size,&sell)==OKAY);
                assert(campaign_lot(ACT_SELL_GOOD,good,size)==OKAY);
                assert(sell.total<buy.total && R.cash==30000u-buy.total+sell.total);
                assert(HRS.quarter==2 && R.turn==24 && R.rng==opening.rng);
                assert(R.supply[good]==stock && !R.inventory[good]);
                ++pairs;
            }
        }
        /* The new buying notice and shelf can change the terms between a
         * purchase at 3/4 and its later reversal. Isolate the two lot totals
         * from unrelated shift income and check the time cost. */
        for (uint8_t good=0;good<GOODS;++good) {
            R=opening;
            R.turn=24;
            R.cash=30000;
            R.inventory[good]=0;
            R.supply[good]=10;
            HRS.quarter=3;
            HoursLot buy,sell;
            assert(hours_lot_quote(ACT_BUY_GOOD,good,10,&buy)==OKAY);
            assert(campaign_lot(ACT_BUY_GOOD,good,10)==OKAY);
            assert(R.turn==25 && HRS.quarter==0 && R.inventory[good]==10);
            assert(hours_lot_quote(ACT_SELL_GOOD,good,10,&sell)==OKAY);
            uint16_t after_bell=R.cash;
            assert(campaign_lot(ACT_SELL_GOOD,good,10)==OKAY);
            assert(R.turn==25 && HRS.quarter==1 && R.cash==after_bell+sell.total);
            if (sell.total>buy.total && (unsigned)(sell.total-buy.total)>max_benefit)
                max_benefit=sell.total-buy.total;
        }
    }
    printf("PASS %u same-bell round trips, all losses; 21 crossed a notice and advanced one shift, best gain $%u\n",pairs,max_benefit);
}

static void commission(void)
{
    city(0x51a7);
    R.turn=25;
    R.cash=300;
    R.receipts=R.expenses=0;
    R.deal=0;
    R.inventory[GLASS]=0;
    R.supply[GLASS]=12;
    HRS.standing[HF_CLUB]=100;
    HRS.science[HX_BROKERAGE]=5;
    HRS.regional[GOODS]=1;
    hours_market_refresh();
    HoursLot order;
    assert(hours_lot_quote(ACT_BUY_GOOD,GLASS,1,&order)==OKAY);
    assert(campaign_lot(ACT_BUY_GOOD,GLASS,1)==OKAY && HRS.quarter==1);
    uint8_t commission=hours_commission_quote();
    assert(commission<order.total);
    assert(campaign_act(ACT_CONTRACT,0)==OKAY);
    assert(R.turn==26 && HRS.quarter==1 && R.act_value==commission);
    assert(R.cash==300u-order.total+commission && !R.inventory[GLASS]);
    assert(R.loan_terms&0x10u);

    /* A fresh market purchase cannot bypass the dispatch stamp even if the
     * Club's next commission is eventually assigned to this ward again. */
    R.deal=0;
    assert(campaign_lot(ACT_BUY_GOOD,GLASS,1)==OKAY && HRS.quarter==2);
    Realm stamped=R;
    assert(campaign_act(ACT_CONTRACT,0)==ALREADY);
    same(&stamped);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.turn==29 && (R.loan_terms&0x10u));
    assert(campaign_act(ACT_WAIT,1)==OKAY && R.turn==30 && !(R.loan_terms&0xf0u));
    assert(HRS.quarter==2);
    printf("PASS Club commission $%u for a $%u purchase, stamp blocks repeat until next book\n",
        commission,order.total);
}

static void last_delivery(void)
{
    city(0x51a7);
    R.turn=4;
    Tender tender;
    tender_quote(0,0,&tender);
    assert(campaign_act(ACT_CONNECT,rail_pair(CITY,tender.station))==OKAY);
    assert(R.turn==5);
    R.crisis=R.clock=1;
    R.inventory[GLASS]=0;
    HRS.quarter=3;
    Realm refused=R;
    assert(campaign_act(ACT_INVOICE,0)==NEED_GOODS);
    same(&refused);
    R.inventory[GLASS]=1;
    R.cash=300;
    R.receipts=R.expenses=0;
    R.site[HOME_PIT].bag=17;
    R.site[HOME_PIT].due=1;
    R.site[HOME_PIT].letter.cargo=1;
    R.site[HOME_PIT].product=CINDER;
    tender_quote(0,0,&tender);
    assert(tender.left==1 && tender.cash_result==OKAY);
    assert(campaign_act(ACT_INVOICE,0)==OKAY);
    assert(R.cash==318u+tender.fee && R.receipts==18u+tender.fee && !R.expenses);
    assert(R.act_value==tender.fee && R.act_good==GLASS && R.act_cost==tender.station);
    assert(!R.inventory[GLASS] && R.inventory[CINDER]==1 && !(R.loan_terms&0xf0));
    closed(6,3);
    printf("PASS last-bell waybill signed for $%u plus $17 mail and $1 fare, leftover 3/4\n",tender.fee);
}


static void regional_dispatch(void)
{
    city(0x51a7);
    R.turn=4;
    Tender tender;
    tender_quote(0,0,&tender);
    assert(campaign_act(ACT_CONNECT,rail_pair(CITY,tender.station))==OKAY && R.turn==5);
    uint8_t argument=(tender.station-PLACES)<<3;
    R.inventory[GLASS]=1;
    HRS.quarter=3;
    Realm original=R;
    assert(campaign_act(ACT_PORT,argument)==NEED_GOODS);
    same(&original);

    R.inventory[GLASS]=2;
    R.cash=300;
    R.receipts=R.expenses=0;
    R.site[HOME_PIT].due=1;
    R.site[HOME_PIT].bag=23;
    R.site[HOME_PIT].letter.cargo=2;
    R.site[HOME_PIT].product=CINDER;
    uint8_t cinder=R.inventory[CINDER];
    HoursPortQuote quote;
    original=R;
    hours_region_quote(0,0,&quote);
    same(&original);
    assert(quote.result==OKAY && quote.fee==3 && quote.station==tender.station);
    assert(campaign_act(ACT_PORT,argument)==OKAY);
    assert(R.turn==6 && HRS.quarter==3 && !R.inventory[GLASS]);
    assert(R.inventory[CINDER]==cinder+2u && R.expenses==quote.fee);
    assert(R.receipts==24u+quote.gross && R.cash==324u+quote.gross-quote.fee);
    assert(R.act_cost==quote.fee && R.act_value==quote.gross && R.act_good==GLASS);
    assert(HRS.standing[0]==quote.after && hours_freight_demand(GLASS)==quote.demand);
    assert(!(R.loan_terms&0xf0u));

    /* Even though the stamp is open in the next book, the expired
     * address must refuse before filling the wagon at a different stop. */
    R.inventory[GLASS]=2;
    original=R;
    assert(campaign_act(ACT_PORT,argument)==WAIT_DUE);
    same(&original);
    printf("PASS two-piece express $%u less $%u, plus $23 mail and $1 fare; expired address refused\n",
        quote.gross,quote.fee);
}

int main(void)
{
    matched_service();
    note_and_audience();
    default_recovery();
    market_reversal();
    commission();
    last_delivery();
    regional_dispatch();
    return 0;
}
