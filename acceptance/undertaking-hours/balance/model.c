/* Host play against the production House of Hours model. Production
 * campaign_next is renamed at link time to observe every closing shift. */
#include "album.h"
#include "cases.h"
#include "fuel.h"
#include "leaders.h"
#include "market.h"
#include "orders.h"
#include "research.h"
#include "risk.h"
#include "standing.h"
#include "ui.h"
#include "workers.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

Album album;

enum Policy { MINE, CITY_FIRST, IGNORE, IDLE };
enum FuelPolicy { BUY_SMALL, BUY_BULK, STANDING, PLEDGE };
enum ModelOption { TRACE=1, RESCUE_DEPOSIT=2 };
enum { NEVER=9999, REPAIR_WINDOW=8, HORIZON=56 };
static const char *const policies[]={"mine","city","ignore","idle"};
static const char *const fuel_policies[]={"small","bulk","standing","pledge"};

#define METRICS(M) \
    M(start_cash) M(start_till) M(start_balance) M(opening_ticks) M(field_ticks) \
    M(city_at) M(red_visit_at) M(red_at) M(red_ore_at) M(vote_at) M(case_at) M(awake_at) \
    M(city_field_ticks) M(red_field_ticks) M(cold_below_floor) M(actions) M(interventions) M(reads) \
    M(intervention_quarters) M(work) M(work_home) M(work_city) M(work_pay) M(travel) M(travel_shifts) M(wait_shifts) \
    M(borrowed) M(debt_spend) M(debt_end) M(debt_breaches) M(cash_min) M(cash_at_city) M(cash_at_red) \
    M(lease_spend) M(service_spend) M(plan_spend) M(crew_spend) M(fuel_spend) \
    M(tech_spend) M(vote_spend) M(case_spend) M(wares_spend) M(other_spend) M(automatic_spend) \
    M(cash) M(receipts) M(expenses) M(pending_cash) M(pending_turns) M(pending_max) \
    M(pending_goods) M(sale_receipts) M(sale_units) M(extracted) M(crafted) M(ore_gross) \
    M(home_ore) M(red_ore) M(pit_cash) M(pit_reserve_min) M(under_reserve) \
    M(wages) M(arrears_turns) M(first_arrears) M(fuel_units) M(fuel_mined) M(fuel_bought) \
    M(fuel_hand) M(fuel_reserve) M(cold_turns) M(first_cold) M(idle_pay) M(unposted_pay) \
    M(fuel_orders) M(fuel_no_face) M(auto_deliveries) M(auto_price_holds) M(auto_floor_holds) \
    M(market_stockout) M(founding_paid) M(mine_repair_spend) \
    M(risk_resets) M(pit_incident_cost) M(incident_stops) M(dark) M(wilds) M(politics) M(crime) \
    M(hidden_fault) M(known_fault) M(notice_at) M(notice_absence) M(first_stop) M(officer_loss) \
    M(response_at) M(home_restart_at) M(home_dark_for) M(attempt_rescue) M(rescued) M(rescue_work) M(rescue_spend) \
    M(no_room) M(no_stock) M(short_cash) M(plan_fuel) M(plan_reserve) M(plan_tech) M(plan_risk) \
    M(repairs) M(plans) M(patents) M(audiences) M(cases) M(case_steps) M(votes) \
    M(wards) M(pits) M(clear_pits) M(productive_pits) M(holds_working) M(case_closed_at) \
    M(union_standing) M(glass_standing) M(bank_standing) M(chapel_standing) \
    M(raw_inventory) M(refined_inventory) M(raw_shelf) M(refined_shelf) M(signatures) M(settled)

typedef struct {
#define MEMBER(name) unsigned name;
    METRICS(MEMBER)
#undef MEMBER
    unsigned policy, credit, seed, horizon, reserve, trace, closing, fuel_policy;
    unsigned doctrine, auto_coal_enabled, rescue_deposit, rescuing;
    unsigned last_home_unit_turn, last_red_unit_turn;
    uint32_t fingerprint;
} Trial;
static Trial run;

static unsigned now(void)
{
    return 4u*R.turn+HRS.quarter;
}

static const SimState *pit_sim(uint8_t id)
{
    return id==R.active ? &mine_sim : &PIT(id).sim;
}

static unsigned pending_cash(void)
{
    unsigned total=0;
    for (uint8_t i=0;i<TITLES;++i) total+=R.site[i].bag+R.site[i].remitted;
    return total;
}

static unsigned pit_wages(void)
{
    unsigned total=0;
    for (uint8_t i=0;i<PITS;++i)
        if (R.site[i].owned) total+=pit_sim(i)->wages_paid;
    return total;
}

static unsigned pit_expenses(void)
{
    unsigned total=0;
    for (uint8_t i=0;i<PITS;++i)
        if (R.site[i].owned) total+=pit_sim(i)->spent;
    return total;
}

static unsigned bit_notice(void)
{
    return R.site[HOME_PIT].known.fault;
}

static unsigned hot(uint8_t id)
{
    const SimState *s=pit_sim(id);
    for (uint8_t i=0;i<s->machine_count;++i)
        if (s->machines[i].kind==B_BOILER && s->machines[i].hp && s->machines[i].timer) return 1;
    return 0;
}

static void checkpoint(void)
{
    if (R.cash<run.cash_min) run.cash_min=R.cash;
    unsigned pending=pending_cash();
    if (pending>run.pending_max) run.pending_max=pending;
    if (R.where==CITY && run.city_at==NEVER) {
        run.city_at=now();
        run.city_field_ticks=run.opening_ticks+run.field_ticks;
        run.cash_at_city=R.cash;
    }
    if (R.where==RED_PIT && run.red_visit_at==NEVER) run.red_visit_at=now();
    if (R.site[RED_PIT].owned && run.red_at==NEVER) {
        run.red_at=now();
        run.red_field_ticks=run.opening_ticks+run.field_ticks;
        run.cash_at_red=R.cash;
    }
    if (R.site[RED_PIT].earned && run.red_ore_at==NEVER) run.red_ore_at=now();
    if (campaign_count(N_VOTES) && run.vote_at==NEVER) run.vote_at=now();
    if (R.crisis && run.awake_at==NEVER) run.awake_at=now();
    if (bit_notice() && run.notice_at==NEVER) run.notice_at=now();
}

/* Prototype of a steward's standing cash order, confined to these
 * trials. The signed fuel lot runs before the next production close, at
 * today's market price. It posts neither credit nor an owner quarter. */
static void standing_fuel(void)
{
    if (run.fuel_policy!=STANDING || !run.auto_coal_enabled || R.looking || R.ending) return;
    for (uint8_t id=0;id<PITS;++id) {
        if (!R.site[id].owned || R.site[id].fault || !hours_crew_posted(id) ||
            HRS.crew[id].bunker>2u) continue;
        if (id==HOME_PIT && run.policy==IGNORE && R.site[id].known.fault) continue;
        uint8_t price=hours_fuel_price();
        if (price>2u) {
            ++run.auto_price_holds;
            continue;
        }
        if (R.cash<run.reserve+4u*price) {
            ++run.auto_floor_holds;
            continue;
        }
        uint8_t cost=R.act_cost, value=R.act_value, good=R.act_good;
        assert(hours_fuel_order(HH_FUEL_ARG(id,HH_FUEL_SMALL))==OKAY);
        assert(R.act_cost==4u*price && R.act_value==4u && R.cash>=run.reserve);
        ++run.auto_deliveries;
        run.fuel_bought+=R.act_value;
        run.fuel_spend+=R.act_cost;
        R.act_cost=cost;
        R.act_value=value;
        R.act_good=good;
    }
}

/* Observe the production close, including closes inside a trip. */
uint8_t observed_campaign_next(void);
uint8_t campaign_next(void)
{
    standing_fuel();
    unsigned cash=R.cash, expenses=R.expenses, receipts=R.receipts, debt=R.debt;
    unsigned wages=pit_wages(), spent=pit_expenses(), fault[TITLES], timer[TITLES];
    unsigned earned[PITS], bunker[PITS], usage[PITS], gang_wages[PITS], plan_spend[PITS], auto_lots[PITS];
    unsigned auto_spend=HRS.spare[6]+256u*HRS.spare[7];
    for (uint8_t i=0;i<TITLES;++i) {
        fault[i]=R.site[i].fault;
        timer[i]=R.site[i].timer;
    }
    for (uint8_t i=0;i<PITS;++i) {
        earned[i]=R.site[i].earned;
        bunker[i]=HRS.crew[i].bunker;
        usage[i]=HRS.crew[i].usage;
        gang_wages[i]=pit_sim(i)->wages_paid;
        plan_spend[i]=HRS.plan[i].spent;
        auto_lots[i]=HRS.spare[i];
    }
    uint8_t result=observed_campaign_next();
    if (result!=OKAY) return result;
    ++run.closing;
    assert(R.cash+R.expenses+receipts==cash+expenses+R.receipts);
    unsigned repayments=debt>R.debt ? debt-R.debt : 0;
    /* Foreclosed Marquis votes can extinguish a debt without a debit.
     * The tested financing is Bank instalments only. */
    run.debt_spend+=repayments;
    unsigned plan_outlay=0;
    for (uint8_t i=0;i<PITS;++i)
        if (HRS.plan[i].spent>plan_spend[i]) plan_outlay+=HRS.plan[i].spent-plan_spend[i];
    run.plan_spend+=plan_outlay;
    unsigned auto_outlay=HRS.spare[6]+256u*HRS.spare[7]-auto_spend;
    if (auto_outlay) {
        unsigned quoted=0;
        for (uint8_t i=0;i<PITS;++i) {
            unsigned deliveries=HRS.spare[i]-auto_lots[i];
            assert(deliveries<=1u);
            if (!deliveries) continue;
            unsigned price=HRS.spare[i+3u];
            assert(price && price<=HRS.crew[i].rule);
            quoted+=4u*price;
        }
        assert(quoted==auto_outlay && cash>=12u+auto_outlay);
    }
    run.fuel_spend+=auto_outlay;
    assert(R.expenses>=expenses+repayments+plan_outlay+auto_outlay);
    run.automatic_spend+=R.expenses-expenses-repayments-plan_outlay-auto_outlay;
    if (debt && R.debt>debt) ++run.debt_breaches;
    if (R.cash<run.cash_min) run.cash_min=R.cash;
    run.wages+=pit_wages()-wages;
    run.pit_incident_cost+=pit_expenses()-spent;
    run.pending_turns+=pending_cash()!=0;
    for (uint8_t i=0;i<TITLES;++i) {
        const Holding *h=&R.site[i];
        if (!h->owned) continue;
        assert(h->known.tick<=R.turn);
        if (h->due) assert(h->known.tick<=h->letter.tick && h->letter.tick<=R.turn);
        if (!fault[i] && h->fault && h->fault!=DRY && h->fault!=STRIKE) {
            ++run.incident_stops;
            unsigned hazard=hours_hazard(i,0);
            if (hazard==NONE && h->known.tick==R.turn) hazard=hours_hazard(i,1);
            if (hazard==HZ_DARK) ++run.dark;
            if (hazard==HZ_WILDS) ++run.wilds;
            if (hazard==HZ_POLITICS) ++run.politics;
            if (hazard==HZ_CRIME) ++run.crime;
        }
        if (h->timer>timer[i]+1u && !(R.looking && i==R.active)) ++run.risk_resets;
        if (h->fault && !h->known.fault) ++run.hidden_fault;
        if (h->known.fault) ++run.known_fault;
        if (h->fault && !fault[i] && i==HOME_PIT && run.first_stop==NEVER) {
            run.first_stop=R.turn;
        }
        if (i>=PITS) continue;
        const HoursCrew *c=&HRS.crew[i];
        const SimState *s=pit_sim(i);
        if (s->cash<run.pit_reserve_min) run.pit_reserve_min=s->cash;
        if (s->cash<SHIFT_RESERVE) ++run.under_reserve;
        if (s->debt) {
            ++run.arrears_turns;
            if (run.first_arrears==NEVER) run.first_arrears=R.turn;
        }
        if (HRS.crew[i].hands && !h->fault && !c->bunker && !hot(i) && h->earned==earned[i]) {
            ++run.cold_turns;
            if (s->cash<SHIFT_RESERVE) ++run.cold_below_floor;
            if (run.first_cold==NEVER) run.first_cold=R.turn;
        }
        if (!(R.looking && i==R.active)) {
            unsigned paid=s->wages_paid-gang_wages[i];
            if (h->earned==earned[i]) run.idle_pay+=paid;
            if (!hours_crew_posted(i)) run.unposted_pay+=paid;
            unsigned consumed=c->usage-usage[i];
            run.fuel_units+=consumed;
            /* Once the journal's cumulative meter saturates, only the
             * observed stock fall gives a lower bound on use. */
            if (c->usage==255u && !consumed && bunker[i]>c->bunker) {
                consumed=bunker[i]-c->bunker;
                run.fuel_units+=consumed;
            }
            unsigned deliveries=HRS.spare[i]-auto_lots[i];
            unsigned delivered=4u*deliveries;
            run.auto_deliveries+=deliveries;
            run.fuel_bought+=delivered;
            if (c->bunker+consumed>bunker[i]+delivered)
                run.fuel_mined+=c->bunker+consumed-bunker[i]-delivered;
        }
        if (h->earned>earned[i]) {
            if (i==HOME_PIT) run.last_home_unit_turn=R.turn;
            if (i==RED_PIT) run.last_red_unit_turn=R.turn;
        }
    }
    if (run.first_stop!=NEVER && R.site[HOME_PIT].fault) ++run.home_dark_for;
    if (run.response_at!=NEVER && run.home_restart_at==NEVER && !R.site[HOME_PIT].fault &&
        run.last_home_unit_turn==R.turn) run.home_restart_at=now();
    if (run.red_ore_at==NEVER && R.site[RED_PIT].earned) run.red_ore_at=now();
    if (run.notice_at==NEVER && bit_notice()) run.notice_at=now();
    if (run.trace)
        fprintf(stderr,"shift=%u.%u cash=%u letters=$%u loc=%u[%u] home=%u/%u/%u red=%u/%u/%u votes=%u crisis=%u/%u\n",
                R.turn,HRS.quarter,R.cash,pending_cash(),R.where,R.travelling,
                R.site[0].fault,R.site[0].known.fault,HRS.crew[0].bunker,
                R.site[1].fault,R.site[1].known.fault,HRS.crew[1].bunker,
                campaign_count(N_VOTES),R.crisis,R.clock);
    if (!R.travelling) checkpoint();
    else if (R.crisis && run.awake_at==NEVER) run.awake_at=now();
    return result;
}

static void spending(uint8_t code,uint8_t arg,unsigned amount)
{
    switch (code) {
    case ACT_BUY: run.lease_spend+=amount; break;
    case ACT_REPAIR: case ACT_DEPOSIT: case ACT_GUARD: case ACT_SECURE:
        run.service_spend+=amount;
        if (code==ACT_REPAIR && arg<PITS) run.mine_repair_spend+=amount;
        break;
    case ACT_LOCAL_BUILD: run.plan_spend+=amount; break;
    case ACT_RECRUIT: case ACT_CREW: run.crew_spend+=amount; break;
    case ACT_FUEL: run.fuel_spend+=amount; break;
    case ACT_RESEARCH: run.tech_spend+=amount; break;
    case ACT_CANVASS: case ACT_FAVOUR: case ACT_UPGRADE: run.vote_spend+=amount; break;
    case ACT_CASE: run.case_spend+=amount; break;
    case ACT_BUY_GOOD: case ACT_MAKE: run.wares_spend+=amount; break;
    case ACT_SETTLE: run.debt_spend+=amount; break;
    default: run.other_spend+=amount; break;
    }
    if (code==ACT_FUEL) {
        ++run.fuel_orders;
        if ((arg>>2)==HH_FUEL_HAND) run.fuel_hand+=R.act_value;
        else run.fuel_bought+=R.act_value;
    }
}

static unsigned act(uint8_t code,uint8_t arg,uint8_t lot)
{
    unsigned cash=R.cash, expense=R.expenses, receipts=R.receipts, clock=now();
    unsigned turn=R.turn, stamp=R.rng, seen=R.where;
    HoursLot terms={0};
    if (lot) hours_lot_quote(code,arg,lot,&terms);
    unsigned reply=lot ? campaign_lot(code,arg,lot) : campaign_act(code,arg);
    ++run.actions;
    run.fingerprint=(run.fingerprint*UINT32_C(16777619))^
        ((uint32_t)code<<24)^((uint32_t)arg<<16)^((uint32_t)reply<<8)^now()^lot;
    if (run.trace)
        fprintf(stderr,"action=%u/%u/%u reply=%u from=%u time=%u>%u cash=%u>%u receipt=$%u\n",
                code,arg,lot,reply,seen,clock,now(),cash,R.cash,R.act_cost);
    assert(R.cash+R.expenses+receipts==cash+expense+R.receipts);
    if (reply!=OKAY) {
        assert(now()==clock && R.cash==cash && R.receipts==receipts && R.expenses==expense && R.rng==stamp);
        if (reply==SHORT_CASH) ++run.short_cash;
        if (reply==NO_STOCK) {
            ++run.no_stock;
            if (code==ACT_FUEL) ++run.fuel_no_face;
            if (code==ACT_BUY_GOOD || code==ACT_SELL_GOOD) ++run.market_stockout;
        }
        if (reply==NO_ROOM || reply==FULL) ++run.no_room;
        return reply;
    }
    ++run.signatures;
    if (code==ACT_WORK) {
        ++run.work;
        if (seen==CITY) ++run.work_city;
        else ++run.work_home;
        run.work_pay+=R.act_value;
    } else if (code==ACT_WAIT) run.wait_shifts+=R.turn-turn;
    else if (code==ACT_TRAVEL) {
        ++run.travel;
        run.travel_shifts+=R.turn-turn;
    } else {
        ++run.interventions;
        run.intervention_quarters+=now()-clock;
        spending(code,arg,lot ? (code==ACT_BUY_GOOD ? terms.total : 0u) : R.act_cost);
    }
    if (code==ACT_SELL_GOOD) {
        run.sale_receipts+=terms.total;
        run.sale_units+=lot;
    }
    if (code==ACT_REPAIR) ++run.repairs;
    if (code==ACT_PLAN && (arg&15u)) ++run.plans;
    if (code==ACT_RESEARCH) ++run.patents;
    if (code==ACT_FAVOUR) ++run.audiences;
    if (code==ACT_CASE) {
        ++run.case_steps;
        if (run.case_at==NEVER) run.case_at=now();
        if (run.case_closed_at==NEVER && (arg>>5)>=CASE_FIRST_VERDICT) run.case_closed_at=now();
    }
    checkpoint();
    return reply;
}

static unsigned order(uint8_t code,uint8_t arg)
{
    return act(code,arg,0);
}

static int live(void)
{
    return !R.ending && R.turn<run.horizon && run.actions<1800u;
}

static int go(uint8_t loc)
{
    if (R.where==loc) return live();
    if (!live()) return 0;
    unsigned turns=campaign_turns(R.home,R.posts[loc]);
    if (R.turn+turns>run.horizon) return 0;
    assert(turns>0 && turns!=NONE);
    assert(order(ACT_TRAVEL,R.posts[loc])==OKAY && R.where==loc);
    return live();
}

static void opening(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    assert(house.page==H_DEED && !R.ready);
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) {
        house_tick();
        ++run.opening_ticks;
    }
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==REPAIR_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_FIELD && house.loan==REPAIR_NOTE);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    assert(house.page==H_CAMPAIGN && R.ready && !R.looking && !R.travelling);
    assert(campaign_count(N_PITS)==1 && R.turn==0 && !HRS.quarter && R.where==HOME_PIT);
    assert(hours_sane() && !R.crisis && !R.ending && !R.debt && !campaign_count(N_VOTES));
    run.start_cash=run.cash_min=R.cash;
    run.start_till=run.pit_reserve_min=mine_sim.cash;
    run.start_balance=house.balance;
}

static void field(uint8_t id,unsigned ticks)
{
    assert(R.where==id && R.site[id].owned && !R.looking && ticks);
    unsigned wages=mine_sim.wages_paid, usage=HRS.crew[id].usage;
    unsigned productive=R.site[id].earned;
    campaign_detail(id);
    for (unsigned i=0;i<ticks && R.looking && live();++i) {
        ++run.field_ticks;
        sim_tick();
    }
    if (R.looking) house_enter();
    run.wages+=mine_sim.wages_paid-wages;
    run.fuel_units+=HRS.crew[id].usage-usage;
    if (R.site[id].earned>productive) {
        if (id==HOME_PIT) run.last_home_unit_turn=R.turn;
        else if (id==RED_PIT) run.last_red_unit_turn=R.turn;
        if (id==HOME_PIT && run.response_at!=NEVER && run.home_restart_at==NEVER &&
            !R.site[id].fault) run.home_restart_at=now();
    }
    checkpoint();
}

static int work(void)
{
    if (!live()) return 0;
    return order(ACT_WORK,0)==OKAY;
}

static int funds(unsigned price)
{
    while (R.cash<price && live()) work();
    return R.cash>=price && live();
}

static int study(uint8_t tech)
{
    if (hours_level(tech)) return 1;
    uint8_t need=hours_research_prereq(tech);
    if (need!=NONE && !study(need)) return 0;
    if (!funds(hours_research_cost(tech)+run.reserve)) return 0;
    return order(ACT_RESEARCH,tech)==OKAY;
}

static int coal(uint8_t id)
{
    if (HRS.crew[id].bunker>5u) return 1;
    if (order(ACT_FUEL,HH_FUEL_ARG(id,HH_FUEL_HAND))==OKAY) return 1;
    unsigned price=hours_fuel_price();
    if (run.fuel_policy==STANDING && run.auto_coal_enabled && price<=2u &&
        R.cash>=run.reserve+price*4u) return 1;
    if (run.fuel_policy==PLEDGE && HRS.crew[id].rule>=price &&
        R.site[id].known.stock && !R.site[id].known.fault && R.cash>=12u+price*4u) return 1;
    if (run.fuel_policy==BUY_BULK && price<=2u && R.cash>=run.reserve+12u*price)
        return order(ACT_FUEL,HH_FUEL_ARG(id,HH_FUEL_LARGE))==OKAY;
    unsigned bill=4u*price;
    if (!funds(bill+5u)) return 0;
    return order(ACT_FUEL,HH_FUEL_ARG(id,HH_FUEL_SMALL))==OKAY;
}

static int mine_staff(uint8_t site)
{
    if (R.site[site].known.officer) return 1;
    uint8_t id=NONE, best=0;
    for (uint8_t i=0;i<HOURS_CANDIDATES;++i) {
        if (hours_candidate_vocation(i)!=HV_MINE || hours_candidate_signed(i)) continue;
        uint8_t quality=4u*hours_candidate_grade(i);
        quality+=(hours_candidate_quirk(i)==HQ_PRACTICAL ? 4u : 0u);
        if (id==NONE || quality-hours_candidate_fee(i)/3u>best) {
            id=i;
            best=quality-hours_candidate_fee(i)/3u;
        }
    }
    if (id==NONE || !funds(hours_candidate_fee(id)+run.reserve)) return 0;
    if (order(ACT_RECRUIT,id)!=OKAY) return 0;
    return order(ACT_ASSIGN,HOURS_ASSIGN(site,R.act_value))==OKAY;
}

static int supply(uint8_t good,uint8_t qty)
{
    if (R.inventory[good]>=qty) return 1;
    if (!go(CITY)) return 0;
    for (unsigned waited=0;live() && R.inventory[good]<qty && waited<12u;++waited) {
        HoursLot quote;
        uint8_t buy=qty-R.inventory[good];
        unsigned result=hours_lot_quote(ACT_BUY_GOOD,good,buy,&quote);
        if (result==NO_STOCK) {
            ++run.no_stock;
            ++run.market_stockout;
            work();
        } else if (result==SHORT_CASH) {
            ++run.short_cash;
            work();
        } else if (result==OKAY) {
            if (R.cash<quote.total+run.reserve) {
                work();
                continue;
            }
            if (act(ACT_BUY_GOOD,good,buy)!=OKAY) return 0;
        } else return 0;
    }
    return R.inventory[good]>=qty && live();
}

static int sell_sample(void)
{
    if (R.where!=CITY) return 0;
    for (uint8_t ware=0;ware<RAW;++ware) {
        unsigned stock=R.inventory[ware];
        if (stock<4u || campaign_lot_limit(ACT_SELL_GOOD,ware)<3u) continue;
        if (act(ACT_SELL_GOOD,ware,3)==OKAY) return 1;
    }
    return 0;
}

static int buy_title(uint8_t id)
{
    if (R.site[id].owned) return 1;
    if (!go(id<DISTRICT ? id : CITY)) return 0;
    if (!funds(campaign_price(id)+run.reserve)) return 0;
    return order(ACT_BUY,id)==OKAY;
}

static int visit_city(void)
{
    if (!go(CITY)) return 0;
    if (run.credit && !R.borrowed) assert(order(ACT_CREDIT,1)==OKAY);
    return live();
}

static int canvass(uint8_t ward)
{
    uint8_t site=DISTRICT+ward;
    if (!buy_title(site)) return 0;
    for (unsigned tries=0;live() && tries<10u &&
         (R.votes[ward]<3u || R.site[site].known.fault);++tries) {
        if (R.site[site].known.fault) {
            if (!funds(campaign_bill(site)+run.reserve) || order(ACT_REPAIR,site)!=OKAY) return 0;
        } else if (R.leverage) {
            if (order(ACT_MERCY,ward)!=OKAY) return 0;
        } else if (!funds(campaign_canvass_price(ward)+run.reserve) || order(ACT_CANVASS,ward)!=OKAY) {
            return 0;
        }
    }
    return R.votes[ward]>=3u && !R.site[site].known.fault;
}

static int local_repair(uint8_t id)
{
    uint8_t fault=R.site[id].known.fault;
    if (!fault || fault==DRY) return 1;
    if (id<PITS && run.response_at==NEVER && id==HOME_PIT) run.response_at=now();
    unsigned cost=id<PITS && fault==STRIKE ? mine_sim.debt : campaign_bill(id);
    if (!funds(cost) || order(ACT_REPAIR,id)!=OKAY) return 0;
    return live();
}

static int coal_mandate(uint8_t id)
{
    if (!coal(id) || !mine_staff(id)) return 0;
    if (hours_crew_posted(id)>=HRS.crew[id].hands && HRS.crew[id].hands==1u) {
        if (!funds(HOURS_CREW_FEE+run.reserve) ||
            order(ACT_CREW,HOURS_CREW_ARG(id,HOURS_CREW_HIRE))!=OKAY) return 0;
    }
    if (!hours_plan_pending(id))
        return order(ACT_PLAN,HOURS_PLAN_ARG(id,HP_FUEL))==OKAY;
    return 1;
}

static void inspect_plan(uint8_t id)
{
    uint8_t result=HRS.plan[id].result;
    ++run.reads;
    if (result==HPO_FUEL) ++run.plan_fuel;
    if (result==HPO_RESERVE) ++run.plan_reserve;
    if (result==HPO_TECH || result==HPO_WATER) ++run.plan_tech;
    if (result==HPO_RISK) ++run.plan_risk;
}

static void restore_mine(uint8_t id)
{
    if (!go(id)) return;
    uint8_t was_strike=R.site[id].known.fault==STRIKE;
    if (!local_repair(id) || !live()) return;
    if (was_strike && run.rescuing && run.rescue_deposit && mine_sim.cash<SHIFT_RESERVE &&
        funds(24u+run.reserve)) order(ACT_DEPOSIT,id);
    if (id==HOME_PIT && run.response_at==NEVER) run.response_at=now();
    if (!coal(id)) return;
    if (!R.site[id].known.stock || R.site[id].known.fault==DRY) {
        if (hours_plan_pending(id)) order(ACT_PLAN,HOURS_PLAN_ARG(id,HP_NONE));
        if (mine_sim.cash<SHIFT_RESERVE && !mine_sim.debt &&
            funds(24u+run.reserve)) order(ACT_DEPOSIT,id);
        for (unsigned jobs=0;jobs<5u && live() && !R.site[id].known.stock;++jobs) {
            HoursPlanQuote quote;
            hours_plan_quote(id,HP_THRIFT,hours_plan_cap(HP_THRIFT),&quote);
            if (quote.result==HPO_CREW && HRS.crew[id].hands==1u) {
                if (!funds(HOURS_CREW_FEE+run.reserve)) break;
                if (order(ACT_CREW,HOURS_CREW_ARG(id,HOURS_CREW_HIRE))==OKAY) continue;
            }
            if (quote.result==HPO_CASH && !funds(quote.cost+run.reserve)) break;
            if (quote.result!=HPO_PROGRESS) {
                if (quote.result==HPO_FUEL) ++run.plan_fuel;
                if (quote.result==HPO_RESERVE) ++run.plan_reserve;
                if (quote.result==HPO_TECH || quote.result==HPO_WATER) ++run.plan_tech;
                if (quote.result==HPO_RISK) ++run.plan_risk;
                if (mine_staff(id) && !hours_plan_pending(id))
                    order(ACT_PLAN,HOURS_PLAN_ARG(id,HP_SAFETY));
                break;
            }
            if (order(ACT_LOCAL_BUILD,id)!=OKAY) break;
        }
    }
    if (live()) work();
}

static int case_step(uint8_t id,uint8_t step)
{
    HoursCaseRule q;
    hours_case_rule(id,step,&q);
    if (q.amount && !supply(q.good,q.amount)) return 0;
    if (q.world==CASE_TECH && !study(q.evidence)) return 0;
    if (q.world==CASE_OWNED && !buy_title(q.evidence)) return 0;
    if (q.world==CASE_PITS && !buy_title(RED_PIT)) return 0;
    if (q.world==CASE_VOTES && !canvass(HF_GLASS)) return 0;
    if (!go(q.at) || !funds(hours_case_price(&q)+run.reserve)) return 0;
    uint8_t arg=HOURS_CASE_ARG(id,step);
    ++run.reads;
    return order(ACT_CASE,arg)==OKAY;
}

static int dossier(uint8_t id,uint8_t end)
{
    while (HRS.cases[id]<CASE_CLOSED && live()) {
        uint8_t step=HRS.cases[id];
        if (step==CASE_FIRST_VERDICT) step+=end;
        if (!case_step(id,step)) return 0;
    }
    return HRS.cases[id]>=CASE_CLOSED;
}

static void market_business(void)
{
    if (R.where!=CITY || !live()) return;
    if (!sell_sample() && R.cash>=40u && R.site[DISTRICT+HF_GLASS].known.fault==CLEAR &&
        R.site[DISTRICT+HF_GLASS].owned && R.inventory[GLASS]<2u &&
        R.inventory[campaign_supplies(GLASS,0)]>=2u && R.inventory[campaign_supplies(GLASS,1)]>=2u)
        order(ACT_MAKE,HF_GLASS);
    if (live() && R.cash>=32u && R.inventory[GLASS] && hours_standing(HF_GLASS)<HF_ALLIED_AT) {
        HoursFavour q;
        hours_favour_quote(HF_GLASS,&q);
        ++run.reads;
        if (q.result==OKAY) order(ACT_FAVOUR,HF_GLASS);
    }
}

static void ordinary_mine(void)
{
    field(HOME_PIT,3u*FIELD_TICKS);
    if (!live()) return;
    if (sim_investment_cash() && order(ACT_WITHDRAW,HOME_PIT)==OKAY) run.settled=1;
    if (run.credit && !visit_city()) return;
    if (!buy_title(RED_PIT)) return;
    coal(RED_PIT);
    if (!visit_city()) return;
    sell_sample();
    if (!canvass(HF_GLASS)) return;
    if (run.policy==MINE && R.site[HOME_PIT].known.fault) restore_mine(HOME_PIT);
    if (live()) dossier(0,1);
}

static void ordinary_city(void)
{
    if (!visit_city() || !canvass(HF_GLASS)) return;
    market_business();
    if (live()) dossier(18,0);
    if (!buy_title(RED_PIT)) return;
    if (live()) market_business();
}

static void industry_followup(void)
{
    unsigned surveyed=0;
    run.auto_coal_enabled=run.fuel_policy==STANDING && (run.policy==MINE || run.policy==IGNORE);
    if (run.fuel_policy==PLEDGE && (run.policy==MINE || run.policy==IGNORE)) {
        for (uint8_t i=0;i<PITS && live();++i)
            if (R.site[i].owned) assert(order(ACT_PLEDGE,HH_BID(i,2u))==OKAY);
    }
    while (live()) {
        unsigned before=now();
        if (run.policy==MINE || run.policy==IGNORE) {
            if (run.policy==MINE && R.site[HOME_PIT].known.fault && (R.turn>surveyed+5u || !surveyed)) {
                restore_mine(HOME_PIT);
                surveyed=R.turn;
            } else if (R.site[RED_PIT].known.fault && (R.turn>surveyed+5u || !surveyed)) {
                restore_mine(RED_PIT);
                surveyed=R.turn;
            } else if (!run.doctrine && R.cash>=55u && R.site[RED_PIT].owned) {
                run.doctrine=1;
                if (study(HX_SURVEY) && study(HX_BOILERS))
                    coal_mandate(RED_PIT);
            } else {
                if (R.site[HOME_PIT].owned && !R.site[HOME_PIT].known.fault &&
                    HRS.crew[HOME_PIT].bunker<=3u && R.cash>=16u) coal(HOME_PIT);
                if (R.site[RED_PIT].owned && !R.site[RED_PIT].known.fault &&
                    HRS.crew[RED_PIT].bunker<=3u && R.cash>=16u && live()) coal(RED_PIT);
            }
        } else if (run.policy==CITY_FIRST && R.cash>=36u && live()) {
            if (R.where!=CITY) go(CITY);
            market_business();
            if (live() && R.site[DISTRICT+HF_GLASS].owned) canvass(HF_GLASS);
        }
        if (live() && now()==before) work();
        if (live() && R.turn%4u==0u)
            for (uint8_t i=0;i<PITS;++i)
                if (hours_plan_pending(i)) inspect_plan(i);
    }
}

static void save_end(void)
{
    run.cash=R.cash;
    run.founding_paid=house.paid;
    run.receipts=R.receipts;
    run.expenses=R.expenses;
    run.debt_end=R.debt;
    run.borrowed=R.borrowed;
    run.extracted=R.extracted;
    run.crafted=R.crafted;
    run.wards=campaign_count(N_WARDS);
    run.pits=campaign_count(N_PITS);
    run.votes=campaign_count(N_VOTES);
    run.pending_cash=pending_cash();
    for (uint8_t i=0;i<TITLES;++i) {
        const Holding *h=&R.site[i];
        if (!h->owned) continue;
        run.pending_goods+=h->cargo+(h->due ? h->letter.cargo : 0u);
        run.holds_working+=h->fault==CLEAR;
        if (i>=PITS) continue;
        run.clear_pits+=h->fault==CLEAR;
        run.pit_cash+=pit_sim(i)->cash;
        run.ore_gross+=h->earned;
        run.fuel_reserve+=HRS.crew[i].bunker;
    }
    run.home_ore=R.site[HOME_PIT].earned;
    run.red_ore=R.site[RED_PIT].earned;
    run.productive_pits=(run.last_home_unit_turn && R.turn<=run.last_home_unit_turn+4u)+
        (run.last_red_unit_turn && R.turn<=run.last_red_unit_turn+4u);
    for (uint8_t i=0;i<STAFF;++i) run.officer_loss+=R.officer[i].hired && R.officer[i].dead;
    for (uint8_t i=0;i<HOURS_CASES;++i) run.cases+=hours_relic(i);
    for (uint8_t i=0;i<GOODS;++i) {
        if (i<RAW) {
            run.raw_inventory+=R.inventory[i];
            run.raw_shelf+=R.supply[i];
        } else {
            run.refined_inventory+=R.inventory[i];
            run.refined_shelf+=R.supply[i];
        }
    }
    if (run.notice_at!=NEVER) {
        unsigned response=run.response_at!=NEVER ? run.response_at : now();
        if (response>=run.notice_at) run.notice_absence=response-run.notice_at;
    }
    run.union_standing=hours_standing(HF_UNION);
    run.glass_standing=hours_standing(HF_GLASS);
    run.bank_standing=hours_standing(HF_BANK);
    run.chapel_standing=hours_standing(HF_CHAPEL);
}

static void rescue(void)
{
    if (run.policy!=IGNORE || R.ending || run.notice_at==NEVER || !R.site[HOME_PIT].fault) return;
    Trial settled=run;
    unsigned start=R.turn;
    run.horizon=start+REPAIR_WINDOW;
    run.rescuing=1;
    while (live() && run.home_restart_at==NEVER) {
        unsigned before=now();
        restore_mine(HOME_PIT);
        if (live() && now()==before) work();
    }
    settled.attempt_rescue=1;
    settled.response_at=run.response_at;
    settled.home_restart_at=run.home_restart_at;
    settled.rescued=run.home_restart_at!=NEVER;
    settled.rescue_work=run.work-settled.work;
    settled.rescue_spend=R.expenses-settled.expenses;
    run=settled;
}

static void trial(unsigned seed,unsigned policy,unsigned credit,unsigned reserve,unsigned fuel_policy,unsigned options)
{
    memset(&run,0,sizeof run);
    run.seed=seed;
    run.policy=policy;
    run.credit=credit;
    run.fuel_policy=fuel_policy;
    run.reserve=reserve;
    run.trace=(options&TRACE)!=0;
    run.rescue_deposit=(options&RESCUE_DEPOSIT)!=0;
    run.horizon=HORIZON;
    run.city_at=run.red_visit_at=run.red_at=run.red_ore_at=run.vote_at=run.case_at=NEVER;
    run.awake_at=run.first_stop=run.notice_at=run.response_at=run.home_restart_at=NEVER;
    run.first_arrears=run.first_cold=run.case_closed_at=NEVER;
    if (run.trace)
        fprintf(stderr,"deed=%04X policy=%s credit=%u reserve=%u fuel=%s\n",
                seed,policies[policy],credit,reserve,fuel_policies[fuel_policy]);
    opening(seed);
    if (policy==MINE || policy==IGNORE) ordinary_mine();
    if (policy==CITY_FIRST) ordinary_city();
    if (policy==IDLE) {
        assert(go(CITY));
        while (live()) order(ACT_WAIT,1);
    } else industry_followup();
    assert(run.actions<1800u && R.turn==run.closing);
    assert(R.ending || R.turn>=run.horizon);
    assert(R.cash+R.expenses==run.start_cash+R.receipts);
    assert(R.expenses==run.debt_spend+run.lease_spend+run.service_spend+run.plan_spend+
           run.crew_spend+run.fuel_spend+run.tech_spend+run.vote_spend+run.case_spend+
           run.wares_spend+run.other_spend+run.automatic_spend);
    save_end();
    unsigned age=now(), chart=R.map, ending=R.ending, clock=R.clock;
    unsigned red_cost=campaign_price(RED_PIT), sane=hours_sane(), spirit=R.sleeper;
    unsigned debt=house.balance, ward=R.dynasty[HF_GLASS], ore=R.mineral[HOME_PIT];
    unsigned home_fault=R.site[HOME_PIT].fault, red_fault=R.site[RED_PIT].fault;
    rescue();
    printf("%u,%s,%u,%u,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%" PRIu32,
           seed,policies[policy],credit,reserve,fuel_policies[fuel_policy],chart,spirit,ore,ward,red_cost,
           age,clock,ending,debt,home_fault,red_fault,run.fingerprint);
#define VALUE(name) printf(",%u",run.name);
    METRICS(VALUE)
#undef VALUE
    printf(",%u\n",sane);
}

int main(void)
{
    unsigned seed, policy, credit, reserve, fuel_policy, options;
    printf("seed,policy,credit,reserve,fuel_policy,chart,spirit,ore,ward,red_cost,end_age,clock,ending,founding_debt,home_fault,red_fault,fingerprint");
#define HEADER(name) printf(",%s",#name);
    METRICS(HEADER)
#undef HEADER
    puts(",sane");
    while (scanf("%u %u %u %u %u %u",&seed,&policy,&credit,&reserve,&fuel_policy,&options)==6) {
        assert(seed<=65535u && policy<=IDLE && credit<=1u && reserve<=36u && fuel_policy<=PLEDGE);
        trial(seed,policy,credit,reserve,fuel_policy,options);
        fflush(stdout);
    }
    return !feof(stdin);
}
