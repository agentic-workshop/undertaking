/* Full campaigns use the same opening, legal-order receipts and per-shift
 * observer as the paired balance trials. Extend the observer at the link
 * boundary so trips, field time and paid signatures share the crisis clock. */
#define main balance_edition_main
#define campaign_next balance_observed_next
#include "../balance/model.c"
#undef campaign_next
#undef main
#include "rail.h"
#include "regional.h"
#include "relics.h"
#include "socket.h"
#include "tenders.h"

enum Profession { MINER, INDUSTRIALIST, OFFICIAL, INVESTIGATOR, PROFESSIONS };
enum PlayStyle { PREPARED, LEAN, WALK_AWAY, TIMED_FREIGHT, PRESS_ON, PROFESSION_STYLES };
enum Pace { LIMIT=152, CASH_KEEP=12 };
static const char *const professions[]={"miner","industrialist","official","investigator"};
static const char *const styles[]={"prepared","lean","walk-away","timed-freight","press-on"};

typedef struct {
    unsigned kind, style, rite, focus_at, vote_goal_at, election_at, summit_at, first_ship_at;
    unsigned wake_cash, wake_votes, wake_pits, wake_productive, wake_goods;
    unsigned election_cash, bond, election_clock, election_pits, election_productive;
    unsigned summit_clock, prep_at, start_resolve, answer_count, offers_goods, offers_favours, offers_empty;
    unsigned wardings, extra_shifts, waits_supply, blocked_supply, lost_service, pit_shifts_productive;
    unsigned shipments, ship_receipts, ship_outlay, rail_outlay, ruined, deferred_shifts;
    unsigned reserve_tonic, pact_at, remedy_trips, end_fine, court_fees, min_clock;
    unsigned role_blocked, relief_blocked, stock_spend, award_at, land_outlay, loan_collected, pit_debt;
    unsigned decision_at, decision_clock, decision_cash, decision_where, decision_tonic;
    uint16_t last_producing[PITS];
    const char *stop;
} Career;
static Career career;

static unsigned producing(void)
{
    unsigned result=0;
    for (uint8_t i=0;i<PITS;++i)
        result+=R.site[i].owned && career.last_producing[i] &&
            R.turn-career.last_producing[i]<=4u;
    return result;
}

uint8_t campaign_next(void)
{
    uint16_t old_earned[PITS],turn=R.turn;
    unsigned awake=R.crisis;
    for (uint8_t i=0;i<PITS;++i) old_earned[i]=R.site[i].earned;
    uint8_t result=balance_observed_next();
    if (result!=OKAY) return result;
    assert(R.turn==turn+1u);
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        if (R.site[i].earned>old_earned[i]) {
            career.last_producing[i]=R.turn;
            ++career.pit_shifts_productive;
        }
        career.lost_service+=R.site[i].fault!=CLEAR;
    }
    if (R.crisis && R.clock<career.min_clock) career.min_clock=R.clock;
    if (R.crisis && !awake) {
        career.wake_cash=R.cash;
        career.wake_votes=campaign_count(N_VOTES);
        career.wake_pits=campaign_count(N_PITS);
        career.wake_productive=producing();
        career.wake_goods=R.inventory[SEAL];
    }
    return result;
}

static int try_order(uint8_t code,uint8_t arg)
{
    unsigned before=R.clock,turn=R.turn,value=R.victory,cost=R.expenses,awake=R.crisis;
    unsigned receipt=R.receipts;
    unsigned result=order(code,arg);
    if (result!=OKAY) return 0;
    if (!value && R.victory) {
        career.election_at=now();
        career.election_clock=R.clock;
        career.election_cash=R.cash;
        career.election_pits=campaign_count(N_PITS);
        career.election_productive=producing();
        career.bond=R.act_cost;
        if (!awake) {
            career.wake_cash=R.cash;
            career.wake_votes=campaign_count(N_VOTES);
            career.wake_pits=campaign_count(N_PITS);
            career.wake_productive=producing();
            career.wake_goods=R.inventory[SEAL];
        }
    }
    if (code==ACT_WARD || (code==ACT_RELIC && arg==HR_STILL_CLOCK)) {
        unsigned gain=R.clock+R.turn-turn-before;
        assert(gain>0 && gain<=10u);
        career.extra_shifts+=gain;
        if (code==ACT_WARD) ++career.wardings;
    }
    if (code==ACT_PORT || code==ACT_INVOICE || code==ACT_SPONSOR || code==ACT_CONTRACT) {
        ++career.shipments;
        if (career.first_ship_at==NEVER) career.first_ship_at=now();
        career.ship_receipts+=R.act_value;
        career.ship_outlay+=code==ACT_PORT ? R.act_cost : 0;
        assert(R.receipts>=receipt+R.act_value);
    }
    if (code==ACT_PACT) career.pact_at=now();
    if (code==ACT_BLOCK || code==ACT_CONNECT || code==ACT_FIT) career.land_outlay+=R.act_cost;
    if (code==ACT_CONNECT) career.rail_outlay+=R.act_cost;
    if (code==ACT_FAVOUR || code==ACT_LEND) {
        unsigned charge=R.act_cost;
        assert(R.expenses>=cost+charge);
        career.court_fees+=charge;
    }
    return 1;
}

/* Request each available lot at its live terms. A one-unit shelf can
 * satisfy a two-unit need on successive market days. */
static int market_buy(uint8_t good,uint8_t quantity,unsigned limit)
{
    if (R.inventory[good]>=quantity) return 1;
    if (!go(CITY)) return 0;
    unsigned start=R.turn;
    while (live() && R.inventory[good]<quantity && R.turn-start<limit) {
        if (R.crisis && R.clock<=4u) break;
        uint8_t n=quantity-R.inventory[good];
        if (n>R.supply[good]) n=R.supply[good];
        if (!n) {
            ++career.waits_supply;
            if (!try_order(ACT_WORK,0)) break;
            continue;
        }
        HoursLot quote;
        unsigned check=hours_lot_quote(ACT_BUY_GOOD,good,n,&quote);
        if (check==SHORT_CASH || (check==OKAY && R.cash<quote.total)) {
            if (!try_order(ACT_WORK,0)) break;
            continue;
        }
        if (check!=OKAY || act(ACT_BUY_GOOD,good,n)!=OKAY) break;
        career.stock_spend+=quote.total;
    }
    if (R.inventory[good]<quantity) ++career.blocked_supply;
    return R.inventory[good]>=quantity && live();
}

static int peace(uint8_t ward,unsigned votes)
{
    uint8_t site=DISTRICT+ward;
    if (!buy_title(site)) return 0;
    for (unsigned tries=0;tries<9u && live();++tries) {
        if (R.site[site].known.fault) {
            if (!funds(campaign_bill(site)+run.reserve) || !try_order(ACT_REPAIR,site)) break;
        } else if (R.votes[ward]>=votes) return 1;
        else if (R.leverage && R.votes[ward]<=3u) {
            if (!try_order(ACT_MERCY,ward)) break;
        } else if (!funds(campaign_canvass_price(ward)+run.reserve) || !try_order(ACT_CANVASS,ward)) break;
    }
    return live() && R.votes[ward]>=votes && !R.site[site].known.fault;
}

static unsigned hire(uint8_t vocation)
{
    uint8_t candidate=NONE;
    int best=-100;
    for (uint8_t i=0;i<HOURS_CANDIDATES;++i) {
        if (hours_candidate_vocation(i)!=vocation || hours_candidate_signed(i)) continue;
        int utility=4*(int)hours_candidate_grade(i)-(int)hours_candidate_fee(i)/2;
        if (utility>best) {
            best=utility;
            candidate=i;
        }
    }
    if (candidate==NONE || !funds(hours_candidate_fee(candidate)+run.reserve) ||
        !try_order(ACT_RECRUIT,candidate)) return 0;
    return R.act_value;
}

static void finance(unsigned credit)
{
    if (go(CITY) && !R.debt && credit && !R.borrowed && try_order(ACT_CREDIT,1))
        career.loan_collected=R.act_value;
}

static int ward_repair(uint8_t ward)
{
    uint8_t id=DISTRICT+ward;
    return !R.site[id].known.fault ||
        (R.site[id].owned && funds(campaign_bill(id)+run.reserve) && try_order(ACT_REPAIR,id));
}

static int batch(uint8_t ward)
{
    return live() && go(CITY) && ward_repair(ward) &&
        market_buy(campaign_supplies(GLASS+ward,0),1,3) &&
        market_buy(campaign_supplies(GLASS+ward,1),1,3) &&
        funds(run.reserve+4u) && try_order(ACT_MAKE,ward);
}

static void dispatch_freight(uint8_t ward)
{
    if (!live() || !go(CITY) || R.inventory[GLASS+ward]<2u) return;
    unsigned limit=career.style==TIMED_FREIGHT ? 16u : 4u;
    for (unsigned attempt=0;live() && attempt<limit;++attempt) {
        HoursPortQuote port;
        hours_region_quote(ward,0,&port);
        if (port.result==OKAY) {
            try_order(ACT_PORT,HOURS_PORT_ARG(ward,0,port.station));
            return;
        }
        if (port.result!=NOT_READY || port.station>=STATIONS) return;
        uint8_t pair=rail_pair(CITY,port.station);
        RailQuote quote;
        if (!rail_quote(pair,&quote) || rail_linked(CITY,port.station)) break;
        if (career.style==TIMED_FREIGHT) {
            if (port.left<2u || R.cash<quote.price+run.reserve) {
                if (!try_order(ACT_WORK,0)) break;
                continue;
            }
            if (!try_order(ACT_CONNECT,pair)) break;
            hours_region_quote(ward,0,&port);
            if (port.result==OKAY) try_order(ACT_PORT,HOURS_PORT_ARG(ward,0,port.station));
            return;
        }
        if (!funds(quote.price+run.reserve) || !try_order(ACT_CONNECT,pair)) break;
    }
}

static int contact(uint8_t faction)
{
    if (!go(faction==HF_CHAPEL ? CHAPEL : CITY)) return 0;
    HoursFavour quote;
    hours_favour_quote(faction,&quote);
    if (quote.wait || !funds(quote.cash+run.reserve)) return 0;
    if (quote.good!=NONE && !market_buy(quote.good,1,4)) return 0;
    if (!go(faction==HF_CHAPEL ? CHAPEL : CITY)) return 0;
    return try_order(ACT_FAVOUR,faction);
}

static int prepared(void);

static void miner(void)
{
    field(HOME_PIT,3u*FIELD_TICKS);
    if (sim_investment_cash()) try_order(ACT_WITHDRAW,HOME_PIT);
    if (!buy_title(RED_PIT)) return;
    career.focus_at=now();
    if (prepared()) {
        for (uint8_t pit=0;pit<2u && live();++pit) try_order(ACT_PLEDGE,HH_BID(pit,2));
        study(HX_SURVEY);
        study(HX_BOILERS);
        coal_mandate(RED_PIT);
    }
    if (go(CITY)) sell_sample();
    if (prepared() && !R.crisis && R.turn<27u && R.cash>=46u) {
        if (R.site[HOME_PIT].known.fault) restore_mine(HOME_PIT);
        if (R.site[RED_PIT].known.fault && R.turn<32u) restore_mine(RED_PIT);
        if (R.site[HOME_PIT].known.fault==DRY && R.turn<34u) {
            coal_mandate(HOME_PIT);
            if (live()) work();
        }
    }
}

static void industrialist(void)
{
    finance(prepared());
    if (!buy_title(DISTRICT+HF_GLASS)) return;
    study(HX_METALLURGY);
    if (batch(HF_GLASS) && funds(run.reserve+16u)) try_order(ACT_FIT,TWIN_MOULD);
    for (unsigned i=0;i<4u && live();++i)
        if (!batch(HF_GLASS)) break;
    if (R.crafted) career.focus_at=now();
    if (prepared()) dispatch_freight(HF_GLASS);
    if (R.where==CITY && R.inventory[GLASS]>2u)
        act(ACT_SELL_GOOD,GLASS,R.inventory[GLASS]-2u);
    if (prepared() && go(CITY)) study(HX_LOGISTICS);
    buy_title(RED_PIT);
}

static void official(void)
{
    finance(prepared());
    if (!buy_title(DISTRICT+HF_GLASS)) return;
    if (prepared()) {
        unsigned seat=hire(HV_WARD);
        if (seat) try_order(ACT_ASSIGN,HOURS_ASSIGN(CITY_COUNCIL,seat));
        contact(HF_UNION);
        if (funds(26u+run.reserve)) try_order(ACT_LEND,HF_GLASS);
    }
    if (peace(HF_GLASS,4)) career.focus_at=now();
    if (prepared()) {
        if (R.cash>=22u) study(HX_DIPLOMACY);
        if (R.leverage<2u) contact(HF_BANK);
    }
    buy_title(RED_PIT);
}

static void investigator(void)
{
    if (!go(CITY)) return;
    if (prepared()) study(HX_ARCHIVES);
    if (dossier(0,0)) {
        career.focus_at=now();
        if (prepared()) dossier(1,1);
    }
    if (live() && !R.crisis && dossier(18,0)) career.award_at=now();
    buy_title(RED_PIT);
}

static int prepared(void)
{
    return career.style!=LEAN;
}

static int respite(unsigned needed)
{
    if (!R.crisis || R.clock>needed) return 1;
    if (!prepared() || career.wardings>=2u) return 0;
    unsigned use_clock=hours_relic(HR_STILL_CLOCK) && !hours_relic_used(HR_STILL_CLOCK);
    unsigned need=trial_next_ward_price();
    if (!use_clock && R.inventory[TONIC]<need &&
        (R.where!=CITY || !market_buy(TONIC,need,2u))) {
        ++career.relief_blocked;
        return 0;
    }
    uint8_t chapel=campaign_turns(R.home,R.posts[CHAPEL]);
    if (R.clock<=chapel+1u || !go(CHAPEL)) {
        ++career.relief_blocked;
        return 0;
    }
    ++career.remedy_trips;
    if (use_clock && try_order(ACT_RELIC,HR_STILL_CLOCK)) return live();
    if (R.inventory[TONIC]>=trial_ward_price() && try_order(ACT_WARD,0)) return live();
    ++career.relief_blocked;
    return 0;
}

static int election(void)
{
    if (!buy_title(RED_PIT) || !go(CITY)) return 0;
    if (!study(HX_METALLURGY) || !market_buy(SEAL,1,22u)) {
        career.stop="election-seal";
        return 0;
    }
    if (prepared()) {
        if (career.rite==USURPED) {
            if (career.style==TIMED_FREIGHT) market_buy(TONIC,2,12u);
            else market_buy(TONIC,3,4u);
        }
        else market_buy(TONIC,1,4u);
        if (career.rite==SEALED) {
            market_buy(GLASS,1,4u);
            market_buy(COIL,1,4u);
        }
        career.reserve_tonic=R.inventory[TONIC];
    }
    static const uint8_t wards[]={HF_GLASS,HF_PHYSIC,HF_ENGINE};
    unsigned desired=prepared() ? 4u : 3u;
    for (unsigned cycle=0;cycle<8u && live();++cycle) {
        if (R.crisis && R.clock<=8u && !respite(8u)) {
            career.stop="vote-deadline";
            return 0;
        }
        if (!go(CITY)) break;
        for (unsigned i=0;i<sizeof wards && live() && campaign_count(N_VOTES)<3u;++i)
            peace(wards[(i+cycle)%3u],desired);
        if (campaign_count(N_VOTES)<3u) continue;
        if (career.vote_goal_at==NEVER) career.vote_goal_at=now();
        unsigned bond=campaign_surety();
        if (!funds(bond)) break;
        if (try_order(ACT_STAND,0)) return 1;
    }
    career.stop="votes";
    return 0;
}

static int pact(void)
{
    if (career.rite!=USURPED || R.pact) return 1;
    assert(R.crisis);
    if (!market_buy(TONIC,2u,4u) || !go(CHAPEL)) return 0;
    uint8_t selected=NONE;
    for (uint8_t i=0;i<SPIRITS;++i) {
        if (i==R.sleeper) continue;
        if (selected==NONE || R.inventory[i]>R.inventory[selected]) selected=i;
    }
    assert(selected<SPIRITS);
    return try_order(ACT_PACT,selected);
}

static int prepare_summit(void)
{
    if (!pact()) { career.stop="pact"; return 0; }
    if (prepared() && R.crisis && R.clock>15u) study(HX_BINDING);
    if (career.kind==OFFICIAL && prepared() && R.cash>=65u && R.clock>12u) study(HX_WARDING);
    unsigned required[GOODS]={0};
    for (uint8_t round=0;round<3u;++round) ++required[campaign_toll(career.rite,round)];
    unsigned missing=0;
    for (uint8_t good=0;good<GOODS;++good) {
        if (required[good]>R.inventory[good] &&
            !market_buy(good,(uint8_t)required[good],prepared() ? 6u : 3u)) ++missing;
    }
    if (missing) career.stop="toll-goods";
    if (!live()) return 0;
    if (prepared() && R.crisis && R.clock<=9u) respite(9u);
    career.prep_at=now();
    return live();
}

static int summit(void)
{
    unsigned travel_cost=campaign_turns(R.home,R.posts[PEAK]);
    if (R.clock<=travel_cost+2u) {
        respite(travel_cost+2u);
        travel_cost=campaign_turns(R.home,R.posts[PEAK]);
        if (R.clock<=travel_cost+2u) {
            career.stop="summit-road";
            return 0;
        }
    }
    if (!go(PEAK) || !try_order(ACT_RITE,career.rite)) {
        career.stop="rite";
        return 0;
    }
    career.summit_at=now();
    career.summit_clock=R.clock;
    career.start_resolve=R.strength;
    while (live() && R.round<3u) {
        unsigned arg=R.inventory[campaign_toll(R.route,R.round)] ? 0u : R.leverage ? 1u : 2u;
        if (!try_order(ACT_ADVANCE,arg)) break;
        ++career.answer_count;
        if (!arg) ++career.offers_goods;
        else if (arg==1u) ++career.offers_favours;
        else ++career.offers_empty;
    }
    if (R.ending==career.rite) return 1;
    career.stop=R.strength ? "summit-clock" : "resolve";
    return 0;
}

static void finish(void)
{
    if (!live()) { career.stop="opening-cutoff"; return; }
    if (!election()) return;
    if (career.style==WALK_AWAY) {
        career.stop="ignored-crisis";
        return;
    }
    if (career.style==PRESS_ON) {
        unsigned after=R.turn;
        while (live() && R.clock>7u) {
            if (!try_order(ACT_WORK,0)) break;
        }
        career.deferred_shifts=R.turn-after;
        if (live()) respite(7u);
    }
    if (prepare_summit() && summit()) career.stop="victory";
}

#define CAMPAIGN_FIELDS(M) \
    M(focus_at) M(award_at) M(vote_goal_at) M(election_at) M(summit_at) M(first_ship_at) M(prep_at) M(pact_at) \
    M(wake_cash) M(wake_votes) M(wake_pits) M(wake_productive) M(wake_goods) \
    M(election_cash) M(bond) M(election_clock) M(election_pits) M(election_productive) \
    M(summit_clock) M(start_resolve) M(answer_count) M(offers_goods) M(offers_favours) M(offers_empty) \
    M(wardings) M(extra_shifts) M(waits_supply) M(blocked_supply) M(lost_service) M(pit_shifts_productive) \
    M(shipments) M(ship_receipts) M(ship_outlay) M(land_outlay) M(rail_outlay) M(stock_spend) M(loan_collected) \
    M(reserve_tonic) M(remedy_trips) M(end_fine) M(court_fees) M(min_clock) M(deferred_shifts) M(ruined) M(pit_debt) \
    M(role_blocked) M(relief_blocked) \
    M(decision_at) M(decision_clock) M(decision_cash) M(decision_where) M(decision_tonic)

#define SHARED_FIELDS(M) \
    M(opening_ticks) M(field_ticks) M(city_at) M(red_at) M(red_ore_at) M(vote_at) M(awake_at) M(case_at) M(case_closed_at) \
    M(cash) M(receipts) M(expenses) M(pending_cash) M(pending_goods) M(work) M(work_pay) \
    M(wages) M(idle_pay) M(fuel_spend) M(fuel_orders) M(auto_deliveries) M(cold_turns) M(arrears_turns) \
    M(pit_cash) M(pit_reserve_min) M(under_reserve) M(plan_spend) M(lease_spend) M(service_spend) \
    M(pit_incident_cost) M(incident_stops) M(officer_loss) M(hidden_fault) M(mine_repair_spend) \
    M(debt_spend) M(debt_end) M(debt_breaches) M(actions) M(interventions) M(intervention_quarters) \
    M(crew_spend) M(tech_spend) M(case_spend) M(vote_spend) M(repairs) M(wares_spend) \
    M(ore_gross) M(extracted) M(crafted) M(cases) M(votes) M(pits) M(wards) \
    M(raw_inventory) M(refined_inventory) M(sale_receipts) M(sale_units)

static void report(void)
{
    unsigned margin_cost=run.wages+run.fuel_spend+run.pit_incident_cost+run.mine_repair_spend+house.paid;
    int margin=(int)run.ore_gross-(int)margin_cost;
    printf("%u,%u,%u,%s,%s,%s,%u,%u,%u,%u,%u,%u,%d,%u,%" PRIu32,
           run.seed,R.map,R.sleeper,professions[career.kind],styles[career.style],career.stop,
           career.rite,R.ending,now(),R.clock,producing(),R.strength,margin,hours_sane(),run.fingerprint);
    printf(",%u,%u,%u",R.wake_turn,R.borrowed,house.balance);
#define LATE(name) printf(",%u",career.name);
    CAMPAIGN_FIELDS(LATE)
#undef LATE
#define COMMON(name) printf(",%u",run.name);
    SHARED_FIELDS(COMMON)
#undef COMMON
    putchar('\n');
}

static void career_run(unsigned seed,unsigned kind,unsigned style,unsigned trace)
{
    memset(&career,0,sizeof career);
    memset(&run,0,sizeof run);
    career.kind=kind;
    career.style=style;
    career.rite=kind==INDUSTRIALIST ? USURPED : kind==INVESTIGATOR ? ASCENDED : SEALED;
    career.focus_at=career.election_at=career.vote_goal_at=career.summit_at=career.first_ship_at=NEVER;
    career.prep_at=career.pact_at=career.award_at=NEVER;
    career.min_clock=28u;
    career.stop="opening";
    run.seed=seed;
    run.policy=kind==MINER ? MINE : CITY_FIRST;
    run.reserve=CASH_KEEP;
    run.trace=trace;
    run.horizon=LIMIT;
    run.fuel_policy=PLEDGE;
    run.city_at=run.red_visit_at=run.red_at=run.red_ore_at=run.vote_at=run.case_at=NEVER;
    run.awake_at=run.first_stop=run.notice_at=run.response_at=run.home_restart_at=NEVER;
    run.first_arrears=run.first_cold=run.case_closed_at=NEVER;
    if (trace)
        fprintf(stderr,"deed=%04X profession=%s strategy=%s\n",seed,professions[kind],styles[style]);
    opening(seed);
    static void (*const careers[PROFESSIONS])(void)={miner,industrialist,official,investigator};
    careers[kind]();
    if (career.focus_at==NEVER) ++career.role_blocked;
    finish();
    career.decision_at=now();
    career.decision_clock=R.clock;
    career.decision_cash=R.cash;
    career.decision_where=R.where;
    career.decision_tonic=R.inventory[TONIC];
    while (live() && R.crisis && !R.ending && !R.route) {
        if (!try_order(ACT_WAIT,1)) break;
    }
    career.end_fine=R.fine;
    for (uint8_t i=0;i<TITLES;++i)
        career.ruined+=R.site[i].owned && (R.site[i].fault==RUIN || R.site[i].fault==FALLEN);
    for (uint8_t i=0;i<PITS;++i)
        if (R.site[i].owned) career.pit_debt+=pit_sim(i)->debt;
    assert(run.actions<1800u && run.closing==R.turn);
    assert(R.cash+R.expenses==run.start_cash+R.receipts);
    if (R.crisis) assert(R.clock+R.turn==R.wake_turn+28u+career.extra_shifts);
    if (R.ending==career.rite)
        assert(career.answer_count==3u && career.election_at!=NEVER && career.summit_at!=NEVER);
    save_end();
    report();
}

int main(void)
{
    fputs("seed,chart,spirit,profession,style,stop,desired_ending,ending,end_age,clock,productive_pits,resolve,mine_margin,sane,fingerprint,wake_turn,borrowed,founding_balance",stdout);
#define COLUMN(name) fputs("," #name,stdout);
    CAMPAIGN_FIELDS(COLUMN)
    SHARED_FIELDS(COLUMN)
#undef COLUMN
    putchar('\n');
    unsigned seed,kind,style,trace;
    while (scanf("%u %u %u %u",&seed,&kind,&style,&trace)==4) {
        assert(seed<=65535u && kind<PROFESSIONS && style<PROFESSION_STYLES);
        career_run(seed,kind,style,trace);
        fflush(stdout);
    }
    return !feof(stdin);
}
