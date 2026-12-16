#include "country.h"
#ifdef MINE_HOURS
#include "menu/cash.h"
#endif

#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
static void steward_recall(void);
#endif
#ifdef MINE_HOURS
#include "hours/orders.h"
#include "hours/leaders.h"
#endif

/* A job is an appointment at a lease. Office is portable, authority is
 * personal. A move removes the previous appointment in the same order. */
static uint8_t appoint(uint8_t id,uint8_t officer)
{
    if (id>CITY_COUNCIL || (id<TITLES && !R.site[id].owned)) return BAD_SITE;
#ifdef MINE_HOURS
    if (officer==(id==CITY_COUNCIL ? R.regent : R.site[id].officer)) return ALREADY;
#endif
    if (officer) {
        if (officer>STAFF || !R.officer[officer-1u].hired || R.officer[officer-1u].dead==DEAD)
            return NO_OFFICER;
        if (R.regent==officer) R.regent=0;
        for (uint8_t n=0;n<TITLES;++n)
            if (R.site[n].officer==officer) R.site[n].officer=0;
    }
    if (id==CITY_COUNCIL) R.regent=officer;
    else R.site[id].officer=officer;
#ifdef MINE_HOURS
    hours_plan_recall();
#elif defined(MINE_TRIAL)
    if (TRIAL_ON(T_STEWARD)) steward_recall();
#endif
    for (uint8_t i=0;i<TITLES;++i) {
        if ((i>=DISTRICT ? CITY : i)==R.where) R.site[i].known.officer=R.site[i].officer;
    }
#ifdef MINE_HOURS
    house.foreman=hours_is_shaw(R.site[0].officer);
#else
    house.foreman=R.site[0].officer==1;
#endif
    campaign_record(EV_OFFICER,id,officer);
    return OKAY;
}

static void load(uint8_t id)
{
    if (id==R.active) return;
    campaign_archive();
    campaign_fetch(id);
}

static uint8_t visit(uint8_t target)
{
    if (target>=ATLAS_SIZE) return BAD_SITE;
    uint8_t to=campaign_at(target);
    uint8_t shifts=campaign_turns(R.home,target);
    R.travelling=1;
    while (shifts-- && !R.ending) campaign_next();
    R.travelling=0;
#ifdef MINE_TRIAL
    if (R.where==CHAPEL && to!=CHAPEL) R.trial_chapel&=~TRIAL_OFFERED;
#endif
    R.where=to;
    R.focus=R.home=target;
    if (to==CITY) {
        for (uint8_t i=DISTRICT;i<TITLES;++i) campaign_report(i,1);
    } else if (to<DISTRICT && R.site[to].owned) {
        if (to<PITS) load(to);
        campaign_report(to,1);
    }
    return OKAY;
}

static uint8_t purchase(uint8_t id)
{
    Holding *h=&R.site[id];
    uint8_t amount=campaign_price(id);
    if (h->owned) return ALREADY;
    if (!campaign_enough(amount)) return SHORT_CASH;
    campaign_pay(amount);
    h->owned=1;
    h->rank=1;
    h->timer=8u+campaign_random(5);
    if (id<PITS) campaign_new_pit(id);
    if (id>=DISTRICT) R.votes[id-DISTRICT]=1;
    ++R.chartered;
    if (R.agitation<246u) R.agitation+=5;
    R.act_cost=amount;
    campaign_record(EV_LEASE,id,amount);
    campaign_report(id,1);
    return OKAY;
}

#ifdef MINE_HOURS
static uint8_t repair_bill(uint8_t id)
{
    return id<PITS && R.site[id].fault==STRIKE ? mine_sim.debt : campaign_bill(id);
}

static uint8_t repair_terms(uint8_t id)
{
    uint8_t fault=R.site[id].fault;
    if (!fault) return ALREADY;
    if (fault==DRY) return NO_DRILL;
    return campaign_enough(repair_bill(id)) ? OKAY : SHORT_CASH;
}

static uint8_t retire_terms(void)
{
    if (R.where!=HOME_PIT) return BAD_SITE;
    if (!house.balance || house.loan==TITHES) return CLOSED;
    return campaign_enough(house.balance) ? OKAY : SHORT_CASH;
}

static uint8_t investment_terms(uint8_t id,uint8_t code)
{
    const Holding *h=&R.site[id];
    if (code==ACT_UPGRADE) {
        if (h->rank>=3u) return FULL;
        return campaign_enough(campaign_cost(id)) ? OKAY : SHORT_CASH;
    }
    if (h->patrol) return ALREADY;
    return campaign_enough(12u) ? OKAY : SHORT_CASH;
}

static uint8_t relief_terms(uint8_t id)
{
    if (id>=PITS || R.site[id].fault!=STRIKE || !mine_sim.debt) return NOT_READY;
    uint8_t arrears=mine_sim.debt;
    if (arrears>231u || mine_sim.cash>65511u-arrears) return FULL;
    return campaign_enough(24u+arrears) ? OKAY : SHORT_CASH;
}

uint8_t campaign_estate_check(uint8_t code,uint8_t id) MINE_BANKED
{
    if (code==ACT_RETIRE) return retire_terms();
    if (id>=TITLES || R.where!=(id<DISTRICT ? id : CITY)) return BAD_SITE;
    if (!R.site[id].owned) return NEED_TITLES;
    if (code==ACT_REPAIR) return repair_terms(id);
    if (code==ACT_RELIEVE) return relief_terms(id);
    return investment_terms(id,code);
}
#endif

static uint8_t upkeep(uint8_t id)
{
    Holding *h=&R.site[id];
#ifdef MINE_HOURS
    uint8_t result=repair_terms(id);
    if (result!=OKAY) return result;
    uint8_t bill=repair_bill(id);
#else
    if (!h->fault) return ALREADY;
    if (h->fault==DRY) return NO_DRILL;
    uint8_t bill=campaign_bill(id);
    if (id<PITS && h->fault==STRIKE) bill=mine_sim.debt;
    if (!campaign_enough(bill)) return SHORT_CASH;
#endif
    campaign_pay(bill);
    if (id<PITS) {
        if (h->fault==STRIKE) {
            mine_sim.cash+=bill;
            /* A zero-value settlement posts no sale or creditor deduction. */
            sim_record_sale(0,1);
        } else {
            if (!mine_sim.lift.hp) mine_sim.lift.hp=mine_sim.lift.max_hp;
            for (uint8_t i=0;i<mine_sim.machine_count;++i) {
                SimMachine *m=&mine_sim.machines[i];
                if (m->kind==B_BOILER || m->kind==B_CRANE) m->hp=m->max_hp;
            }
        }
    }
    h->spent=campaign_total(h->spent,bill);
    h->fault=h->since=0;
    h->timer=9u+campaign_random(6);
    campaign_record(EV_FIX,id,bill);
    R.act_cost=bill;
    return OKAY;
}

#ifndef MINE_HOURS
/* The selected pit is live on both the local order and its review page.
 * Inspect the actual installation so removal in command reopens the offer. */
uint8_t campaign_east_drill(void) MINE_BANKED
{
    BuildingKind drill=world_building(WORLD_BACKUP_DRILL_X,world_recovery_y());
    return drill==B_DRILL || drill==B_HEAVY_DRILL;
}

/* Commission the protected eastern gallery. Use the same placement
 * checks as the mine. Restore the entire pit if any order fails. */
static uint8_t gallery(uint8_t id
#ifdef MINE_TRIAL
    ,uint8_t steward
#endif
)
{
    uint8_t x=SHAFT_X+1u,y=world_recovery_y(),d=WORLD_BACKUP_DRILL_X;
#ifdef MINE_TRIAL
    if (steward) y=WORLD_FIRST_LEVEL_Y;
    else
#endif
    if (campaign_east_drill()) return ALREADY;
    if (!campaign_enough(23)) return SHORT_CASH;
    if (mine_sim.debt || !world_ore_remaining(d,y)) return NO_DRILL;
    campaign_archive();
    uint16_t old=mine_sim.cash;
    /* The House supplies the complete $23 route. The only pit money
     * the placement checks need to see is its usual cash reserve. */
    mine_sim.cash=23u+(old<SIM_CASH_RESERVE ? old : SIM_CASH_RESERVE);
    if ((!world_is_gallery_pad(x,y) && sim_build(x,y,B_TUNNEL)!=P_OK) ||
        (!world_is_gallery_pad(d,y) && sim_build(d,y,B_TUNNEL)!=P_OK) ||
        (!world_is_lit(x,y) && sim_build(x,y,B_LAMP)!=P_OK) ||
        (!world_rail_kind(x,y) && sim_build(x,y,B_RAIL)!=P_OK) ||
        sim_build(d,y,B_DRILL)!=P_OK) {
        campaign_fetch(id);
        return NO_DRILL;
    }
    campaign_pay(23);
#ifdef MINE_TRIAL
    if (!steward)
#endif
    R.act_cost=23;
    mine_sim.cash=old;
    campaign_credit(id);
    campaign_record(EV_SUPPLY,id,23);
    return OKAY;
}

#ifdef MINE_TRIAL
#include "trial/steward.inc"
#endif
#endif

uint8_t campaign_manage(uint8_t code,uint8_t arg) MINE_BANKED
{
#ifdef MINE_HOURS
    uint8_t sweep=code==ACT_WITHDRAW && (arg&PIT_ALL);
    if (sweep) arg&=127u;
#endif
    if (code==ACT_TRAVEL) return visit(arg);
    if (code==ACT_SURVEY) return country_search(arg);
#ifdef MINE_HOURS
    if (code==ACT_ASSIGN) return appoint(arg>>4,arg&15u);
    if (code==ACT_PLAN || code==ACT_LOCAL_BUILD) return hours_plan_order(code,arg);
    if (code==ACT_WARRANT) return CLOSED;
#else
    if (code==ACT_ASSIGN) return appoint(arg>>3,arg&7u);
#ifdef MINE_TRIAL
    if (code==ACT_WARRANT) return warrant(arg);
#endif
#endif
    if (code==ACT_HIRE) {
        if (arg>=STAFF) return NO_OFFICER;
        Officer *p=&R.officer[arg];
        if (p->hired || p->dead) return ALREADY;
        if (!campaign_enough(p->cost)) return SHORT_CASH;
        campaign_pay(p->cost);
        p->hired=1;
        R.act_cost=p->cost;
        return OKAY;
    }
    if (code==ACT_WORK) {
        /* A public works shift is always available, including in arrears. */
        R.act_value=R.where==CITY ? 9u : 6u;
        campaign_gain(R.act_value);
        return campaign_next();
    }
    if (code==ACT_RETIRE) {
#ifdef MINE_HOURS
        uint8_t result=retire_terms();
        if (result!=OKAY) return result;
#else
        if (R.where!=HOME_PIT) return BAD_SITE;
        if (!house.balance || house.loan==TITHES) return CLOSED;
        if (!campaign_enough(house.balance)) return SHORT_CASH;
#endif
        campaign_pay(house.balance);
        R.act_cost=house.balance;
        house.paid+=house.balance;
        house.balance=0;
        campaign_report(HOME_PIT,1);
        return OKAY;
    }
    if (arg>=TITLES || (arg<DISTRICT ? R.where!=arg : R.where!=CITY)) return BAD_SITE;
    if (code==ACT_BUY) return purchase(arg);
    Holding *h=&R.site[arg];
    if (!h->owned) return NEED_TITLES;
    if (arg<PITS) load(arg);
    uint8_t result=OKAY;
    if (code==ACT_REPAIR) result=upkeep(arg);
#ifdef MINE_HOURS
    else if (code==ACT_RELIEVE) {
        /* Resume on the next bell with operating cash. Check the whole
         * amount before settling the first dollar or changing the mine. */
        result=relief_terms(arg);
        if (result!=OKAY) return result;
        uint8_t arrears=mine_sim.debt;
        result=upkeep(arg);
        if (result==OKAY) {
            campaign_pay(24);
            mine_sim.cash+=24u;
            R.act_cost=24u+arrears;
        }
    }
#endif
    else if (code==ACT_UPGRADE) {
#ifdef MINE_HOURS
        result=investment_terms(arg,code);
        if (result!=OKAY) return result;
#endif
        uint8_t cost=campaign_cost(arg);
#ifndef MINE_HOURS
        if (h->rank>=3u) return FULL;
        if (!campaign_enough(cost)) return SHORT_CASH;
#endif
        ++h->rank;
        campaign_pay(cost);
        R.act_cost=cost;
    } else if (code==ACT_GUARD) {
#ifdef MINE_HOURS
        result=investment_terms(arg,code);
        if (result!=OKAY) return result;
#else
        if (h->patrol) return ALREADY;
        if (!campaign_enough(12)) return SHORT_CASH;
#endif
        h->patrol=2;
        campaign_pay(12);
        R.act_cost=12;
    } else if (arg>=PITS) return BAD_SITE;
#ifndef MINE_HOURS
    else if (code==ACT_LOCAL_BUILD) result=gallery(arg
#ifdef MINE_TRIAL
        ,0
#endif
    );
#endif
    else if (code==ACT_WITHDRAW) {
#ifdef MINE_HOURS
        uint16_t amount=pit_transfer(sweep);
#else
        uint16_t amount=sim_investment_cash();
#endif
        if (!amount) return NO_TRANSFER;
        if (amount>65535u-R.cash) return FULL;
        mine_sim.cash-=amount;
        campaign_gain(amount);
        R.act_value=amount>255u ? 255u : (uint8_t)amount;
    } else if (code==ACT_DEPOSIT) {
        if (!campaign_enough(24)) return SHORT_CASH;
        /* Leave room to settle any outstanding service bill in upkeep. */
        if (mine_sim.cash>65511u-mine_sim.debt) return FULL;
        campaign_pay(24);
        mine_sim.cash+=24;
        R.act_cost=24;
    } else return BAD_SITE;
    campaign_report(arg,1);
    return result;
}
