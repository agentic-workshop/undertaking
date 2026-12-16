#include "menu/cash.h"
/* A paid roster turns out even when its drill is idle. No new payroll
 * is signed during a full stoppage. Lack of coal never means dry rock. */
extern uint8_t wages_owed;
static uint8_t sign_gang(uint8_t id,SimState *s,Holding *h)
{
    uint8_t bill=hours_crew_pay(id);
    HRS.crew[id].wages=0;
    if (s->debt) { h->fault=STRIKE; return 0; }
    if (!bill) return 0;
    uint8_t paid=s->cash<bill ? (uint8_t)s->cash : bill;
    s->cash-=paid;
    s->wages_paid+=paid;
    h->cost+=paid;
    h->spent=campaign_total(h->spent,paid);
    HRS.crew[id].wages=paid;
    if (paid==bill) return 1;
    uint8_t shortfall=bill-paid;
    if (id==R.active) wages_owed+=shortfall;
    else PIT(id).wages+=shortfall;
    s->debt+=shortfall;
    h->fault=STRIKE;
    h->since=0;
    h->strength=1;
    campaign_dispatch(id,EV_ESCALATE,shortfall);
    return 0;
}

static void gang(uint8_t id)
{
    Holding *h=&R.site[id];
    SimState *s=engine(id);
    if (!sign_gang(id,s,h)) return;
    uint8_t (*terrain)[WORLD_W]=id==R.active ? world_terrain_cells : PIT(id).terrain;
    uint8_t drills=0,ready=0,faces=0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if (m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) continue;
        ++drills;
        if (!m->connected || !m->hp) continue;
        uint8_t stock=terrain[m->y+1u][m->x];
        if (!stock || stock>=WORLD_CELL_FLOOR) continue;
        ++faces;
        if (hours_staffed(id,i)) ++ready;
    }
    if (!faces) {
        h->fault=DRY;
        h->since=0;
        campaign_dispatch(id,EV_EMPTY,0);
        return;
    }
    if (!ready) return;
    uint8_t ticks=hours_fuel_remote(id,s);
    if (!ticks) return;
    uint8_t boost=hours_gear_output(id)+hours_post_talent(id,HS_DRILL_ROSTER);
    uint8_t limit=3u+h->rank+(ready>=2u ? 2u : 0u)+boost;
    if (rail_city(id)) ++limit;
    if (R.site[DEPOT_YARD].owned && !R.site[DEPOT_YARD].fault) ++limit;
    uint8_t units=0,gross=0,coal=0;
    /* Fill the bunker before shipping saleable lots. A full bunker
     * leaves unbroken coal at its actual coordinate. */
    for (uint8_t pass=0;pass<2u;++pass) {
        for (uint8_t i=0;i<s->machine_count && units+coal<limit;++i) {
            const SimMachine *m=&s->machines[i];
            if ((m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) ||
                !m->connected || !m->hp || !hours_staffed(id,i)) continue;
            uint8_t *stock=&terrain[m->y+1u][m->x];
            if (!*stock || *stock>=WORLD_CELL_FLOOR) continue;
            uint8_t fuel=hours_coal(s->seed,m->x,m->y);
            if (fuel==(pass!=0)) continue;
            uint8_t n=m->kind==B_DRILL ? 3u : 5u;
            if (s->sold) --n;
            if (!fuel) { n+=boost; boost=0; }
            if (ticks<FIELD_TICKS) n=1u+((uint16_t)(n-1u)*ticks)/FIELD_TICKS;
            if (n>*stock) n=*stock;
            if (n>limit-units-coal) n=limit-units-coal;
            if (fuel) {
                n=hours_fuel_store(id,n);
                if (!n) continue;
                coal+=n;
            } else {
                units+=n;
                gross+=n*sim_ore_price(m->tier);
            }
            *stock-=n;
            if (id==R.active && !*stock) {
                world_revise_rows(m->y+1u,m->y+1u);
                world_revise_render();
            }
        }
    }
    if (id==R.active) hours_fuel_fetch(id);
    if (!units) return;
    uint8_t note=id==HOME_PIT ? campaign_share(gross,drills) : 0u;
    uint32_t till=(uint32_t)s->cash+gross-note;
    s->sold+=units;
    s->extracted+=units;
    s->revenue+=gross;
    h->earned=campaign_total(h->earned,gross);
    h->spent=campaign_total(h->spent,note);
    h->gross=gross;
    h->cost+=note;
    h->units=units;
    R.extracted=campaign_total(R.extracted,units);
    if (note<gross && h->cargo<97u) h->cargo+=1u+(units>=4u);
    /* Keep a full payroll for this crew plus the first yellow dollar.
     * The active crew can have a different headcount. */
    uint32_t spare=pit_surplus(till,(uint16_t)HRS.crew[id].hands*HOURS_CREW_RATE);
    if (spare) {
        uint16_t remit=65535u-h->remitted;
        if (spare<remit) remit=(uint16_t)spare;
        h->remitted+=remit;
        till-=remit;
    }
    s->cash=till>65535u ? 65535u : (uint16_t)till;
}
