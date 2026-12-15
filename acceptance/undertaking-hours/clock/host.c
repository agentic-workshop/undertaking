#include "album.h"
#include "hours/clock.h"
#include "hours/fuel.h"
#include "hours/market.h"
#include "hours/orders.h"
#include "rail.h"
#include "streets.h"
#include "tenders.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;

static void open_house(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=800;
    assert(R.ready && !R.looking && !HRS.quarter);
}

static void city(void)
{
    open_house();
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    assert(R.where==CITY && HRS.quarter==0);
}

static void travel_and_save(void)
{
    open_house();
    uint16_t turn=R.turn;
    for (uint8_t n=1;n<=3;++n) {
        assert(campaign_act(ACT_DEPOSIT,HOME_PIT)==OKAY);
        assert(HRS.quarter==n && R.turn==turn);
    }
    HRS.plan[HOME_PIT].mode=HP_THRIFT;
    HRS.plan[HOME_PIT].result=HPO_SIGNED;
    assert(campaign_act(ACT_PLAN,HOURS_PLAN_ARG(HOME_PIT,HP_NONE))==OKAY);
    assert(HRS.quarter==3 && R.turn==turn);

    uint8_t journey=campaign_turns(R.home,R.posts[CITY]);
    assert(journey>0 && campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    assert(R.where==CITY && R.turn==turn+journey && HRS.quarter==3);
    R.crisis=1;
    R.clock=4;
    assert(campaign_act(ACT_WAIT,2)==OKAY);
    assert(R.turn==turn+journey+2 && R.clock==2 && HRS.quarter==3);
    Holding *mine=&R.site[HOME_PIT];
    mine->due=1;
    mine->bag=13;
    assert(campaign_save()==OKAY && !campaign_volatile());
    uint16_t saved=R.turn;
    campaign_start(17);
    assert(campaign_restore()==OKAY);
    assert(R.turn==saved && HRS.quarter==3 && R.clock==2);
    assert(R.site[HOME_PIT].due==1 && R.site[HOME_PIT].bag==13);
    puts("PASS three deposits, free revocation, whole travel and waits, v7 retained quarter/mail/clock");
}

static void last_bell(uint8_t quarter)
{
    R.turn=5;
    HRS.quarter=quarter;
    R.crisis=R.clock=1;
    R.loan_terms=0x20u;
    R.creditor=1;
    R.debt=12;
    R.deadline=5;
    R.maturity[2]=1;
    R.claim[2]=27;
    R.cash=500;
    R.receipts=R.expenses=0;
    mine_sim.lift.hp=0;
    Holding *mine=&R.site[HOME_PIT];
    mine->due=1;
    mine->bag=23;
    mine->letter.cargo=2;
    mine->product=CINDER;
    R.inventory[CINDER]=0;
}

static void check_last_bell(uint8_t remaining)
{
    assert(R.turn==6 && HRS.quarter==remaining && R.clock==0 && R.ending==DEVOURED);
    assert(R.site[HOME_PIT].bag!=23u && R.inventory[CINDER]==2u);
    assert(R.debt==8 && R.deadline==4 && R.maturity[2]==0 && R.claim[2]==0);
    assert(R.loan_terms==4u);
    assert(R.receipts>=23u+27u && R.expenses>=4u);
    unsigned losses=0;
    for (uint8_t n=0;n<LOG_SIZE;++n) losses+=R.log[n].kind==EV_DARK;
    assert(losses==1);
    Realm closed=R;
    assert(campaign_act(ACT_WAIT,1)==CLOSED && !memcmp(&R,&closed,sizeof R));
    hours_spend_time(HOURS_QUARTERS_PER_SHIFT);
    assert(!memcmp(&R,&closed,sizeof R));
}

static uint8_t city_service(uint8_t quarter,StreetQuote *quote)
{
    city();
    assert(campaign_act(ACT_BUY,DISTRICT)==OKAY);
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        street_quote(cell,quote);
        if (quote->tile.ward || !quote->cost || !quote->sides || quote->tile.held ||
            quote->good==CINDER) continue;
        assert(campaign_act(ACT_BLOCK,cell)==OKAY);
        last_bell(quarter);
        street_quote(cell,quote);
        assert(quote->tile.held && quote->good<GOODS && quote->good!=CINDER);
        R.inventory[quote->good]=2;
        return cell;
    }
    assert(0);
    return NONE;
}

static void service_at_deadline(void)
{
    StreetQuote quote;
    uint8_t cell=city_service(0,&quote),good=quote.good;
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
    assert(HRS.quarter==1 && R.turn==5 && R.clock==1 && R.inventory[good]==1);
    assert(R.act_cost==ST_SERVICE_COST && R.act_good==good);
    HRS.quarter=0;
    assert(campaign_next()==OKAY);
    Realm ordinary=R;

    assert(city_service(3,&quote)==cell && quote.good==good);
    Realm unsigned_order=R;
    street_quote(cell,&quote);
    assert(!memcmp(&R,&unsigned_order,sizeof R));
    R.cash=0;
    Realm refused=R;
    assert(campaign_act(ACT_IMPROVE,cell)==SHORT_CASH && !memcmp(&R,&refused,sizeof R));
    R=unsigned_order;
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
    assert(!memcmp(&R,&ordinary,sizeof R));
    check_last_bell(0);
    assert(R.act_cost==ST_SERVICE_COST && R.act_good==good && R.city_data[4]==cell+1u);
    printf("PASS city service on last quarter, $%u and one good, one ordinary shift; cash %u\n",
        R.act_cost,R.cash);
}

static void invoice_at_deadline(void)
{
    Tender quote;
    city();
    R.turn=4;
    tender_quote(0,0,&quote);
    assert(campaign_act(ACT_CONNECT,rail_pair(CITY,quote.station))==OKAY && R.turn==5);
    last_bell(3);
    R.inventory[GLASS]=0;
    Realm refused=R;
    assert(campaign_act(ACT_INVOICE,0)==NEED_GOODS && !memcmp(&R,&refused,sizeof R));
    R.inventory[GLASS]=1;
    Realm unsigned_order=R;
    tender_quote(0,0,&quote);
    assert(quote.cash_result==OKAY && quote.left==1 && !memcmp(&R,&unsigned_order,sizeof R));
    assert(campaign_act(ACT_INVOICE,0)==OKAY);
    check_last_bell(3);
    assert(!R.inventory[GLASS] && R.act_value==quote.fee && R.act_cost==quote.station);
    assert(R.act_good==GLASS);
    printf("PASS full-shift invoice on last bell, $%u receipt, three quarters retained\n",R.act_value);
}

static void lots(void)
{
    city();
    R.supply[SALT]=12;
    R.inventory[SALT]=0;
    HRS.quarter=1;
    uint16_t turn=R.turn;
    HoursLot q;
    Realm initial=R;
    assert(hours_lot_quote(ACT_BUY_GOOD,SALT,5,&q)==OKAY && !memcmp(&R,&initial,sizeof R));
    assert(campaign_lot(ACT_BUY_GOOD,SALT,13)==NO_STOCK && !memcmp(&R,&initial,sizeof R));
    assert(campaign_lot(ACT_BUY_GOOD,SALT,5)==OKAY);
    assert(HRS.quarter==2 && R.turn==turn && R.cash==initial.cash-q.total);
    assert(R.act_cost==q.last && R.act_good==SALT && R.inventory[SALT]==5);
    assert(campaign_act(ACT_BUY_GOOD,SALT)==OKAY);
    assert(HRS.quarter==3 && R.turn==turn && R.inventory[SALT]==6);
    assert(hours_lot_quote(ACT_SELL_GOOD,SALT,6,&q)==OKAY);
    uint16_t cash=R.cash;
    R.crisis=R.clock=1;
    mine_sim.lift.hp=0;
    R.site[HOME_PIT].due=0;
    R.site[HOME_PIT].remitted=0;
    assert(campaign_lot(ACT_SELL_GOOD,SALT,6)==OKAY);
    assert(R.turn==turn+1 && !HRS.quarter && !R.clock && R.ending==DEVOURED);
    assert(R.act_value==q.last && !R.act_cost && R.act_good==SALT);
    assert(!R.inventory[SALT] && R.cash==cash+q.total);
    printf("PASS direct and dispatched lots each charge once; signed final sale $%u\n",q.total);
}

static void half_shift(void)
{
    city();
    HRS.quarter=3;
    R.inventory[CINDER]=R.inventory[SALT]=1;
    uint16_t turn=R.turn;
    assert(campaign_act(ACT_MAKE,0)==OKAY);
    assert(R.turn==turn+1 && HRS.quarter==1 && R.inventory[GLASS]==1);
    assert(R.act_cost==4u && R.act_good==GLASS);
    assert(hours_time(ACT_FUEL,HH_FUEL_ARG(RED_PIT,HH_FUEL_HAND))==2);
    assert(hours_time(ACT_FUEL,HH_FUEL_ARG(RED_PIT,HH_FUEL_LARGE))==1);
    /* An equip signature spends a quarter. Withdrawing a standing
     * instruction remains free, as does reading either quote. */
    assert(hours_time(ACT_POLICY,0)==1);
    assert(hours_time(ACT_CURATE,0)==1);
    assert(hours_time(ACT_PLEDGE,HH_BID(HOME_PIT,0))==0);
    assert(hours_time(ACT_PLAN,HOURS_PLAN_ARG(HOME_PIT,HP_NONE))==0);
    assert(R.turn==turn+1 && HRS.quarter==1);
    puts("PASS half-shift batch, coal, skills, appeals and free withdrawal quotes");
}

int main(void)
{
    travel_and_save();
    service_at_deadline();
    invoice_at_deadline();
    lots();
    half_shift();
    return 0;
}
