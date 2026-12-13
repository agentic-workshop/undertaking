/* ONO-142 native R8 observations. See README.md for the opening, policies,
 * classification, accounting scope and limits. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "album.h"

Album album; /* country.c links its presentation entry points on the host. */

enum Layout { WEST, EAST, LOWER, TURRET, DEEP_ROUTE };
enum Mode { FIELD, DESK, ORRA };
enum Staff { NONE_HIRED, SHAW, BEST };
enum { HORIZON=48, SAMPLE_SIZE=256, MONEY_FIXTURE=180 };
enum Stall { DRAINED, STRANDED, EQUIPMENT, ARREARS, ROUTE, TRANSIT, STALLS };

typedef struct {
    const char *name;
    enum Layout layout;
    enum Mode mode;
    enum Staff staff;
    uint8_t patrol, upkeep, recovery;
} Plan;

static const Plan plans[]={
    {"west_field",WEST,FIELD,NONE_HIRED,0,1,0},
    {"west_desk",WEST,DESK,NONE_HIRED,0,0,0},
    {"west_orra",WEST,ORRA,NONE_HIRED,0,0,0},
    {"east_field",EAST,FIELD,NONE_HIRED,0,1,0},
    {"east_field_leave",EAST,FIELD,NONE_HIRED,0,0,0},
    {"east_desk",EAST,DESK,NONE_HIRED,0,0,0},
    {"east_orra",EAST,ORRA,NONE_HIRED,0,0,0},
    {"lower_field",LOWER,FIELD,NONE_HIRED,0,1,0},
    {"lower_orra",LOWER,ORRA,NONE_HIRED,0,0,0},
    {"turret_field",TURRET,FIELD,NONE_HIRED,0,1,0},
    {"turret_orra",TURRET,ORRA,NONE_HIRED,0,0,0},
    {"deep_field",DEEP_ROUTE,FIELD,NONE_HIRED,0,1,0},
    {"deep_field_leave",DEEP_ROUTE,FIELD,NONE_HIRED,0,0,0},
    {"deep_orra",DEEP_ROUTE,ORRA,NONE_HIRED,0,0,0},
    {"deep_shaw_patrol",DEEP_ROUTE,ORRA,SHAW,1,0,0},
    {"east_shaw",EAST,ORRA,SHAW,0,0,0},
    {"east_patrol",EAST,ORRA,NONE_HIRED,1,0,0},
    {"east_shaw_patrol",EAST,ORRA,SHAW,1,0,0},
    {"east_best_patrol",EAST,ORRA,BEST,1,0,0},
    {"east_shaw_return",EAST,ORRA,SHAW,0,0,1}
};

static const uint16_t reference[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};

typedef struct {
    unsigned material, installed, accessible, loose, hp, fault, boiler, crane;
} Stock;

typedef struct {
    unsigned field_ticks, field_shifts, abstract_shifts, travel_shifts;
    unsigned first_ship, last_ship, first_tick, last_tick, shipments, productive;
    unsigned first_post, last_post, posted_at_12, till_at_12, traveling_at_12;
    unsigned till_at_24, posted_at_24, traveling_at_24;
    unsigned damage_field, damage_field_at_last_ship, damage_abstract, incident_repair;
    unsigned incidents_fixed, guards, losses, peak_pending;
    unsigned first_incident, first_known_incident, stalled[STALLS];
    unsigned first_depletion, first_dry, field_repairs, field_bills, return_trips, owner_repairs;
    unsigned owner_bills, roundtrip_orders, denied_repairs, late_returns, repairs_before_loss;
    unsigned previous_sold, previous_receipts, previous_officer_state;
    unsigned initial_sold, initial_spent, initial_receipts;
    unsigned initial_till, initial_house, initial_fuel, initial_wages, initial_creditor;
    unsigned initial_pit_setup, pit_setup_meter, initial_house_setup, deposits, staff_cost, strength;
    unsigned officer, opening_trip;
    int64_t cash_audit;
    Stock opening;
} Trial;

static Trial *record;

static void order(uint8_t act,uint8_t target)
{
    unsigned result=campaign_act(act,target);
    if (result!=OKAY)
        fprintf(stderr,"%04x shift %u order %u/%u gave %u (House $%u, till $%u)\n",
                R.seed,R.turn,act,target,result,R.cash,mine_sim.cash);
    assert(result==OKAY);
}

static void build(uint8_t x,uint8_t y,uint8_t item)
{
    unsigned result=sim_build(x,y,item);
    if (result!=P_OK)
        fprintf(stderr,"%04x at %u,%u item %u gave %s (till $%u)\n",
                R.seed,x,y,item,world_reason_text(result),mine_sim.cash);
    assert(result==P_OK);
}

static void launch(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned n=0;n<H_FIRST_BREAK+16u && house.page==H_TOWN;++n) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(R.ready && R.looking && R.active==HOME_PIT && !R.turn);
    house_enter();
}

static int drill(uint8_t kind)
{
    return kind==B_DRILL || kind==B_HEAVY_DRILL;
}

static Stock stock(void)
{
    Stock a={0};
    const SimState *s=&mine_sim;
    a.loose=s->lift.load+s->crane_load+s->truck_load;
    a.hp=s->lift.hp;
    for (unsigned i=0;i<SIM_CART_COUNT;++i) a.loose+=s->carts[i].load;
    for (unsigned i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        a.hp+=m->hp;
        a.boiler+=m->kind==B_BOILER && m->hp;
        a.crane+=m->kind==B_CRANE && m->hp;
        if (!drill(m->kind)) continue;
        unsigned ore=world_ore_remaining(m->x,m->y);
        a.installed+=ore;
        if (m->connected && m->hp) a.accessible+=ore;
        a.loose+=m->ore;
    }
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y;++y)
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x)
            a.material+=world_ore_remaining(x,y);
    a.fault=R.site[HOME_PIT].fault;
    return a;
}

static int64_t conserved_cash(void)
{
    const SimState *s=&mine_sim;
    const Holding *h=&R.site[HOME_PIT];
    return (int64_t)s->cash+R.cash+h->bag+h->remitted+s->spent+s->fuel_paid+
           s->wages_paid+house.paid+R.expenses-s->revenue;
}

static void audit(const Trial *t,Stock a)
{
    const SimState *s=&mine_sim;
    const Holding *h=&R.site[HOME_PIT];
    assert(R.active==HOME_PIT && campaign_count(N_PITS)==1);
    assert(a.material+s->extracted==t->opening.material+t->initial_sold+t->opening.loose);
    assert(s->extracted==s->sold+a.loose);
    assert(a.accessible<=a.installed && a.installed<=a.material);
    assert((unsigned)R.cash+R.expenses==R.receipts);
    assert(conserved_cash()==t->cash_audit);
    assert(h->earned==s->revenue && R.extracted==s->sold);
    assert(R.inventory[h->product]<99u);
}

static unsigned classify(Stock a)
{
    if (!a.installed && !a.loose) return DRAINED;
    if (mine_sim.debt || a.fault==STRIKE) return ARREARS;
    if (!mine_sim.lift.hp || !a.boiler || !a.crane ||
        a.fault==BELT || a.fault==RAID) return EQUIPMENT;
    if (!a.installed && !R.looking) return STRANDED;
    if (!a.accessible && a.installed) return ROUTE;
    return TRANSIT;
}

static void receipt(Trial *t)
{
    if (R.receipts==t->previous_receipts) return;
    assert(R.receipts>t->previous_receipts);
    if (!t->first_post) t->first_post=R.turn;
    t->last_post=R.turn;
    t->previous_receipts=R.receipts;
}

static void notice(Trial *t)
{
    const Holding *h=&R.site[HOME_PIT];
    if (!t->first_known_incident && h->known.fault && h->known.fault!=DRY)
        t->first_known_incident=R.turn;
    if (t->officer) {
        unsigned death=R.officer[t->officer-1u].dead;
        if (!t->previous_officer_state && death) ++t->losses;
        t->previous_officer_state=death;
    }
}

/* Only the shifts.c definition is renamed at compile time. Route and field
 * callers still use campaign_next and we forward once to the native code. */
uint8_t life_native_next(void);

void life_native_dispatch(uint8_t id,uint8_t event,uint8_t charge);

void campaign_dispatch(uint8_t id,uint8_t event,uint8_t charge)
{
    if (record && id==HOME_PIT && event==EV_GUARD) ++record->guards;
    life_native_dispatch(id,event,charge);
}

uint8_t campaign_next(void)
{
    if (!record) return life_native_next();
    Trial *t=record;
    unsigned before_hp=0;
    unsigned before_spent=mine_sim.spent;
    if (!R.looking) before_hp=stock().hp;
    uint8_t result=life_native_next();
    assert(result==OKAY && !R.ending);
    const Holding *h=&R.site[HOME_PIT];
    Stock a=stock();
    if (R.looking) ++t->field_shifts;
    else {
        ++t->abstract_shifts;
        if (R.travelling) ++t->travel_shifts;
        assert(a.hp<=before_hp);
        t->damage_abstract+=before_hp-a.hp;
        if (mine_sim.spent>before_spent) {
            t->incident_repair+=mine_sim.spent-before_spent;
            ++t->incidents_fixed;
        }
    }
    if (!t->first_incident && a.fault && a.fault!=DRY) t->first_incident=R.turn;
    if (!t->first_depletion && !a.installed) t->first_depletion=R.turn;
    if (!t->first_dry && a.fault==DRY) t->first_dry=R.turn;
    if (mine_sim.sold>t->previous_sold) {
        if (!t->first_ship) t->first_ship=R.turn;
        t->last_ship=R.turn;
        ++t->productive;
        if (!R.looking) ++t->shipments;
    } else ++t->stalled[classify(a)];
    t->previous_sold=mine_sim.sold;
    unsigned pending=h->bag+h->remitted;
    if (pending>t->peak_pending) t->peak_pending=pending;
    receipt(t);
    notice(t);
    if (R.turn==12u) {
        t->posted_at_12=R.receipts-t->initial_receipts;
        t->till_at_12=mine_sim.cash;
        t->traveling_at_12=h->bag+h->remitted;
    }
    if (R.turn==24u) {
        t->posted_at_24=R.receipts-t->initial_receipts;
        t->till_at_24=mine_sim.cash;
        t->traveling_at_24=h->bag+h->remitted;
    }
    audit(t,a);
    return result;
}

static unsigned health(void)
{
    unsigned total=mine_sim.lift.hp;
    for (unsigned i=0;i<mine_sim.machine_count;++i) total+=mine_sim.machines[i].hp;
    return total;
}

static void field_tick(Trial *t)
{
    unsigned hp=health(), sold=mine_sim.sold;
    sim_tick();
    ++t->field_ticks;
    t->damage_field+=hp-health();
    if (mine_sim.sold!=sold) {
        if (!t->first_tick) t->first_tick=t->field_ticks;
        t->last_tick=t->field_ticks;
        t->damage_field_at_last_ship=t->damage_field;
        ++t->shipments;
    }
}

static void repair(Trial *t,uint8_t x,uint8_t y,unsigned i,uint32_t *refused)
{
    uint32_t bit=UINT32_C(1)<<i;
    if (*refused&bit) return;
    unsigned cost=sim_repair_cost(x,y);
    if (sim_repair(x,y)==P_OK) {
        assert(cost);
        ++t->field_repairs;
        t->field_bills+=cost;
    } else {
        *refused|=bit;
        ++t->denied_repairs;
    }
}

static void maintain(Trial *t,uint32_t *refused)
{
    int work_left=0;
    for (unsigned i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        if (drill(m->kind) && (m->ore || world_ore_remaining(m->x,m->y))) work_left=1;
    }
    if (!work_left && !mine_sim.lift.load && !mine_sim.crane_load) {
        for (unsigned i=0;i<SIM_CART_COUNT;++i) work_left|=mine_sim.carts[i].load!=0;
    }
    if (!work_left) return;
    if (mine_sim.lift.hp<=mine_sim.lift.max_hp/3u)
        repair(t,SHAFT_X,WORLD_SURFACE_Y,SIM_MACHINE_CAPACITY,refused);
    for (unsigned i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        if (m->hp>m->max_hp/3u) continue;
        if (drill(m->kind) && !world_ore_remaining(m->x,m->y)) continue;
        repair(t,m->x,m->y,i,refused);
    }
}

static unsigned choose_officer(enum Staff staff)
{
    if (staff==SHAW) return 1;
    unsigned best=0;
    for (unsigned i=1;i<STAFF;++i) {
        unsigned grade=campaign_ability(i,HOME_PIT), current=campaign_ability(best,HOME_PIT);
        if (grade>current ||
            (grade==current && R.officer[i].cost<R.officer[best].cost)) best=i;
    }
    return best+1;
}

static void new_face(uint8_t y,int heavy)
{
    const uint8_t apron=SHAFT_X+1u;
    uint8_t face=apron;
    while (face<=WORLD_GALLERY_RIGHT && world_ore_tier(face,y)<(heavy ? 2u : 1u)) ++face;
    assert(face>apron && face<=WORLD_GALLERY_RIGHT);
    while (world_shaft_bottom()<y) build(SHAFT_X,world_shaft_bottom(),B_SINK);
    for (uint8_t x=apron;x<=face;++x) build(x,y,B_TUNNEL);
    for (uint8_t x=apron;x<face;++x) {
        if (!world_is_lit(x+1u,y)) build(x,y,B_LAMP);
        build(x,y,B_RAIL);
    }
    if (heavy) assert(sim_research(SIM_EXTRACTION)==P_OK);
    build(face,y,heavy ? B_HEAVY_DRILL : B_DRILL);
}

static void setup(Trial *t,const Plan *p,uint16_t seed)
{
    launch(seed);
    unsigned pit_expense=mine_sim.spent, pit_cash=mine_sim.cash;
    campaign_gain(MONEY_FIXTURE);
    if (p->layout==EAST || p->layout==TURRET) order(ACT_LOCAL_BUILD,HOME_PIT);
    if (p->layout==LOWER || p->layout==TURRET || p->layout==DEEP_ROUTE) {
        unsigned deposits=p->layout==DEEP_ROUTE ? 6u : p->layout==LOWER ? 4u : 1u;
        for (unsigned i=0;i<deposits;++i) order(ACT_DEPOSIT,HOME_PIT);
        t->deposits=deposits*24u;
        campaign_detail(HOME_PIT);
        if (p->layout==LOWER) new_face(WORLD_FIRST_LEVEL_Y+WORLD_SINK_STEP,0);
        else if (p->layout==DEEP_ROUTE) new_face(WORLD_FIRST_LEVEL_Y+WORLD_LEVEL_STRIDE,1);
        else build(WORLD_START_DRILL_X+1u,WORLD_FIRST_LEVEL_Y,B_TURRET);
        house_enter();
    }
    if (p->staff) {
        t->officer=choose_officer(p->staff);
        t->staff_cost=R.officer[t->officer-1u].cost;
        order(ACT_HIRE,t->officer-1u);
        order(ACT_ASSIGN,t->officer);
        t->strength=campaign_grade(HOME_PIT);
    }
    if (p->patrol) order(ACT_GUARD,HOME_PIT);
    t->initial_pit_setup=pit_cash+t->deposits-mine_sim.cash;
    t->pit_setup_meter=mine_sim.spent-pit_expense;
    t->initial_house_setup=R.expenses-t->deposits;
    t->opening_trip=campaign_turns(R.home,R.posts[CITY]);
    assert(!R.turn && campaign_yield(HOME_PIT)==(p->layout==WEST ? 1u : 2u));
}

static void start(Trial *t)
{
    const SimState *s=&mine_sim;
    assert(t->pit_setup_meter>=t->initial_pit_setup);
    /* The two pre-accident units are cargo, not an earlier sale. */
    assert(s->sold==0 && s->revenue==0);
    t->opening=stock();
    t->initial_till=s->cash;
    t->initial_house=R.cash;
    t->initial_sold=t->previous_sold=s->sold;
    t->initial_spent=s->spent;
    t->initial_fuel=s->fuel_paid;
    t->initial_wages=s->wages_paid;
    t->initial_creditor=house.paid;
    t->initial_receipts=t->previous_receipts=R.receipts;
    t->cash_audit=conserved_cash();
    record=t;
    audit(t,t->opening);
}

static void respond(Trial *t)
{
    const Holding *h=&R.site[HOME_PIT];
    if (!h->known.fault || h->known.fault==DRY) return;
    unsigned trip=campaign_turns(R.home,R.posts[HOME_PIT]);
    if (R.turn+trip+campaign_turns(R.posts[HOME_PIT],R.posts[CITY])>=HORIZON) {
        ++t->late_returns;
        return;
    }
    order(ACT_TRAVEL,R.posts[HOME_PIT]);
    ++t->return_trips;
    ++t->roundtrip_orders;
    receipt(t);
    notice(t);
    if (h->fault && h->fault!=DRY) {
        unsigned severe=h->strength>=5 && campaign_grade(HOME_PIT)>0;
        unsigned result=campaign_act(ACT_REPAIR,HOME_PIT);
        if (result==OKAY) {
            t->repairs_before_loss+=severe;
            t->owner_bills+=R.act_cost;
            ++t->owner_repairs;
        } else {
            assert(result==SHORT_CASH);
            ++t->denied_repairs;
        }
    }
    order(ACT_TRAVEL,R.posts[CITY]);
    ++t->roundtrip_orders;
}

static const char *cause(Stock a)
{
    static const char *const names[]={"depleted","cargo_frozen","equipment","arrears","route_or_drill","freight_pending"};
    return names[classify(a)];
}

static void output(const char *group,const char *name,const Trial *t,int header)
{
    const SimState *s=&mine_sim;
    const Holding *h=&R.site[HOME_PIT];
    Stock a=stock();
    const struct Observation { const char *name; unsigned value; } data[]={
        {"material_initial",t->opening.material},{"accessible_initial",t->opening.accessible},
        {"dormant_initial",t->opening.material-t->opening.installed},{"cargo_initial",t->opening.loose},
        {"pit_setup",t->initial_pit_setup},{"pit_setup_meter",t->pit_setup_meter},
        {"house_setup",t->initial_house_setup},{"deposits",t->deposits},
        {"officer_fee",t->staff_cost},{"officer_grade",t->strength},{"road_to_orra",t->opening_trip},
        {"field_ticks",t->field_ticks},{"field_shifts",t->field_shifts},{"abstract_shifts",t->abstract_shifts},
        {"travel_shifts",t->travel_shifts},{"first_ship",t->first_ship},{"last_ship",t->last_ship},
        {"first_field_tick",t->first_tick},{"last_field_tick",t->last_tick},
        {"shipments",t->shipments},{"productive_shifts",t->productive},
        {"sold",s->sold-t->initial_sold},{"gross",s->revenue},{"fuel",s->fuel_paid-t->initial_fuel},
        {"wages",s->wages_paid-t->initial_wages},{"creditor",house.paid-t->initial_creditor},
        {"creditor_due",house.balance},{"audit",house.inspected},{"arrears",s->debt},
        {"pit_till_initial",t->initial_till},{"pit_till_final",s->cash},
        {"house_initial",t->initial_house},{"house_final",R.cash},
        {"post_delivered",R.receipts-t->initial_receipts},{"post_pending",h->remitted+h->bag},
        {"post_pending_peak",t->peak_pending},
        {"first_post",t->first_post},{"last_post",t->last_post},
        {"post_delivered_12",t->posted_at_12},{"pit_till_12",t->till_at_12},
        {"post_pending_12",t->traveling_at_12},{"post_delivered_24",t->posted_at_24},
        {"pit_till_24",t->till_at_24},{"post_pending_24",t->traveling_at_24},
        {"damage_field_hp",t->damage_field},{"damage_field_hp_at_last_ship",t->damage_field_at_last_ship},
        {"damage_abstract_hp",t->damage_abstract},
        {"pit_service_spent",s->spent-t->initial_spent},{"officer_spent",t->incident_repair},
        {"officer_fixes",t->incidents_fixed},{"guard_saves",t->guards},{"officer_deaths",t->losses},
        {"first_fault",t->first_incident},{"first_fault_known",t->first_known_incident},
        {"depleted_shifts",t->stalled[DRAINED]},{"frozen_shifts",t->stalled[STRANDED]},
        {"equipment_shifts",t->stalled[EQUIPMENT]},{"arrears_shifts",t->stalled[ARREARS]},
        {"route_shifts",t->stalled[ROUTE]},{"freight_shifts",t->stalled[TRANSIT]},
        {"first_depletion",t->first_depletion},{"first_dry",t->first_dry},
        {"field_repairs",t->field_repairs},{"field_repair_bill",t->field_bills},
        {"return_visits",t->return_trips},{"owner_travel_orders",t->roundtrip_orders},
        {"owner_repairs",t->owner_repairs},{"owner_repair_bill",t->owner_bills},
        {"denied_repairs",t->denied_repairs},{"end_without_round_trip",t->late_returns>0},
        {"severe_repairs_before_officer_death",t->repairs_before_loss},
        {"installed_remaining",a.installed},{"accessible_remaining",a.accessible},
        {"dormant_remaining",a.material-a.installed},{"cargo_remaining",a.loose},
        {"fault_final",a.fault},{"known_fault_final",h->known.fault}
    };
    if (header) {
        printf("group,deed,plan,end_cause");
        for (unsigned i=0;i<sizeof data/sizeof *data;++i) printf(",%s",data[i].name);
    } else {
        printf("%s,%04X,%s,%s",group,R.seed,name,cause(a));
        for (unsigned i=0;i<sizeof data/sizeof *data;++i) printf(",%u",data[i].value);
    }
    putchar('\n');
}

static void observe(const char *group,uint16_t seed,const Plan *p)
{
    Trial t={0};
    setup(&t,p,seed);
    start(&t);
    if (p->mode==ORRA) order(ACT_TRAVEL,R.posts[CITY]);
    if (p->mode==FIELD) campaign_detail(HOME_PIT);
    while (R.turn<HORIZON) {
        if (p->mode==FIELD) {
            unsigned shift=R.turn;
            uint32_t refused=0;
            while (R.turn==shift) {
                if (p->upkeep) maintain(&t,&refused);
                field_tick(&t);
            }
        } else {
            order(ACT_WAIT,1);
            if (p->recovery) respond(&t);
        }
    }
    assert(t.field_shifts+t.abstract_shifts==HORIZON);
    assert(t.field_ticks==t.field_shifts*FIELD_TICKS);
    assert(t.shipments>=t.productive);
    unsigned empty=0;
    for (unsigned i=0;i<STALLS;++i) empty+=t.stalled[i];
    assert(t.productive+empty==HORIZON);
    assert(mine_sim.cash+R.cash+R.site[HOME_PIT].remitted+R.site[HOME_PIT].bag ==
           t.initial_till+t.initial_house+mine_sim.revenue
           -(mine_sim.fuel_paid-t.initial_fuel)-(mine_sim.wages_paid-t.initial_wages)
           -(mine_sim.spent-t.initial_spent)-(house.paid-t.initial_creditor)-t.owner_bills);
    output(group,p->name,&t,0);
    record=NULL;
}

static void fixture(unsigned kind)
{
    static const char *const names[]={"lift_broken","route_cut","service_arrears"};
    static const unsigned faults[]={BELT,DRY,STRIKE};
    Trial t={0};
    launch(0x51a7);
    if (kind==0) mine_sim.lift.hp=0;
    if (kind==1) {
        SimMachine *m=NULL;
        for (unsigned i=0;i<mine_sim.machine_count;++i)
            if (drill(mine_sim.machines[i].kind)) m=&mine_sim.machines[i];
        assert(m && m->connected);
        m->connected=0;
    }
    if (kind==2) {
        mine_sim.cash=0;
        campaign_detail(HOME_PIT);
        while (!mine_sim.debt && mine_sim.tick<128u) sim_tick();
        assert(mine_sim.debt);
        house_enter();
    }
    start(&t);
    unsigned turn=R.turn;
    order(ACT_WAIT,3);
    assert(R.turn==turn+3u && R.site[HOME_PIT].fault==faults[kind]);
    assert(mine_sim.sold==t.initial_sold && stock().installed);
    assert(t.stalled[classify(stock())]==3);
    output("fixture",names[kind],&t,0);
    record=NULL;
}

int main(int argc,char **argv)
{
    Trial unused={0};
    output("", "", &unused,1);
    if (argc==2) {
        char *end;
        unsigned long n=strtoul(argv[1],&end,16);
        if (!*argv[1] || *end || n>65535u) return 2;
        for (unsigned p=0;p<sizeof plans/sizeof *plans;++p) observe("selected",(uint16_t)n,&plans[p]);
        return 0;
    }
    if (argc!=1) return 2;
    for (unsigned i=0;i<sizeof reference/sizeof *reference;++i)
        for (unsigned p=0;p<sizeof plans/sizeof *plans;++p)
            observe("reference",reference[i],&plans[p]);
    for (unsigned i=0;i<SAMPLE_SIZE;++i) {
        /* One seed in each consecutive 256-deed block, with a uniform low byte. */
        uint16_t seed=(uint16_t)((i<<8u)|((i*157u+19u)&255u));
        for (unsigned p=0;p<sizeof plans/sizeof *plans;++p) observe("sample",seed,&plans[p]);
    }
    for (unsigned kind=0;kind<3u;++kind) fixture(kind);
    return ferror(stdout) ? 1 : 0;
}
