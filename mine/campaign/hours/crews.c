#include <string.h>
#include "campaign.h"
#include "workers.h"
#include "geology.h"
#include "fuel.h"

static uint8_t hours_field_posts[3];
uint8_t hours_field_pay;

typedef char CrewStationsFit[HOURS_CREW_SLOTS==SIM_MACHINE_CAPACITY ? 1 : -1];

static uint8_t station_kind(uint8_t kind)
{
    return kind==B_DRILL || kind==B_HEAVY_DRILL || kind==B_TURRET || kind==B_ARC;
}

static uint8_t post_mask(uint8_t index)
{
    return (uint8_t)(1u<<(index&7u));
}

static uint8_t posted(const uint8_t *posts,uint8_t index)
{
    return (posts[index>>3]&post_mask(index))!=0;
}

static uint8_t posts_count(const uint8_t *posts)
{
    uint8_t n=0;
    for (uint8_t i=0;i<3u;++i) {
        uint8_t bits=posts[i];
        while (bits) {
            bits&=bits-1u;
            ++n;
        }
    }
    return n;
}

uint8_t hours_worker(uint8_t index) MINE_BANKED
{
    return index<HOURS_CREW_SLOTS && posted(hours_field_posts,index);
}

uint8_t hours_staffed(uint8_t pit,uint8_t index) MINE_BANKED
{
    return pit<PITS && index<HOURS_CREW_SLOTS && posted(HRS.crew[pit].assigned,index);
}

/* A signed ore reading omits damaged and isolated machines. Read the
 * actual face at the mine before telling its owner to prospect elsewhere.
 * A working path takes precedence over any number of abandoned drills. */
uint8_t hours_rig_check(uint8_t pit,uint8_t *station) MINE_BANKED
{
    *station=NONE;
    if (pit>=PITS || pit!=R.active || R.travelling || pit!=R.where)
        return pit<TITLES ? R.site[pit].known.fault : CLEAR;
    uint8_t fault=R.site[pit].fault;
    if (fault && fault!=DRY) return fault;
    uint8_t best=HP_NO_RIG,fire=HRS.crew[pit].bunker;
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        if (m->kind==B_BOILER && m->hp && m->timer) fire=1;
        if ((m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) ||
            m->x>=WORLD_W || m->y>=WORLD_H-1u) continue;
        uint8_t n=world_terrain_cells[m->y+1u][m->x];
        uint8_t reason;
        if (!n || n>=WORLD_CELL_FLOOR) reason=HP_DRY;
        else if (!m->hp) reason=HP_BROKEN;
        else if (!m->connected) reason=HP_CUT;
        else if (!hours_staffed(pit,i)) reason=HP_VACANT;
        else if (hours_coal(mine_sim.seed,m->x,m->y)) reason=HP_COAL_ONLY;
        else reason=HP_COLD;
        if (reason>best) {
            best=reason;
            *station=i;
        }
    }
    if (best==HP_COAL_ONLY && HRS.crew[pit].bunker>=HH_BUNKER_MAX) return HP_COAL_FULL;
    if (best==HP_COLD && fire) return CLEAR;
    return best;
}

uint8_t hours_crew_posted(uint8_t pit) MINE_BANKED
{
    return pit<PITS ? posts_count(HRS.crew[pit].assigned) : 0;
}

uint8_t hours_crew_pay(uint8_t pit) MINE_BANKED
{
    if (pit>=PITS) return 0;
    uint8_t hands=HRS.crew[pit].hands;
    return hands ? hands+1u : 0;
}

uint8_t hours_crew_sane(void) MINE_BANKED
{
    for (uint8_t pit=0;pit<PITS;++pit) {
        const HoursCrew *crew=&HRS.crew[pit];
        if (crew->hands>HOURS_CREW_SLOTS || posts_count(crew->assigned)>crew->hands) return 0;
        if (!R.site[pit].owned && pit!=HOME_PIT && crew->hands) return 0;
    }
    return 1;
}

void hours_crew_bootstrap(void) MINE_BANKED
{
    hours_field_posts[0]=HOURS_CREW_STARTER;
    hours_field_posts[1]=hours_field_posts[2]=0;
    hours_field_pay=HOURS_CREW_RATE;
}

void hours_crew_fetch(uint8_t id) MINE_BANKED
{
    if (id>=PITS) return;
    const HoursCrew *crew=&HRS.crew[id];
    memcpy(hours_field_posts,crew->assigned,sizeof hours_field_posts);
    hours_field_pay=crew->hands*HOURS_CREW_RATE;
}

void hours_crew_archive(uint8_t id) MINE_BANKED
{
    if (id<PITS && id==R.active)
        memcpy(HRS.crew[id].assigned,hours_field_posts,sizeof hours_field_posts);
}

void hours_crew_init(uint8_t id,uint8_t legacy) MINE_BANKED
{
    if (id>=PITS || (legacy && !R.site[id].owned)) return;
    HoursCrew *crew=&HRS.crew[id];
    crew->assigned[0]=HOURS_CREW_STARTER;
    crew->assigned[1]=crew->assigned[2]=0;
    crew->hands=1;
    if (!legacy && id==R.active) hours_crew_fetch(id);
}

void hours_crew_inherit(uint8_t pit) MINE_BANKED
{
    if (pit>=PITS || !R.site[pit].owned) return;
    uint8_t posts[3]={0,0,0};
    uint8_t old=campaign_bank(PIT_BANK+pit,0);
    const SimState *sim=&PIT(pit).sim;
    for (uint8_t i=0;i<sim->machine_count;++i)
        if (station_kind(sim->machines[i].kind)) posts[i>>3]|=post_mask(i);
    campaign_bank(old,0);
    HoursCrew *crew=&HRS.crew[pit];
    memcpy(crew->assigned,posts,sizeof posts);
    crew->hands=posts_count(posts);
}

/* Retirement compacts all machine-indexed state by one. The relieved hand
 * remains employed, and hot field and book then reflect the same vacancies. */
void hours_crew_remove(uint8_t index) MINE_BANKED
{
    if (index>=HOURS_CREW_SLOTS) return;
    uint8_t byte=index>>3;
    uint8_t keep=post_mask(index)-1u;
    uint8_t first=hours_field_posts[byte]&keep;
    for (uint8_t i=byte;i<3u;++i) {
        uint8_t next=i<2u ? hours_field_posts[i+1u]<<7 : 0;
        hours_field_posts[i]=(hours_field_posts[i]>>1)|next;
    }
    hours_field_posts[byte]=(hours_field_posts[byte]&~keep)|first;
    uint8_t old=campaign_bank(BOOK_BANK,0);
    hours_crew_archive(R.active);
    campaign_bank(old,0);
}

static void copy_station(HoursStation *out,const SimMachine *m,uint8_t index)
{
    out->index=index;
    out->kind=m->kind;
    out->x=m->x;
    out->y=m->y;
    out->hp=m->hp;
    out->max_hp=m->max_hp;
}

uint8_t hours_crew_station(uint8_t pit,uint8_t index,HoursStation *out) MINE_BANKED
{
    if (pit>=PITS || !R.site[pit].owned) return 0;
    uint8_t remote=pit!=R.active;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,0) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint8_t found=index<sim->machine_count && station_kind(sim->machines[index].kind);
    if (found && out) copy_station(out,&sim->machines[index],index);
    if (remote) campaign_bank(old,0);
    return found;
}

uint8_t hours_crew_stations(uint8_t pit,uint8_t start,HoursStation *out,uint8_t max) MINE_BANKED
{
    if (pit>=PITS || !R.site[pit].owned) return 0;
    uint8_t remote=pit!=R.active;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,0) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint8_t n=0;
    for (uint8_t i=0;i<sim->machine_count;++i) {
        const SimMachine *m=&sim->machines[i];
        if (!station_kind(m->kind)) continue;
        if (n>=start && n-start<max) copy_station(out+n-start,m,i);
        ++n;
    }
    if (remote) campaign_bank(old,0);
    return n;
}

uint8_t hours_crew_quote(uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg>>6, order=arg&63u;
    if (pit>=PITS || !R.site[pit].owned) return BAD_SITE;
    const HoursCrew *crew=&HRS.crew[pit];
    if (order==HOURS_CREW_HIRE) {
        if (crew->hands>=HOURS_CREW_SLOTS) return FULL;
        return campaign_enough(HOURS_CREW_FEE) ? OKAY : SHORT_CASH;
    }
    uint8_t busy=posts_count(crew->assigned);
    if (order==HOURS_CREW_DISCHARGE) return crew->hands>busy ? OKAY : INSUFFICIENT;
    if (order>HOURS_CREW_DISCHARGE) return BAD_SITE;
    uint8_t index=order;
    if (order>=HOURS_CREW_RELIEVE) index-=HOURS_CREW_RELIEVE;
    if (!hours_crew_station(pit,index,0)) return BAD_SITE;
    uint8_t has_hand=posted(crew->assigned,index);
    if (order>=HOURS_CREW_RELIEVE) return has_hand ? OKAY : ALREADY;
    if (has_hand) return ALREADY;
    return crew->hands>busy ? OKAY : INSUFFICIENT;
}

uint8_t hours_crew_order(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code!=ACT_CREW) return BAD_SITE;
    uint8_t result=hours_crew_quote(arg);
    if (result!=OKAY) return result;
    uint8_t pit=arg>>6, order=arg&63u;
    HoursCrew *crew=&HRS.crew[pit];
    if (order==HOURS_CREW_HIRE) {
        campaign_pay(HOURS_CREW_FEE);
        ++crew->hands;
    } else if (order==HOURS_CREW_DISCHARGE) --crew->hands;
    else {
        uint8_t index=order;
        if (order>=HOURS_CREW_RELIEVE) {
            index-=HOURS_CREW_RELIEVE;
            crew->assigned[index>>3]&=~post_mask(index);
        } else crew->assigned[index>>3]|=post_mask(index);
    }
    if (pit==R.active) hours_crew_fetch(pit);
    R.act_value=crew->hands;
    R.act_cost=order==HOURS_CREW_HIRE ? HOURS_CREW_FEE : 0;
    return OKAY;
}
