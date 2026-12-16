#include "campaign.h"
#include "rail.h"
#include "streets.h"
#include "reach.h"
#include "tenders.h"
#ifdef MINE_HOURS
#include "hours/risk.h"
#include "hours/workers.h"
#include "hours/fuel.h"
#include "hours/talents.h"
#include "hours/security.h"
#include "hours/leaders.h"
#ifdef MINE_BANKED_ROM
#include "score.h"
#endif
#endif

/* Each shift contracts a crew for one run along every equipped route.
 * Stock comes out of the exact cells used by the field simulation. Cargo
 * already in carts or the lift is left alone until command resumes. */
static SimState *engine(uint8_t pit)
{
    return pit==R.active ? &mine_sim : &PIT(pit).sim;
}

static uint8_t defended(uint8_t id)
{
    if (id>=PITS) return R.site[id].rank>1u;
    const SimState *s=engine(id);
    uint8_t armour=s->lift.max_hp>20;
    uint8_t n=armour;
#ifdef MINE_HOURS
    /* Armour is passive. The watch needs paid staff and steam when
     * the incident starts, before this shift's production can help. */
    uint8_t pay=hours_crew_pay(id);
    if (!pay || s->debt || s->cash<pay) return n;
    uint8_t steam=0, posted=0;
#endif
    for (uint8_t i=0;i<s->machine_count;++i) {
        uint8_t kind=s->machines[i].kind;
#ifdef MINE_HOURS
        if (kind==B_BOILER && s->machines[i].hp &&
            (s->machines[i].timer || HRS.crew[id].bunker)) steam=1;
        if (!posted && (kind==B_DRILL || kind==B_HEAVY_DRILL) && s->machines[i].hp &&
            hours_staffed(id,i)) posted=HOURS_POSTED_GUARD;
#endif
        if (s->machines[i].hp && (kind==B_TURRET || kind==B_ARC)
#ifdef MINE_HOURS
            && hours_staffed(id,i)
#endif
        ) ++n;
    }
#ifdef MINE_HOURS
    if (!steam) n=armour;
    if (n==armour) n|=posted;
#endif
    return n;
}

static void disable(uint8_t id,uint8_t kind)
{
    if (id>=PITS) return;
    SimState *s=engine(id);
    if (kind==RAID) {
        for (uint8_t i=0;i<s->machine_count;++i) {
            if (s->machines[i].kind==B_BOILER
#ifdef MINE_HOURS
                && s->machines[i].hp
#endif
            ) {
                s->machines[i].hp=0;
                return;
            }
        }
    }
    s->lift.hp=0;
}

void campaign_incident(uint8_t id) MINE_BANKED
{
    Holding *h=&R.site[id];
    if (h->fault) {
        if (h->since<255u) ++h->since;
        if (h->fault!=DRY && h->officer && !R.officer[h->officer-1u].dead && h->strength>=5 && h->since==5) {
            uint8_t n=h->officer;
            R.officer[n-1u].dead=UNREPORTED;
            campaign_dispatch(id,EV_KILLED,n);
        }
        return;
    }
    if (h->timer) --h->timer;
    if (h->timer) return;
    h->timer=7u+campaign_random(7)+h->rank;
#ifdef MINE_HOURS
    uint8_t risk=hours_incident(id,defended(id));
    if (risk==HOURS_QUIET) return;
    if (!risk) {
        hours_risk_dispatch(id,EV_GUARD,0);
        return;
    }
#else
    uint8_t risk=2u+campaign_random(5)+(R.agitation>=70u);
    uint8_t guard=defended(id)+(h->rank>>1);
    if (h->patrol) {
        guard+=3u;
        --h->patrol;
    }
    if (R.site[RELAY].owned && !R.site[RELAY].fault && id!=RELAY) ++guard;
    if (guard>=risk) {
        campaign_dispatch(id,EV_GUARD,0);
        return;
    }
    risk-=guard;
#endif
    h->strength=risk;
    uint8_t fee=3u+2u*risk;
    if (h->officer && campaign_grade(id)>=risk) {
        uint8_t can_pay=0;
        if (id<PITS) {
            SimState *s=engine(id);
            if (s->cash>=fee+6u) {
                s->cash-=fee;
                s->spent+=fee;
                can_pay=1;
            }
        } else if (R.cash>=fee) {
            campaign_pay(fee);
            can_pay=1;
        }
        if (can_pay) {
            h->cost+=fee;
            h->spent=campaign_total(h->spent,fee);
#ifdef MINE_HOURS
            /* Credit the person who did the work. A delayed report can
             * be merged with a newer report signed by their successor. */
            Officer *officer=&R.officer[h->officer-1u];
            if (officer->victories<255u) ++officer->victories;
            hours_leader_service(h->officer-1u,id,6u);
            hours_risk_dispatch(id,EV_FIX,fee);
#else
            campaign_dispatch(id,EV_FIX,fee);
#endif
            return;
        }
    }
    h->since=0;
#ifdef MINE_HOURS
    h->fault=hours_risk_fault(id);
    disable(id,h->fault);
    hours_risk_dispatch(id,EV_ESCALATE,fee);
#else
    h->fault=id<PITS ? (campaign_random(2) ? RAID : BELT) : id<DISTRICT ? STRIKE : RUIN;
    disable(id,h->fault);
    campaign_dispatch(id,EV_ESCALATE,fee);
#endif
}

/* Surface service matters to the remote crew too. A player who fixes the
 * specific broken machine at 1x or 3x has really cleared this incident. */
static uint8_t breakdown(const SimState *s)
{
    if (!s->lift.hp) return BELT;
    uint8_t boiler=0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if (m->kind==B_BOILER && m->hp) boiler=1;
        if (m->kind==B_CRANE && !m->hp) return RAID;
    }
    return boiler ? CLEAR : RAID;
}

void campaign_credit(uint8_t id) MINE_BANKED
{
    Holding *h=&R.site[id];
    SimState *s=engine(id);
    uint8_t fault=breakdown(s);
    if (fault) {
        if (h->fault!=fault) {
            h->fault=fault;
            h->strength=4;
            h->since=0;
            campaign_dispatch(id,EV_ESCALATE,11);
        }
    } else if (h->fault==BELT || h->fault==RAID || (h->fault==STRIKE && !s->debt)) {
        h->fault=CLEAR;
        h->since=0;
        h->timer=9;
        campaign_dispatch(id,EV_FIX,0);
    } else if (h->fault==DRY) {
        for (uint8_t i=0;i<s->machine_count;++i) {
            SimMachine *m=&s->machines[i];
            if ((m->kind==B_DRILL || m->kind==B_HEAVY_DRILL) && m->connected && m->hp) {
                uint8_t n=id==R.active ? world_terrain_cells[m->y+1u][m->x] :
                                        PIT(id).terrain[m->y+1u][m->x];
                if (n && n<128u) { h->fault=CLEAR; break; }
            }
        }
    }
}

#ifdef MINE_HOURS
#include "hours/shift.inc"
#else
static void gang(uint8_t id)
{
    Holding *h=&R.site[id];
    SimState *s=engine(id);
    uint8_t units=0,gross=0,drills=0,working=0;
    uint8_t capacity=3u+h->rank;
    uint8_t (*terrain)[WORLD_W]=id==R.active ? world_terrain_cells : PIT(id).terrain;
    uint8_t duty=(R.site[DEPOT_YARD].owned && !R.site[DEPOT_YARD].fault) ? 2 : 4;
#ifdef MINE_TRIAL
    uint8_t longer=TRIAL_ON(T_SEAMS) && s->sold;
#endif
    if (rail_city(id)) --duty;
    if (s->debt) {
        /* Operating arrears belong to the original service accounts.
         * Reopen under personal command to clear them from freight. */
        h->fault=STRIKE;
        return;
    }
    for (uint8_t i=0;i<s->machine_count;++i) {
        SimMachine *m=&s->machines[i];
        if (m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) continue;
        ++drills;
        if (!m->hp || !m->connected) continue;
        uint8_t *stock=&terrain[m->y+1u][m->x];
        if (!*stock || *stock>=0x80u) continue;
        /* A second working face adds a crew. A disconnected, broken
         * or exhausted rig cannot make the first one more productive. */
        if (++working==2u) capacity+=2u;
        if (units>=capacity) continue;
        uint8_t n=m->kind==B_DRILL ? 3u : 5u;
#ifdef MINE_TRIAL
        if (longer) n=m->kind==B_DRILL ? 2u : 3u;
#endif
        if (n>capacity-units) n=capacity-units;
        if (n>*stock) n=*stock;
        *stock-=n;
        gross+=n*sim_ore_price(m->tier);
        units+=n;
        if (id==R.active && !*stock) {
            world_revise_rows(m->y+1u,m->y+1u);
            world_revise_render();
        }
    }
    if (!units) {
        h->fault=DRY;
        h->since=0;
        campaign_dispatch(id,EV_EMPTY,0);
        return;
    }
    uint8_t note=id==HOME_PIT ? campaign_share(gross,drills) : 0;
    /* A funded pit can already be full. Close the shift before fitting
     * its proceeds into the two 16-bit balances, leaving any change in
     * the till if the next envelope cannot carry all the surplus. */
    uint32_t till=(uint32_t)s->cash+gross-note;
    s->revenue+=gross;
    s->sold+=units;
    s->extracted+=units;
    if (duty>till) duty=(uint8_t)till;
    till-=duty;
    s->wages_paid+=duty>>1;
    s->fuel_paid+=duty-(duty>>1);
    h->earned=campaign_total(h->earned,gross);
    h->spent=campaign_total(h->spent,duty+note);
    h->units=units;
    h->gross=gross;
    h->cost+=duty+note;
    R.extracted+=units;
    /* A tithe conveys the whole cargo, even the retained sample. */
    if (note<gross && h->cargo<97u) h->cargo+=1u+(units>=4u);
    if (till>SHIFT_RESERVE) {
        uint16_t remit=65535u-h->remitted;
        if (till-SHIFT_RESERVE<remit) remit=(uint16_t)(till-SHIFT_RESERVE);
        h->remitted+=remit;
        till-=remit;
    }
    s->cash=till>65535u ? 65535u : (uint16_t)till;
}

#endif

static void supporting(uint8_t id)
{
    Holding *h=&R.site[id];
    uint8_t rent=h->rank+1u;
#ifdef MINE_HOURS
    rent+=hours_gear_rent(id);
#endif
    if (id==DEPOT_YARD) rent+=campaign_count(N_PITS);
    if (id>=DISTRICT) rent+=R.votes[id-DISTRICT]>1u;
    h->units=0;
    h->gross=rent;
    h->remitted+=rent;
    h->earned=campaign_total(h->earned,rent);
}

void campaign_industry(void) MINE_BANKED
{
    for (uint8_t i=0;i<TITLES;++i) {
        Holding *h=&R.site[i];
        if (!h->owned) continue;
        uint8_t remote=i<PITS && i!=R.active;
        if (remote) campaign_bank(PIT_BANK+i,1);
        if (h->due) {
            if (h->due==1u) campaign_deliver(i);
            else --h->due;
        }
        if (i<PITS) campaign_credit(i);
        h->units=h->gross=h->cost=0;
        if (!R.looking || i!=R.active) {
            campaign_incident(i);
            if (!h->fault) {
                if (i<PITS) gang(i);
                else supporting(i);
            }
        } else campaign_accounts(1);
        /* Ward books close after politics and the scheduled refinements. */
        if (i<DISTRICT) campaign_report(i,0);
        if (remote) campaign_bank(BOOK_BANK,1);
    }
}

uint8_t campaign_next(void) MINE_BANKED
{
    if (!R.ready || R.ending) return CLOSED;
#ifdef MINE_HOURS
    if (!R.looking && !R.route) hours_buy_coal();
#endif
    ++R.turn;
    tender_bell();
#ifdef MINE_HOURS
    if (!R.looking) hours_plans();
#elif defined(MINE_TRIAL)
    if (TRIAL_ON(T_STEWARD) && !R.looking) trial_stewards();
#endif
    campaign_industry();
    rail_shift();
    reach_shift();
    campaign_politics();
    campaign_market();
    street_shift();
#ifdef MINE_HOURS
    hours_shift();
#endif
    for (uint8_t i=DISTRICT;i<TITLES;++i) campaign_report(i,0);
    campaign_reckoning();
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    score_shift();
#endif
    return OKAY;
}
