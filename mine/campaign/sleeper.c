#include "campaign.h"
#include "streets.h"
#include "reach.h"
#include "rail.h"
#include "tenders.h"
#ifdef MINE_HOURS
#include "hours/standing.h"
#include "hours/relics.h"
#endif

/* The three powers share the same vocabulary of goods, victories and
 * obligations. A different debtor lies beneath the mountain on each run. */
static void awaken(void)
{
    R.crisis=1;
    R.clock=28;
    R.wake_turn=R.turn;
    campaign_record(EV_WAKE,R.sleeper,R.clock);
}

void campaign_reckoning(void) MINE_BANKED
{
    if (R.ending) return;
    if (R.crisis) {
        if (R.clock && !--R.clock) {
            R.ending=DEVOURED;
            campaign_record(EV_DARK,R.sleeper,0);
        }
    } else {
        if (R.agitation<245u) R.agitation+=1u+(R.extracted>0 && R.turn%3u==0u);
        if (R.agitation>=95u && R.chartered>=4u && campaign_count(N_VOTES)>=2u) awaken();
    }
}

uint8_t campaign_toll(uint8_t route,uint8_t round) MINE_BANKED
{
    /* The warding order depends on which vein dominates this world. */
    if (round==2u) return SEAL;
    if (route==1u) return (round^(R.sleeper&1u)) ? COIL : GLASS;
    if (route==2u) return round ? R.patron : TONIC;
    return round ? ICHOR : R.sleeper;
}

uint8_t campaign_danger(void) MINE_BANKED
{
    uint8_t power=2u+(R.sleeper+R.round+R.route)%3u;
    if (R.route==2 && R.pact) --power;
    if (R.route==3 && R.agitation>=95u) --power;
#ifdef MINE_HOURS
    uint8_t ward=hours_level(HX_WARDING);
    if (ward>R.round && power>1u) --power;
    if (ward>3u+R.round && power>1u) --power;
#endif
    return power;
}

/* The Council accepts the last signed statements. An idle pit requires
 * cash surety, so credible operators can beat richer absentee owners. */
uint8_t campaign_surety_rate(void) MINE_BANKED
{
#ifdef MINE_HOURS
    uint8_t rate=hours_bank_surety(street_privilege(ST_BANK) ? 12u : 18u);
    uint8_t discount=hours_level(HX_BANKING);
    return rate>discount ? rate-discount : 1u;
#else
    return street_privilege(ST_BANK) ? 12u : 18u;
#endif
}

#ifdef MINE_HOURS
static uint8_t before_stamp(void)
#else
uint8_t campaign_surety(void) MINE_BANKED
#endif
{
    uint8_t working=0;
    for (uint8_t i=0;i<PITS;++i)
        if (R.site[i].owned && !R.site[i].known.fault) ++working;
    return working>=2u ? 0 : (2u-working)*campaign_surety_rate();
}
#ifdef MINE_HOURS
uint8_t campaign_surety(void) MINE_BANKED
{
    return hours_relic_surety(before_stamp());
}
#endif

static uint8_t coronation(void)
{
    if (R.where!=CITY || R.victory) return BAD_SITE;
    if (campaign_count(N_PITS)<2) return NEED_MINES;
    if (campaign_count(N_VOTES)<3) return NEED_VOTES;
    if (!R.inventory[SEAL]) return NEED_SEAL;
    uint8_t bond=campaign_surety();
    if (!campaign_enough(bond)) return SHORT_CASH;
    campaign_pay(bond);
#ifdef MINE_HOURS
    hours_relic_elect(before_stamp());
#endif
    R.act_cost=bond;
    R.victory=1;
    campaign_record(EV_ELECTION,CITY,campaign_count(N_VOTES));
    if (!R.crisis) awaken();
    return OKAY;
}

static uint8_t line(uint8_t route)
{
    if (R.where!=PEAK || R.route || route<1 || route>3) return BAD_SITE;
    if (!R.victory) return NOT_READY;
    if (route==2 && !R.pact) return NEED_PACT;
    R.route=route;
    R.strength=4u+campaign_count(N_KNOWN_VOTES)+(R.regent && !R.officer[R.regent-1u].dead);
#ifdef MINE_HOURS
    R.strength+=hours_level(HX_BINDING)+hours_relic_rite(route);
#endif
    R.round=0;
    return OKAY;
}

static uint8_t answer(uint8_t offer)
{
    if (R.where!=PEAK || !R.route || R.round>2u) return BAD_SITE;
    uint8_t ware=campaign_toll(R.route,R.round), power=campaign_danger();
    if (offer==0) {
        if (!R.inventory[ware]) return NEED_GOODS;
        --R.inventory[ware];
        power=power>2 ? power-2u : 0;
    } else if (offer==1) {
        if (!R.leverage) return NEED_BOOKS;
        --R.leverage;
        if (power) --power;
    } else if (offer==2) power+=2;
    else return BAD_SITE;
    R.strength=R.strength>power ? R.strength-power : 0;
    ++R.round;
    R.act_value=power;
    if (!R.strength) R.ending=DEVOURED;
    else if (R.round==3) R.ending=R.route;
    if (R.ending) campaign_record(EV_DARK,R.sleeper,R.ending);
    else campaign_next();
    return OKAY;
}

#ifdef MINE_TRIAL
typedef char ChapelPriceFits[TRIAL_CHAPEL_CAP>=1 && TRIAL_CHAPEL_CAP<=TRIAL_CHAPEL_MAX ? 1 : -1];

static uint8_t chapel_price(uint8_t visit)
{
    if (!TRIAL_ON(T_CHAPEL)) return 1u;
    uint8_t price=visit&(TRIAL_OFFERED-1u);
    if (!(visit&TRIAL_OFFERED)) ++price;
    return price>TRIAL_CHAPEL_CAP ? TRIAL_CHAPEL_CAP : price;
}

uint8_t trial_ward_price(void) MINE_BANKED
{
    return chapel_price(R.trial_chapel);
}

uint8_t trial_next_ward_price(void) MINE_BANKED
{
    return chapel_price(R.trial_chapel&(TRIAL_OFFERED-1u));
}
#endif

uint8_t campaign_ritual(uint8_t code,uint8_t arg) MINE_BANKED
{
    switch (code) {
    case ACT_PACT:
        if (R.where!=CHAPEL || arg>=SPIRITS || arg==R.sleeper) return BAD_SITE;
        if (R.pact) return ALREADY;
        if (!R.inventory[TONIC]) return NEED_GOODS;
        --R.inventory[TONIC];
        R.patron=arg;
        R.pact=1;
        if (R.agitation<230u) R.agitation+=15;
        if (R.leverage<99u) ++R.leverage;
        campaign_record(EV_PACT,arg,0);
        return OKAY;
    case ACT_WARD: {
        if (R.where!=CHAPEL || !R.crisis || R.clock>28u) return NOT_READY;
#ifdef MINE_TRIAL
        uint8_t price=trial_ward_price();
        if (R.inventory[TONIC]<price) return NEED_GOODS;
        R.inventory[TONIC]-=price;
        if (TRIAL_ON(T_CHAPEL) && !(R.trial_chapel&TRIAL_OFFERED)) {
            if (R.trial_chapel<TRIAL_CHAPEL_MAX) ++R.trial_chapel;
            R.trial_chapel|=TRIAL_OFFERED;
        }
#else
        if (!R.inventory[TONIC]) return NEED_GOODS;
        --R.inventory[TONIC];
#endif
        R.clock+=5;
#ifdef MINE_HOURS
        R.clock+=hours_level(HX_CHEMISTRY);
#endif
        return OKAY;
    }
    case ACT_STAND: return coronation();
    case ACT_RITE: return line(arg);
    case ACT_ADVANCE: return answer(arg);
    case ACT_FLEE:
        if (!R.route || R.where!=PEAK) return BAD_SITE;
        R.route=R.round=R.strength=0;
        return campaign_next();
    default: return BAD_SITE;
    }
}

#ifdef MINE_HOURS
static uint8_t settle(uint8_t code,uint8_t arg)
#else
uint8_t campaign_act(uint8_t code,uint8_t arg) MINE_BANKED
#endif
{
    if (!R.ready || R.ending || R.looking) return CLOSED;
    if (R.route && code!=ACT_ADVANCE && code!=ACT_FLEE) return CLOSED;
    if (code==ACT_INVOICE || code==ACT_SPONSOR) return tender_order(code,arg);
    R.act_cost=R.act_value=0;
    R.act_good=NONE;
#ifdef MINE_HOURS
    if (code==ACT_STUDY || code==ACT_WARRANT) return CLOSED;
    if (code==ACT_HIRE || code>=ACT_RECRUIT) return hours_act(code,arg);
#endif
    switch (code) {
    case ACT_WAIT: {
        if (!arg || arg>3u) return BAD_SITE;
        while (arg-- && !R.ending) campaign_next();
        return OKAY;
    }
    case ACT_CONNECT: case ACT_LIFT_LINE: return rail_order(code,arg);
    case ACT_BLOCK: case ACT_IMPROVE: return street_order(code,arg);
    case ACT_EXPLORE: case ACT_CHARTER: case ACT_SERVICE: return reach_order(code,arg);
    case ACT_BUY_GOOD: case ACT_SELL_GOOD: case ACT_STUDY:
    case ACT_MAKE: case ACT_AUTOMATE: case ACT_CANVASS:
    case ACT_LEND: case ACT_MERCY: case ACT_FIT:
        return campaign_economy(code,arg);
    case ACT_CREDIT: case ACT_SETTLE: case ACT_CONTRACT: case ACT_TRADE: case ACT_QUASH:
        return campaign_finance(code,arg);
    case ACT_PACT: case ACT_WARD: case ACT_STAND:
    case ACT_RITE: case ACT_ADVANCE: case ACT_FLEE:
        return campaign_ritual(code,arg);
    default: return campaign_manage(code,arg);
    }
}
#ifdef MINE_HOURS
/* The order settles on the posted terms. Only a successful signature
 * consumes time. Full-shift business, including travel, owns its clock. */
uint8_t campaign_act(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint16_t before=R.turn;
    uint8_t prior_cost=R.act_cost,prior_value=R.act_value,prior_good=R.act_good;
    uint8_t quarters=hours_time(code,arg);
    uint8_t result=settle(code,arg);
    if (result!=OKAY) {
        R.act_cost=prior_cost;
        R.act_value=prior_value;
        R.act_good=prior_good;
        return result;
    }
    hours_politics(code,arg);
    if (R.turn==before) hours_spend_time(quarters);
    HRS.last_code=code;
    HRS.last_arg=arg;
    return OKAY;
}
#endif
