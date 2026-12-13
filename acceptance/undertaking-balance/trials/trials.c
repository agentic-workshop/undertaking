/* R8 host trials. Only the parameter hooks and the experimental approval
 * policy differ from the cartridge. See README.md for the accounting scope. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"

Album album;

enum { HORIZON=48, EAST_PRICE=23, HOUSE_FLOOR=12, STORED_PIT=RED_PIT };
enum Profile { NATIVE, MODERATE, STRONG };
enum Policy { LEAVE_WEST, OFFICER_EAST, OWNER_EAST, OFFICER_WITH_SERVICE };
enum Result {
    COMMITTED, NO_MANDATE, UNSURVEYED, NO_STEWARD, ALREADY_ORDERED, INCIDENT,
    ARREARS, PIT_RESERVE, HOUSE_RESERVE, INSPECT_ROUTE, TOO_EARLY, CONSTRUCTION_REFUSED,
    OUTCOMES
};

typedef struct {
    const char *name;
    enum Profile profile;
    enum Policy policy;
    bool field, guard, repair_note;
    uint8_t trigger, house_floor;
} Plan;

static const Plan plans[]={
    {"baseline",          NATIVE,   LEAVE_WEST,   false, true,  false, 6, HOUSE_FLOOR},
    {"longer",            MODERATE, LEAVE_WEST,   false, true,  false, 6, HOUSE_FLOOR},
    {"officer",           NATIVE,   OFFICER_EAST, false, true,  false, 6, HOUSE_FLOOR},
    {"combined",          MODERATE, OFFICER_EAST, false, true,  false, 6, HOUSE_FLOOR},
    {"baseline_no_guard", NATIVE,   LEAVE_WEST,   false, false, false, 6, HOUSE_FLOOR},
    {"longer_no_guard",   MODERATE, LEAVE_WEST,   false, false, false, 6, HOUSE_FLOOR},
    {"officer_no_guard",  NATIVE,   OFFICER_EAST, false, false, false, 6, HOUSE_FLOOR},
    {"combined_no_guard",MODERATE, OFFICER_EAST, false, false, false, 6, HOUSE_FLOOR},
    {"owner",             NATIVE,   OWNER_EAST,   false, true,  false, 6, HOUSE_FLOOR},
    {"owner_longer",      MODERATE, OWNER_EAST,   false, true,  false, 6, HOUSE_FLOOR},
    {"stronger",         STRONG,   LEAVE_WEST,   false, true,  false, 6, HOUSE_FLOOR},
    {"strong_combined",   STRONG,   OFFICER_EAST, false, true,  false, 6, HOUSE_FLOOR},
    {"combined_early",    MODERATE, OFFICER_EAST, false, true,  false, 12,HOUSE_FLOOR},
    {"combined_service",  MODERATE, OFFICER_WITH_SERVICE, false,true,false,12,HOUSE_FLOOR},
    {"combined_floor24",  MODERATE, OFFICER_EAST, false, true,  false, 6, 24},
    {"repair_note",       MODERATE, OFFICER_EAST, false, true,  true,  6, HOUSE_FLOOR},
    {"field_west",        NATIVE,   LEAVE_WEST,   true,  false, false, 6, HOUSE_FLOOR},
    {"field_longer",      MODERATE, LEAVE_WEST,   true,  false, false, 6, HOUSE_FLOOR},
    {"field_owner",       NATIVE,   OWNER_EAST,   true,  false, false, 6, HOUSE_FLOOR},
    {"field_owner_longer",MODERATE, OWNER_EAST,   true,  false, false, 6, HOUSE_FLOOR}
};
static const uint16_t reference[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};

typedef struct {
    unsigned field_ticks, travel_shifts, return_shifts, travel_orders, local_orders, approvals, wait_orders, setup_shifts;
    unsigned owner_repairs, repair_cost, owner_visits, field_refusals, service_orders, service_cost;
    unsigned spent_staff, spent_guard, spent_east, officer_fixes, officer_fix_cost, guard_saves;
    unsigned patrols_used, losses, first_fault, first_known_fault, arrears_shifts, fault_shifts, blocked_shifts;
    unsigned first_ship, last_ship, first_tick, last_tick, active_shifts, first_dry;
    unsigned sold_at_8, sold_at_16, sold_at_24, cash_at_8, cash_at_16, cash_at_24;
    unsigned extra_at_order, west_at_order, cash_after_order, cash_before_order, pit_at_order;
    unsigned order_turn, order_tick, first_due, first_east_use;
    unsigned begin_rock, begin_west, begin_east, begin_till, begin_loose;
    unsigned begin_sold, begin_revenue, begin_note, begin_fuel, begin_wages, previous_sold;
    unsigned surveyed, build_cost, outcomes[OUTCOMES], last_result;
    int64_t balance;
} Trial;

static enum Profile profile;
static Trial *record;
static bool delegated_report;
static bool expect_rollback;
static unsigned successful_placements, placement_refusal;

uint8_t trial_stock(uint8_t n)
{
    unsigned amount=n;
    if (profile==MODERATE) amount+=n/2u;
    if (profile==STRONG) amount*=2u;
    assert(amount<WORLD_CELL_FLOOR);
    return (uint8_t)amount;
}

uint8_t trial_period(uint8_t rate)
{
    if (!R.ready || R.active!=HOME_PIT) return rate;
    if (profile==MODERATE) return rate+rate/2u;
    if (profile==STRONG) return rate*2u;
    return rate;
}

uint8_t trial_gang(uint8_t units,uint8_t pit)
{
    if (pit!=HOME_PIT || profile==NATIVE) return units;
    if (profile==MODERATE) return units==3u ? 2u : 3u;
    return units/2u+(R.turn&1u);
}

void trial_native_report(uint8_t id,uint8_t forced);
void trial_native_dispatch(uint8_t id,uint8_t message,uint8_t charge);
uint8_t trial_native_next(void);
uint8_t trial_native_build(uint8_t x,uint8_t y,uint8_t kind);

uint8_t sim_build(uint8_t x,uint8_t y,uint8_t kind)
{
    uint8_t result=trial_native_build(x,y,kind);
    if (expect_rollback) {
        if (result==P_OK) ++successful_placements;
        else placement_refusal=result;
    }
    return result;
}

void campaign_report(uint8_t id,uint8_t forced)
{
    /* The internal location grant is valid only for ordering the work.
     * Native delivery resumes on the ordinary owner-location clock. */
    if (!(delegated_report && id==HOME_PIT && forced)) trial_native_report(id,forced);
}

void campaign_dispatch(uint8_t id,uint8_t message,uint8_t charge)
{
    if (record && id==HOME_PIT && message==EV_GUARD) ++record->guard_saves;
    trial_native_dispatch(id,message,charge);
}

static unsigned west(void)
{
    return world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
}

static unsigned east(void)
{
    return world_ore_remaining(WORLD_BACKUP_DRILL_X,world_recovery_y());
}

static unsigned rock(void)
{
    unsigned total=0;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y;++y)
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x)
            total+=world_ore_remaining(x,y);
    return total;
}

static unsigned cargo(void)
{
    unsigned loose=mine_sim.lift.load+mine_sim.crane_load+mine_sim.truck_load;
    for (unsigned i=0;i<SIM_CART_COUNT;++i) loose+=mine_sim.carts[i].load;
    for (unsigned i=0;i<mine_sim.machine_count;++i) loose+=mine_sim.machines[i].ore;
    return loose;
}

static int64_t conserved_cash(const Trial *t)
{
    const Holding *h=&R.site[HOME_PIT];
    /* ACT_LOCAL_BUILD posts to both the House and pit expense meters.
     * This was one outlay. Count deposits as transfers if used in fixtures. */
    return (int64_t)mine_sim.cash+R.cash+h->bag+h->remitted+mine_sim.spent+mine_sim.fuel_paid+
           mine_sim.wages_paid+house.paid+R.expenses-mine_sim.revenue-t->build_cost;
}

static void audit(const Trial *t)
{
    assert(R.active==HOME_PIT && campaign_count(N_PITS)==1);
    assert(rock()+mine_sim.extracted==t->begin_rock+t->begin_sold+t->begin_loose);
    assert(mine_sim.extracted==mine_sim.sold+cargo());
    assert((unsigned)R.cash+R.expenses==R.receipts);
    assert(conserved_cash(t)==t->balance);
    assert(R.inventory[R.site[HOME_PIT].product]<99u);
}

static void order(uint8_t code,uint8_t arg)
{
    unsigned response=campaign_act(code,arg);
    if (response!=OKAY)
        fprintf(stderr,"%04X shift %u order %u/%u response %u (House $%u, till $%u)\n",
                R.seed,R.turn,code,arg,response,R.cash,mine_sim.cash);
    assert(response==OKAY);
}

static void launch(uint16_t seed,bool repair_note)
{
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned n=0;n<H_FIRST_BREAK+16u && house.page==H_TOWN;++n) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    if (!repair_note) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==(repair_note ? REPAIR_NOTE : GROWTH_NOTE));
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(R.ready && R.looking && R.active==HOME_PIT && !R.turn && !R.cash);
    house_enter();
}

static void travel(Trial *t,unsigned site,bool returning)
{
    unsigned before=R.turn;
    order(ACT_TRAVEL,R.posts[site]);
    assert(R.where==site && !R.travelling);
    t->travel_orders++;
    t->local_orders++;
    if (returning) t->return_shifts+=R.turn-before;
}

static unsigned gallery(bool delegate)
{
    unsigned where=R.where, home=R.home, focus=R.focus, active=R.active;
    assert(!R.looking && !R.travelling);
    if (delegate) {
        if (active!=HOME_PIT) {
            campaign_archive();
            campaign_fetch(HOME_PIT);
        }
        R.where=HOME_PIT;
        delegated_report=true;
    }
    unsigned before=R.turn;
    unsigned response=campaign_act(ACT_LOCAL_BUILD,HOME_PIT);
    assert(R.turn==before);
    if (delegate) {
        delegated_report=false;
        R.where=(uint8_t)where;
        if (active!=HOME_PIT) {
            campaign_archive();
            campaign_fetch((uint8_t)active);
        }
        assert(R.home==home && R.focus==focus && R.active==active);
    }
    return response;
}

static enum Result permit(unsigned mandate,bool surveyed,bool committed,unsigned trigger,unsigned floor)
{
    const Holding *h=&R.site[HOME_PIT];
    const SimState *s=R.active==HOME_PIT ? &mine_sim : &PIT(HOME_PIT).sim;
    if (committed) return ALREADY_ORDERED;
    if (!h->owned || !mandate || mandate<EAST_PRICE) return NO_MANDATE;
    if (!surveyed) return UNSURVEYED;
    if (!campaign_grade(HOME_PIT) || !R.officer[h->officer-1u].hired) return NO_STEWARD;
    if (s->debt || h->fault==STRIKE) return ARREARS;
    if (h->fault && h->fault!=DRY) return INCIDENT;
    if (s->cash<SHIFT_RESERVE) return PIT_RESERVE;
    uint8_t stock=R.active==HOME_PIT ? (uint8_t)west() : PIT(HOME_PIT).terrain[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X];
    if (stock>trigger) return TOO_EARLY;
    if (R.cash<EAST_PRICE+floor) return HOUSE_RESERVE;
    return COMMITTED;
}

static enum Result geology(uint8_t surveyed_y)
{
    if (campaign_east_drill()) return ALREADY_ORDERED;
    const SimMachine *m=sim_machine_at(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
    if (surveyed_y!=world_recovery_y() || !m || !m->hp || !m->connected || !east()) return INSPECT_ROUTE;
    return COMMITTED;
}

static void observe(Trial *t,enum Result result)
{
    ++t->outcomes[result];
    t->last_result=result;
}

static void perform_build(Trial *t,bool delegate)
{
    unsigned first_east=east(), sold=mine_sim.sold, initial_cash=R.cash;
    unsigned till=mine_sim.cash, pit_spent=mine_sim.spent, house_spent=R.expenses, ore=rock();
    Ledger known=R.site[HOME_PIT].known;
    Ledger underway=R.site[HOME_PIT].letter;
    unsigned bag=R.site[HOME_PIT].bag, due=R.site[HOME_PIT].due;
    enum Result result=geology((uint8_t)t->surveyed);
    if (result==COMMITTED && gallery(delegate)!=OKAY) result=CONSTRUCTION_REFUSED;
    observe(t,result);
    if (result!=COMMITTED) return;
    assert(R.act_cost==EAST_PRICE && R.expenses==house_spent+EAST_PRICE);
    assert(mine_sim.cash==till && mine_sim.spent==pit_spent+EAST_PRICE);
    assert(rock()==ore && mine_sim.sold==sold && east()==first_east);
    assert(R.cash+EAST_PRICE==initial_cash && campaign_east_drill() && campaign_yield(HOME_PIT)==2u);
    if (delegate) {
        assert(!memcmp(&known,&R.site[HOME_PIT].known,sizeof known));
        assert(!memcmp(&underway,&R.site[HOME_PIT].letter,sizeof underway));
        assert(bag==R.site[HOME_PIT].bag && due==R.site[HOME_PIT].due);
    } else ++t->local_orders;
    t->build_cost=t->spent_east=EAST_PRICE;
    t->order_turn=R.turn;
    t->order_tick=t->field_ticks;
    t->west_at_order=west();
    t->extra_at_order=first_east;
    t->cash_before_order=initial_cash;
    t->cash_after_order=R.cash;
    t->pit_at_order=mine_sim.cash;
    t->first_due=due;
    audit(t);
}

static void expansion(Trial *t,const Plan *p)
{
    if (p->policy==LEAVE_WEST || t->build_cost) return;
    /* Reconsider work after cash or repairs arrive. A rejected candidate
     * needs a fresh owner plan, so the officer cannot repeat a failed build. */
    if (t->last_result==CONSTRUCTION_REFUSED || t->last_result==INSPECT_ROUTE ||
        t->last_result==ALREADY_ORDERED) return;
    if (p->policy==OFFICER_EAST || p->policy==OFFICER_WITH_SERVICE) {
        enum Result result=permit(EAST_PRICE,t->surveyed,t->build_cost!=0u,p->trigger,p->house_floor);
        if (result==COMMITTED) perform_build(t,true);
        else observe(t,result);
        return;
    }
    Holding *h=&R.site[HOME_PIT];
    if (p->field) {
        if (west()>p->trigger) return;
        house_enter();
        if (R.cash<EAST_PRICE+p->house_floor && sim_investment_cash()) {
            order(ACT_WITHDRAW,HOME_PIT);
            ++t->local_orders;
        }
        if (R.cash>=EAST_PRICE+p->house_floor && mine_sim.cash>=SIM_CASH_RESERVE)
            perform_build(t,false);
        else observe(t,R.cash<EAST_PRICE+p->house_floor ? HOUSE_RESERVE : PIT_RESERVE);
        campaign_detail(HOME_PIT);
    } else if (h->known.stock<=p->trigger && h->known.fault!=RAID && h->known.fault!=BELT &&
               R.cash>=EAST_PRICE+p->house_floor && !t->owner_visits) {
        unsigned trip=campaign_turns(R.home,R.posts[HOME_PIT]);
        unsigned return_trip=campaign_turns(R.posts[HOME_PIT],R.home);
        if (R.turn+trip+return_trip>HORIZON) return;
        travel(t,HOME_PIT,true);
        ++t->owner_visits;
        if (h->fault==CLEAR || h->fault==DRY) {
            if (mine_sim.cash>=SHIFT_RESERVE) perform_build(t,false);
            else observe(t,PIT_RESERVE);
        } else observe(t,INCIDENT);
        travel(t,CITY,true);
    }
}

static void owner_service(Trial *t)
{
    Holding *h=&R.site[HOME_PIT];
    if (t->owner_visits || !h->known.fault || h->known.fault==DRY) return;
    unsigned trip=campaign_turns(R.home,R.posts[HOME_PIT]);
    unsigned exit=campaign_turns(R.posts[HOME_PIT],R.home);
    if (R.turn+trip+exit>HORIZON) return;
    travel(t,HOME_PIT,true);
    ++t->owner_visits;
    if (h->fault && h->fault!=DRY) {
        unsigned response=campaign_act(ACT_REPAIR,HOME_PIT);
        if (response==OKAY) {
            ++t->service_orders;
            ++t->local_orders;
            t->service_cost+=R.act_cost;
        } else assert(response==SHORT_CASH);
    }
    travel(t,CITY,true);
}

uint8_t campaign_next(void)
{
    if (!record) return trial_native_next();
    Trial *t=record;
    const Holding *h=&R.site[HOME_PIT];
    unsigned spent=mine_sim.spent, patrol=h->patrol;
    unsigned result=trial_native_next();
    assert(result==OKAY);
    if (R.travelling) ++t->travel_shifts;
    t->patrols_used+=patrol-h->patrol;
    if (!R.looking && mine_sim.spent>spent) {
        ++t->officer_fixes;
        t->officer_fix_cost+=mine_sim.spent-spent;
    }
    if (h->fault && h->fault!=DRY) {
        if (!t->first_fault) t->first_fault=R.turn;
        ++t->fault_shifts;
        if (west() || (t->build_cost && east()) || (R.looking && cargo())) ++t->blocked_shifts;
    }
    if (mine_sim.debt) ++t->arrears_shifts;
    if (h->known.fault && h->known.fault!=DRY && !t->first_known_fault) t->first_known_fault=R.turn;
    if (R.officer[0].dead) t->losses=1;
    if (h->fault==DRY && !t->first_dry) t->first_dry=R.turn;
    if (t->build_cost && east()<t->extra_at_order && !t->first_east_use)
        t->first_east_use=R.turn;
    if (mine_sim.sold>t->previous_sold) {
        if (!t->first_ship) t->first_ship=R.turn;
        t->last_ship=R.turn;
        ++t->active_shifts;
    }
    t->previous_sold=mine_sim.sold;
    if (R.turn==8u) { t->sold_at_8=mine_sim.sold-t->begin_sold; t->cash_at_8=R.cash; }
    if (R.turn==16u) { t->sold_at_16=mine_sim.sold-t->begin_sold; t->cash_at_16=R.cash; }
    if (R.turn==24u) { t->sold_at_24=mine_sim.sold-t->begin_sold; t->cash_at_24=R.cash; }
    audit(t);
    assert(h->earned==mine_sim.revenue && R.extracted==mine_sim.sold);
    return (uint8_t)result;
}

static void maintain(Trial *t,uint8_t x,uint8_t y,uint8_t hp,uint8_t max_hp)
{
    if (hp>max_hp/3u) return;
    unsigned bill=sim_repair_cost(x,y);
    if (sim_repair(x,y)==P_OK) {
        ++t->owner_repairs;
        ++t->local_orders;
        t->repair_cost+=bill;
    } else ++t->field_refusals;
}

static void field_shift(Trial *t)
{
    unsigned before=R.turn;
    while (R.turn==before) {
        unsigned sold=mine_sim.sold;
        ++t->field_ticks;
        sim_tick();
        if (mine_sim.sold>sold) {
            if (!t->first_tick) t->first_tick=t->field_ticks;
            t->last_tick=t->field_ticks;
        }
    }
    if (west() || (t->build_cost && east()) || cargo()) {
        maintain(t,SHAFT_X,WORLD_SURFACE_Y,mine_sim.lift.hp,mine_sim.lift.max_hp);
        for (unsigned i=0;i<mine_sim.machine_count;++i) {
            const SimMachine *m=&mine_sim.machines[i];
            if (m->kind!=B_DRILL || world_ore_remaining(m->x,m->y))
                maintain(t,m->x,m->y,m->hp,m->max_hp);
        }
    }
}

static void run(const Plan *p,uint16_t seed,Trial *t)
{
    profile=p->profile;
    launch(seed,p->repair_note);
    t->begin_rock=rock();
    t->begin_sold=t->previous_sold=mine_sim.sold;
    t->begin_revenue=mine_sim.revenue;
    t->begin_note=house.paid;
    t->begin_fuel=mine_sim.fuel_paid;
    t->begin_wages=mine_sim.wages_paid;
    t->begin_till=mine_sim.cash;
    t->begin_loose=cargo();
    t->begin_west=west();
    t->begin_east=east();
    t->balance=conserved_cash(t);
    t->last_result=OUTCOMES;
    audit(t);
    record=t;
    if (p->policy!=LEAVE_WEST) {
        /* The player accepts the already charted R8 opening recovery seam.
         * Only the delegated arms record an owner spending approval. */
        uint8_t y=world_recovery_y();
        assert(y==WORLD_FIRST_LEVEL_Y && world_ore_tier(WORLD_BACKUP_DRILL_X,y)==1u);
        t->surveyed=y;
        t->approvals=p->policy==OFFICER_EAST || p->policy==OFFICER_WITH_SERVICE;
    }
    if (p->field) campaign_detail(HOME_PIT);
    else {
        if (sim_investment_cash()) {
            order(ACT_WITHDRAW,HOME_PIT);
            ++t->local_orders;
        }
        unsigned setup=R.officer[0].cost+12u;
        while (R.cash<setup && R.turn<7u) {
            order(ACT_WAIT,1);
            ++t->wait_orders;
        }
        t->setup_shifts=R.turn;
        assert(R.cash>=setup);
        order(ACT_HIRE,0);
        t->spent_staff=R.act_cost;
        order(ACT_ASSIGN,1);
        t->local_orders+=2;
        if (p->guard) {
            order(ACT_GUARD,HOME_PIT);
            t->spent_guard=R.act_cost;
            ++t->local_orders;
        }
        travel(t,CITY,false);
    }
    while (R.turn<HORIZON) {
        if (p->policy==OFFICER_WITH_SERVICE) owner_service(t);
        if (R.turn==HORIZON) break;
        expansion(t,p);
        if (R.turn==HORIZON) break;
        if (p->field) field_shift(t);
        else {
            order(ACT_WAIT,1);
            ++t->wait_orders;
        }
    }
    if (p->field) house_enter();
    record=NULL;
    audit(t);
    assert(t->outcomes[COMMITTED]<=1u);
}

static void output(const Plan *p,const Trial *t,uint16_t seed,const char *group)
{
    unsigned gross=mine_sim.revenue-t->begin_revenue, wages=mine_sim.wages_paid-t->begin_wages;
    unsigned fuel=mine_sim.fuel_paid-t->begin_fuel, note=house.paid-t->begin_note;
    const Holding *h=&R.site[HOME_PIT];
    int net=(int)gross-(int)(wages+fuel+note+t->spent_staff+t->spent_guard+t->spent_east+
                             t->repair_cost+t->officer_fix_cost+t->service_cost);
    const struct { const char *name; unsigned value; } values[]={
        {"west_initial",t->begin_west},{"east_initial",t->begin_east},{"pit_initial",t->begin_till},
        {"cargo_initial",t->begin_loose},{"sold",mine_sim.sold-t->begin_sold},{"gross",gross},
        {"wages",wages},{"fuel",fuel},{"note_paid",note},{"note_due",house.balance},{"note_audit",house.inspected},
        {"west_remaining",west()},{"east_remaining",east()},{"cargo_remaining",cargo()},
        {"sold_at_8",t->sold_at_8},{"sold_at_16",t->sold_at_16},{"sold_at_24",t->sold_at_24},
        {"house_at_8",t->cash_at_8},{"house_at_16",t->cash_at_16},{"house_at_24",t->cash_at_24},
        {"house_final",R.cash},{"pit_final",mine_sim.cash},{"post_pending",h->bag+h->remitted},
        {"first_ship",t->first_ship},{"last_ship",t->last_ship},{"productive_shifts",t->active_shifts},
        {"first_field_sale_tick",t->first_tick},{"last_field_sale_tick",t->last_tick},{"field_ticks",t->field_ticks},
        {"first_dry",t->first_dry},{"fault_final",h->fault},{"fault_shifts",t->fault_shifts},{"blocked_shifts",t->blocked_shifts},
        {"first_fault",t->first_fault},{"first_fault_known",t->first_known_fault},{"arrears_shifts",t->arrears_shifts},
        {"officer_loss",t->losses},{"officer_fixes",t->officer_fixes},{"officer_fix_cost",t->officer_fix_cost},
        {"staff_cost",t->spent_staff},{"patrol_cost",t->spent_guard},{"patrols_used",t->patrols_used},{"guard_saves",t->guard_saves},
        {"owner_orders",t->local_orders+t->approvals},{"owner_approval_orders",t->approvals},
        {"travel_orders",t->travel_orders},{"travel_shifts",t->travel_shifts},{"return_visits",t->owner_visits},
        {"wait_orders",t->wait_orders},{"setup_shifts",t->setup_shifts},
        {"return_shifts",t->return_shifts},{"field_repair_orders",t->owner_repairs},
        {"field_repair_cost",t->repair_cost},{"field_repair_declines",t->field_refusals},
        {"owner_service_orders",t->service_orders},{"owner_service_cost",t->service_cost},
        {"east_cost",t->spent_east},{"order_shift",t->order_turn},{"order_tick",t->order_tick},
        {"first_east_use",t->first_east_use},{"west_at_order",t->west_at_order},{"east_added",t->extra_at_order},
        {"house_before_order",t->cash_before_order},{"house_after_order",t->cash_after_order},
        {"pit_at_order",t->pit_at_order},{"post_due_at_order",t->first_due},
        {"incident_deferrals",t->outcomes[INCIDENT]},{"arrears_deferrals",t->outcomes[ARREARS]},
        {"pit_deferrals",t->outcomes[PIT_RESERVE]},{"house_deferrals",t->outcomes[HOUSE_RESERVE]},
        {"other_deferrals",t->outcomes[NO_STEWARD]+t->outcomes[INSPECT_ROUTE]+t->outcomes[CONSTRUCTION_REFUSED]},
        {"last_policy_result",t->last_result},
    };
    if (!p) {
        printf("group,deed,plan,net");
        for (unsigned i=0;i<sizeof values/sizeof *values;++i) printf(",%s",values[i].name);
        putchar('\n');
        return;
    }
    printf("%s,%04X,%s,%d",group,seed,p->name,net);
    for (unsigned i=0;i<sizeof values/sizeof *values;++i) printf(",%u",values[i].value);
    putchar('\n');
}

static void one(uint16_t seed,const char *group)
{
    for (unsigned i=0;i<sizeof plans/sizeof *plans;++i) {
        Trial t={0};
        run(&plans[i],seed,&t);
        output(&plans[i],&t,seed,group);
    }
}

static void fund(unsigned amount)
{
    /* Fixture capital is earned through native public works. No trial uses
     * public wages or an injected balance. */
    for (unsigned i=0;R.cash<amount && i<32u;++i) order(ACT_WORK,0);
    assert(R.cash>=amount);
}

static void refusal_fixtures(void)
{
    launch(0x51a7,false);
    fund(80);
    assert(permit(0,true,false,127,HOUSE_FLOOR)==NO_MANDATE);
    assert(permit(22,true,false,127,HOUSE_FLOOR)==NO_MANDATE);
    assert(permit(EAST_PRICE,false,false,127,HOUSE_FLOOR)==UNSURVEYED);
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==NO_STEWARD);
    order(ACT_HIRE,0);
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==NO_STEWARD);
    order(ACT_ASSIGN,1);
    R.officer[0].dead=UNREPORTED;
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==NO_STEWARD);
    R.officer[0].dead=0;
    assert(permit(EAST_PRICE,true,true,127,HOUSE_FLOOR)==ALREADY_ORDERED);

    Holding *h=&R.site[HOME_PIT];
    unsigned original_fault=h->fault;
    h->fault=BELT;
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==INCIDENT);
    h->fault=STRIKE;
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==ARREARS);
    h->fault=(uint8_t)original_fault;
    if (h->fault && h->fault!=DRY) order(ACT_REPAIR,HOME_PIT);
    mine_sim.debt=1;
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==ARREARS);
    mine_sim.debt=0;
    if (mine_sim.cash<SHIFT_RESERVE) order(ACT_DEPOSIT,HOME_PIT);
    unsigned till=mine_sim.cash;
    order(ACT_WITHDRAW,HOME_PIT);
    assert(mine_sim.cash==SIM_CASH_RESERVE && permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==PIT_RESERVE);
    if (till>mine_sim.cash) order(ACT_DEPOSIT,HOME_PIT);
    assert(mine_sim.cash>=SHIFT_RESERVE);
    /* One dollar below the experiment's protected House balance. This
     * preparatory debit models money already committed elsewhere. */
    assert(R.cash>=EAST_PRICE+HOUSE_FLOOR);
    campaign_pay(R.cash-(EAST_PRICE+HOUSE_FLOOR-1u));
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==HOUSE_RESERVE);
    assert(campaign_east_drill()==0u);
    assert(geology(WORLD_FIRST_LEVEL_Y+1u)==INSPECT_ROUTE);
    unsigned y=world_recovery_y(), amount=east();
    world_terrain_cells[y+1u][WORLD_BACKUP_DRILL_X]=0;
    assert(geology((uint8_t)y)==INSPECT_ROUTE);
    assert(campaign_act(ACT_LOCAL_BUILD,HOME_PIT)==NO_DRILL);
    world_terrain_cells[y+1u][WORLD_BACKUP_DRILL_X]=(uint8_t)amount;
    assert(geology((uint8_t)y)==COMMITTED);
    assert(R.cash==EAST_PRICE+HOUSE_FLOOR-1u && !campaign_east_drill());

    launch(0x51a7,false);
    assert(permit(EAST_PRICE,true,false,6,HOUSE_FLOOR)==NO_STEWARD);
    assert(campaign_act(ACT_LOCAL_BUILD,HOME_PIT)==SHORT_CASH);
    assert(R.cash==0u && mine_sim.machine_count==3u);
    assert(campaign_act(ACT_LOCAL_BUILD,RED_PIT)==BAD_SITE);
    puts("PASS mandate, survey, officer, arrears, incident, both reserves, geology and remote refusal");
}

static void rollback_fixture(void)
{
    launch(0x51a7,false);
    fund(60);
    unsigned y=world_recovery_y();
    assert(west()>6u);
    order(ACT_HIRE,0);
    order(ACT_ASSIGN,1);
    assert(permit(EAST_PRICE,true,false,6,HOUSE_FLOOR)==TOO_EARLY);
    /* The final drill has no machine slot. Four normal placement operations
     * succeed before the native gallery rolls the whole sequence back. */
    mine_sim.machine_count=SIM_MACHINE_CAPACITY;
    unsigned cash=R.cash, expenses=R.expenses, turn=R.turn, rng=R.rng;
    campaign_archive();
    Claim before=PIT(HOME_PIT);
    expect_rollback=true;
    assert(gallery(true)==NO_DRILL);
    expect_rollback=false;
    campaign_archive();
    assert(successful_placements==4u && placement_refusal==P_LIMIT);
    assert(!memcmp(&PIT(HOME_PIT),&before,sizeof before));
    assert(R.cash==cash && R.expenses==expenses && R.turn==turn && R.rng==rng);
    assert(!world_is_gallery_pad(SHAFT_X+1u,(uint8_t)y) && !campaign_east_drill());
    puts("PASS native partial-construction rollback restores the entire Claim and spends $0");
}

static void dormant_fixture(void)
{
    launch(0x51a7,false);
    fund(20);
    order(ACT_HIRE,0);
    order(ACT_ASSIGN,1);
    unsigned guard_cash=R.cash;
    order(ACT_GUARD,HOME_PIT);
    assert(R.act_cost==12u && R.cash+12u==guard_cash && R.site[HOME_PIT].patrol==2u);
    assert(!campaign_east_drill() && permit(0,true,false,127,HOUSE_FLOOR)==NO_MANDATE);
    fund(campaign_price(STORED_PIT)+EAST_PRICE+HOUSE_FLOOR);
    order(ACT_TRAVEL,R.posts[STORED_PIT]);
    order(ACT_BUY,STORED_PIT);
    assert(R.active==STORED_PIT && R.where==STORED_PIT);
    assert(permit(EAST_PRICE,true,false,127,HOUSE_FLOOR)==COMMITTED);
    unsigned cash=R.cash, expenses=R.expenses, turn=R.turn, rng=R.rng;
    assert(campaign_act(ACT_LOCAL_BUILD,HOME_PIT)==BAD_SITE && R.cash==cash);
    campaign_archive();
    Claim red=PIT(STORED_PIT), home=PIT(HOME_PIT);
    Holding post=R.site[HOME_PIT];
    assert(gallery(true)==OKAY && R.act_cost==EAST_PRICE);
    assert(R.active==STORED_PIT && R.where==STORED_PIT && R.home==R.posts[STORED_PIT]);
    assert(R.cash+EAST_PRICE==cash && R.expenses==expenses+EAST_PRICE && R.turn==turn && R.rng==rng);
    assert(R.site[HOME_PIT].due==post.due && R.site[HOME_PIT].bag==post.bag);
    assert(!memcmp(&R.site[HOME_PIT].known,&post.known,sizeof post.known));
    assert(!memcmp(&R.site[HOME_PIT].letter,&post.letter,sizeof post.letter));
    campaign_archive();
    assert(!memcmp(&PIT(STORED_PIT),&red,sizeof red));
    assert(PIT(HOME_PIT).sim.cash==home.sim.cash && PIT(HOME_PIT).sim.machine_count==home.sim.machine_count+1u);
    assert(PIT(HOME_PIT).sim.sold==home.sim.sold && PIT(HOME_PIT).sim.extracted==home.sim.extracted);
    assert(permit(EAST_PRICE,true,true,127,HOUSE_FLOOR)==ALREADY_ORDERED);
    assert(gallery(true)==ALREADY && R.cash+EAST_PRICE==cash);
    order(ACT_TRAVEL,R.posts[HOME_PIT]);
    assert(R.where==HOME_PIT && R.active==HOME_PIT && campaign_east_drill());
    puts("PASS bounded dormant order leaves owner, other pit and post intact and installs one paid drill");
}

static void dry_fixture(void)
{
    launch(0x51a7,false);
    fund(20);
    order(ACT_HIRE,0);
    order(ACT_ASSIGN,1);
    for (unsigned i=0;R.site[HOME_PIT].fault!=DRY && i<30u;++i) order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].fault==DRY && !west());
    assert(R.site[HOME_PIT].patrol==0u);
    assert(permit(EAST_PRICE,true,false,6,HOUSE_FLOOR)==COMMITTED);
    assert(gallery(true)==OKAY && R.site[HOME_PIT].fault==CLEAR);
    unsigned sold=mine_sim.sold;
    order(ACT_WAIT,1);
    assert(mine_sim.sold>sold);
    puts("PASS a dry surveyed west rig restarts from east stock without a patrol order");
}

int main(int argc,char **argv)
{
    if (argc>2) return 2;
    if (argc==2 && !strcmp(argv[1],"fixtures")) {
        refusal_fixtures();
        rollback_fixture();
        dormant_fixture();
        dry_fixture();
        return 0;
    }
    Trial t={0};
    output(NULL,&t,0,NULL);
    if (argc==2) {
        char *end;
        errno=0;
        unsigned long seed=strtoul(argv[1],&end,16);
        if (errno || end==argv[1] || *end || seed>65535u) return 2;
        one((uint16_t)seed,"reference");
        return 0;
    }
    for (unsigned i=0;i<sizeof reference/sizeof *reference;++i) one(reference[i],"reference");
    for (unsigned i=0;i<256u;++i) one((uint16_t)((i<<8u)|((i*157u+19u)&255u)),"sample");
    return 0;
}
