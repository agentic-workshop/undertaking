#include "campaign.h"
#include <string.h>
#ifdef MINE_HOURS
#include "hours/leaders.h"
#include "hours/risk.h"
#include "hours/fuel.h"
#include "hours/shift_dial.h"
#endif

/* A receipt, a physical cargo and its money travel together. Only the
 * report actually received by the House is public in a remote ledger. */
static SimState *engine(uint8_t id)
{
    return id==R.active ? &mine_sim : &PIT(id).sim;
}

uint8_t campaign_yield(uint8_t pit) MINE_BANKED
{
    const SimState *s=engine(pit);
    uint8_t n=0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if ((m->kind==B_DRILL || m->kind==B_HEAVY_DRILL) && m->connected && m->hp) ++n;
    }
    return n;
}

static uint16_t ore(uint8_t id)
{
    const SimState *s=engine(id);
    uint16_t count=0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if (m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) continue;
        if (m->hp && m->connected) {
#ifdef MINE_HOURS
            /* The mine statement is a saleable ore reserve. A coal face
             * heats this pit and never produces its named warehouse good. */
            if (hours_coal(s->seed,m->x,m->y)) continue;
#endif
            uint8_t amount=id==R.active ? world_terrain_cells[m->y+1u][m->x] :
                                          PIT(id).terrain[m->y+1u][m->x];
            if (amount<0x80u) count+=amount;
        }
    }
    return count;
}

static void seal(uint8_t id,Ledger *l)
{
#ifdef MINE_HOURS
    hours_mail_risk(id);
#endif
    Holding *h=&R.site[id];
    l->tick=R.turn;
    if (id>=DISTRICT) l->sway=R.votes[id-DISTRICT];
    l->till=id<PITS ? engine(id)->cash : h->earned;
    l->stock=id<PITS ? ore(id) : h->spent;
    l->fault=h->fault;
#ifdef MINE_HOURS
    /* A successor may have reported for duty while the previous dispatch
     * was in transit. The casualty and the signatory then differ. */
    l->officer=h->last==EV_KILLED && h->charge==h->officer ? 0 : h->officer;
#else
    l->officer=h->last==EV_KILLED ? 0 : h->officer;
#endif
    l->strength=h->strength;
    l->incident=h->last;
    l->charge=h->charge;
    l->units=h->units;
    l->gross=h->gross;
    l->cost=h->cost;
    l->cargo=h->cargo;
    h->cargo=0;
    if (id==HOME_PIT) {
        /* A quiet second sale is itself news. Show the owner only
         * what was true when this particular report was sealed. */
        l->audit=house.inspected;
        if (house.loan==GROWTH_NOTE && !l->audit && house.sales>=2u) l->audit=AUDIT_SKIPPED;
        l->balance=house.balance;
        l->note=house.paid;
    }
    h->last=h->charge=0;
}

static void receive(uint8_t id,Ledger *l,uint16_t money)
{
#ifdef MINE_HOURS
    hours_deliver_risk(id);
#endif
    Holding *h=&R.site[id];
    if (l->incident) {
        campaign_record(l->incident,id,l->charge);
        /* Bad news can overtake a recall. The officer contributes
         * nothing after death, but the roster changes only on receipt. */
        if (l->incident==EV_KILLED && l->charge && l->charge<=STAFF) {
            uint8_t lost=l->charge;
            R.officer[lost-1u].dead=DEAD;
            if (R.regent==lost) R.regent=0;
            for (uint8_t i=0;i<TITLES;++i) {
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
                if (i<PITS && R.trial_permit[i]==lost) R.trial_permit[i]=PERMIT_REVIEW;
#endif
                if (R.site[i].officer==lost) R.site[i].officer=0;
                if (R.site[i].known.officer==lost) R.site[i].known.officer=0;
            }
#ifdef MINE_HOURS
            hours_leader_lost(lost-1u);
            house.foreman=hours_is_shaw(R.site[0].officer);
#else
            house.foreman=R.site[0].officer==1;
#endif
        }
#ifndef MINE_HOURS
        if (l->incident==EV_FIX && l->charge && l->officer) {
            Officer *o=&R.officer[l->officer-1u];
            if (o->victories<255) ++o->victories;
        }
#endif
    }
    if (money) campaign_gain(money);
    if (l->cargo && h->product<GOODS) {
        uint8_t *stock=&R.inventory[h->product];
        if (l->cargo>99u-*stock) {
            /* A full warehouse sells overflow at a discount. */
            campaign_gain((l->cargo-(99u-*stock))*2u);
            *stock=99u;
        } else *stock+=l->cargo;
    }
    if (id==HOME_PIT && l->audit!=R.old_note) {
        R.old_note=l->audit;
        if (l->audit!=AUDIT_SKIPPED) campaign_record(EV_AUDIT,id,l->audit);
    }
}

void campaign_deliver(uint8_t id) MINE_BANKED
{
    Holding *h=&R.site[id];
    if (!h->due) return;
    memcpy(&h->known,&h->letter,sizeof h->known);
    receive(id,&h->known,h->bag);
    h->bag=h->due=0;
}

void campaign_report(uint8_t id,uint8_t forced) MINE_BANKED
{
    Holding *h=&R.site[id];
    if (!h->owned) return;
    uint8_t delay=forced ? 0 : campaign_delay(id);
    if (!delay) {
        campaign_deliver(id);
        seal(id,&h->known);
        receive(id,&h->known,h->remitted);
    } else {
        if (h->due) return;
        h->due=delay;
        seal(id,&h->letter);
        h->bag=h->remitted;
    }
    h->remitted=0;
}

void campaign_dispatch(uint8_t id,uint8_t message,uint8_t charge) MINE_BANKED
{
    Holding *h=&R.site[id];
    if (h->last==EV_KILLED || (message==EV_GUARD && h->last)) return;
#ifdef MINE_HOURS
    hours_clear_risk(id);
#endif
    h->last=message;
    h->charge=charge;
}

/* A command session can retire several drills between ticks. Make room
 * for their actual salvage values on entry and after each truck. Send
 * only the excess with the next statement. A truck is already posted
 * when this runs, so a till smaller than the truck has wrapped once. */
static void room_for_salvage(Holding *h,uint8_t truck)
{
    uint16_t limit=65535u;
    if (mine_sim.cash>=truck && mine_sim.cash<=65535u-SIM_MACHINE_CAPACITY*127u) return;
    for (uint8_t i=0;i<mine_sim.machine_count;++i) limit-=mine_sim.drill_basis[i]>>1;
    if (mine_sim.cash<truck || mine_sim.cash>limit) {
        uint16_t excess=mine_sim.cash-limit;
        h->remitted=campaign_total(h->remitted,excess);
        mine_sim.cash=limit;
    }
}

uint8_t campaign_sale(uint8_t amount) MINE_BANKED
{
    /* The mine keeps the actual payment. A sample retained from every
     * freight sale reaches the House inventory along with the next bill. */
    uint8_t old=campaign_bank(BOOK_BANK,0);
    Holding *h=&R.site[R.active];
    if (h->cargo<99u && !(R.active==HOME_PIT && house.loan==TITHES && house.balance)) ++h->cargo;
    room_for_salvage(h,amount);
    R.last_sale=amount;
#ifdef MINE_TRIAL
    if (amount && TRIAL_ON(T_SEAMS)) trial_set_pace();
#endif
    uint8_t first=R.active==HOME_PIT;
    campaign_bank(old,0);
    return first;
}

/* Count the actual ore in a truck and all service payments, including
 * the founding creditor's share. Entering or leaving the lens can't
 * double count a sale, even in a fraction of a shift. */
void campaign_accounts(uint8_t post) MINE_BANKED
{
    const SimState *s=&mine_sim;
    Holding *h=&R.site[R.active];
    if (!post) room_for_salvage(h,0);
    /* Mine meter differences intentionally use unsigned wrap, unlike
     * the lifetime holding totals to which each difference is posted. */
    uint16_t spent=s->wages_paid+s->fuel_paid+s->spent;
    if (R.active==HOME_PIT) spent+=house.paid;
    if (post) {
        uint16_t units=s->sold-R.field_sales;
        uint16_t gross=s->revenue-R.field_income,cost=spent-R.field_cost;
        if (units || gross || cost) {
            h->earned=campaign_total(h->earned,gross);
            h->spent=campaign_total(h->spent,cost);
            h->gross=gross;
            h->cost=cost;
            h->units=units>255 ? 255 : (uint8_t)units;
#ifdef MINE_HOURS
            R.extracted=campaign_total(R.extracted,units);
#else
            R.extracted+=units;
#endif
        }
    }
    R.field_sales=s->sold;
    R.field_income=s->revenue;
    R.field_cost=spent;
}

void campaign_tick(void) MINE_BANKED
{
    uint8_t old=campaign_bank(BOOK_BANK,0);
    uint8_t field=0u;
    if (R.ready && R.looking) field=++R.field_timer;
    if (field==FIELD_TICKS) {
        uint8_t awake=R.crisis;
        R.field_timer=0;
#ifdef MINE_HOURS
        hours_fuel_archive(R.active);
        hours_crew_archive(R.active);
#endif
        campaign_next();
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        uint16_t turn=R.turn;
        shift_dial_dirty=(uint16_t)(turn-1u)<99u ? (uint8_t)turn : SHIFT_DIAL_FULL_DRUM;
#endif
        if (R.ending || (R.crisis && !awake)) {
            R.shown=2;
            campaign_open();
            house.page=H_CAMPAIGN;
        }
    }
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    else if (field && !(field%(FIELD_TICKS/4u)))
        shift_dial_dirty=SHIFT_DIAL_CLEAR+((field/(FIELD_TICKS/4u))&3u);
    else if (field==1u && shift_dial_dirty==SHIFT_DIAL_COMPLETE)
        shift_dial_dirty=SHIFT_DIAL_CLEAR;
#endif
    campaign_bank(old,0);
}
