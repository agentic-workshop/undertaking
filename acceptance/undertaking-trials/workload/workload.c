/* ONO-165. Observe native campaign orders with a read-only bell wrapper. */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "album.h"
#include "trial.h"
#include "socket.h"
#include "streets.h"

Album album;

enum { GALLERY = 23, PHYSIC = DISTRICT + 1, TONIC_WARD = 1, FLOOR = 12, TRIGGER = 12, CITY_START = 22, ABSENT = 255 };
enum Policy { PARKED, WARRANT, SERVICE, MANUAL, MANUAL_SERVICE, HOLD, RAW_SALE, WAGES, HAND, STAFFED, STOCKED };
typedef struct {
    const char *name;
    uint8_t rules;
    enum Policy policy;
    bool two_pits, warrant_opening;
} Plan;

static const Plan plans[] = {
    {"baseline", 0, PARKED, false, false},
    {"longer", T_SEAMS, PARKED, false, false},
    {"steward", T_STEWARD, WARRANT, false, false},
    {"combined", T_SEAMS | T_STEWARD, WARRANT, false, false},
    {"combined_service", T_SEAMS | T_STEWARD, SERVICE, false, false},
    {"manual", 0, MANUAL, false, false},
    {"manual_longer", T_SEAMS, MANUAL, false, false},
    {"manual_service", T_SEAMS, MANUAL_SERVICE, false, false},
    {"combined_all", T_ALL, WARRANT, false, false},
    {"two_hold", 0, HOLD, true, false},
    {"two_raw", 0, RAW_SALE, true, false},
    {"two_wages", 0, WAGES, true, false},
    {"two_hand", 0, HAND, true, false},
    {"two_staff", 0, STAFFED, true, false},
    {"two_stocked", 0, STOCKED, true, false},
    {"two_long_hold", T_SEAMS, HOLD, true, false},
    {"two_long_raw", T_SEAMS, RAW_SALE, true, false},
    {"two_long_wages", T_SEAMS, WAGES, true, false},
    {"two_long_hand", T_SEAMS, HAND, true, false},
    {"two_long_staff", T_SEAMS, STAFFED, true, false},
    {"two_market_hold", T_MARKET, HOLD, true, false},
    {"two_market_raw", T_MARKET, RAW_SALE, true, false},
    {"two_market_wages", T_MARKET, WAGES, true, false},
    {"two_market_hand", T_MARKET, HAND, true, false},
    {"two_market_staff", T_MARKET, STAFFED, true, false},
    {"two_mixed_hold", T_SEAMS | T_MARKET, HOLD, true, false},
    {"two_mixed_raw", T_SEAMS | T_MARKET, RAW_SALE, true, false},
    {"two_mixed_wages", T_SEAMS | T_MARKET, WAGES, true, false},
    {"two_mixed_hand", T_SEAMS | T_MARKET, HAND, true, false},
    {"two_mixed_staff", T_SEAMS | T_MARKET, STAFFED, true, false},
    {"two_mixed_stocked", T_SEAMS | T_MARKET, STOCKED, true, false},
    {"two_all_manual_hold", T_ALL, HOLD, true, false},
    {"two_all_hold", T_ALL, HOLD, true, true},
    {"two_all_raw", T_ALL, RAW_SALE, true, true},
    {"two_all_wages", T_ALL, WAGES, true, true},
    {"two_all_hand", T_ALL, HAND, true, true},
    {"two_all_staff", T_ALL, STAFFED, true, true},
    {"two_all_stocked", T_ALL, STOCKED, true, true},
};
static const uint16_t reference[] = {0x51a7, 0xec1c, 0xfd10, 0x0045, 0x66d5, 0x0000, 0xffff, 0x1809};
static const unsigned cutoffs[] = {12, 24, 42, 48, 72};

typedef struct {
    unsigned rock_total, initial_west, initial_east, initial_sold, previous_sold;
    unsigned first_ship, last_ship, ship_bells, first_fault, first_reported_fault;
    unsigned fail_stock, fail_cargo, failures, blocked;
    unsigned grant, commission, with_west, with_house, with_till, first_east_use, previous_east;
    unsigned lease, capital, ready, recovery, draws, visits, first_visit, service, service_cost, gallery_orders;
    unsigned initial_till, initial_operating, external_support, gallery_meter;
    unsigned previous_fault, previous_permit, review, unseen_loss;
    unsigned warrant_short_house, warrant_short_till, warrant_equipment, warrant_stalled_before_trigger;
    unsigned warrant_death, alert_short_cash;
} PitTrace;

typedef struct {
    const Plan *plan;
    unsigned limit, orders, waits, works, wages, travel_orders, travel_bells, first_departure, city_arrival;
    unsigned city_orders, counter_sessions, last_counter_session, first_city_activity;
    unsigned raw_sales, raw_sold, made_sales, made_sold, bought, setup_cost, toll, care, shop_recovery;
    unsigned hand_batches, staff_batches, produced, first_batch, margin_yes, margin_no, last_made;
    unsigned purchases[GOODS], sales[GOODS], generated[GOODS], used[GOODS];
    PitTrace pit[PITS];
} Run;

static Run run;
static bool observing;

static const SimState *engine(unsigned id)
{
    return id == R.active ? &mine_sim : &K[id].sim;
}

static unsigned stock(unsigned id, unsigned x, unsigned y)
{
    unsigned n = id == R.active ? world_terrain_cells[y + 1u][x] : K[id].terrain[y + 1u][x];
    return n < WORLD_CELL_FLOOR ? n : 0;
}

static unsigned west(unsigned id)
{
    return stock(id, WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y);
}

static unsigned east(unsigned id)
{
    return stock(id, WORLD_BACKUP_DRILL_X, WORLD_FIRST_LEVEL_Y);
}

static unsigned all_rock(unsigned id)
{
    unsigned sum = 0;
    for (unsigned y = WORLD_FIRST_LEVEL_Y; y <= WORLD_LAST_LEVEL_Y; ++y)
        for (unsigned x = WORLD_GALLERY_LEFT; x <= WORLD_GALLERY_RIGHT; ++x)
            sum += stock(id,x,y);
    return sum;
}

static unsigned cargo(unsigned id)
{
    const SimState *s = engine(id);
    unsigned n = s->lift.load + s->crane_load + s->truck_load;
    for (unsigned i = 0; i < SIM_CART_COUNT; ++i) n += s->carts[i].load;
    for (unsigned i = 0; i < s->machine_count; ++i) n += s->machines[i].ore;
    return n;
}

static unsigned installed_stock(unsigned id)
{
    const SimState *s = engine(id);
    unsigned total = 0;
    for (unsigned i = 0; i < s->machine_count; ++i) {
        const SimMachine *m = &s->machines[i];
        if (m->kind == B_DRILL || m->kind == B_HEAVY_DRILL)
            total += stock(id,m->x,m->y);
    }
    return total;
}

static unsigned installed_east(unsigned id)
{
    const SimState *s = engine(id);
    for (unsigned i = 0; i < s->machine_count; ++i) {
        const SimMachine *m = &s->machines[i];
        if ((m->kind == B_DRILL || m->kind == B_HEAVY_DRILL) && m->x == WORLD_BACKUP_DRILL_X)
            return stock(id,m->x,m->y);
    }
    return 0;
}

static unsigned money_pending(unsigned id)
{
    const Holding *h = &R.site[id];
    return h->bag + h->remitted;
}

static unsigned goods_pending(unsigned ware)
{
    unsigned out = 0;
    for (unsigned id = 0; id < TITLES; ++id) {
        const Holding *h = &R.site[id];
        if (h->owned && h->product == ware) out += h->cargo + (h->due ? h->letter.cargo : 0);
    }
    return out;
}

static unsigned rent(void)
{
    return R.site[PHYSIC].earned;
}


static unsigned mine_received(void)
{
    unsigned wages_and_sales = run.wages + run.raw_sales + run.made_sales + rent();
    assert(R.receipts >= wages_and_sales + run.pit[HOME_PIT].draws + run.pit[RED_PIT].draws);
    return R.receipts - wages_and_sales - run.pit[HOME_PIT].draws - run.pit[RED_PIT].draws;
}

static unsigned operating(unsigned id)
{
    const SimState *s = engine(id);
    return s->fuel_paid + s->wages_paid + s->spent + (id == HOME_PIT ? house.paid : 0);
}

static unsigned delivered(unsigned id)
{
    const PitTrace *p = &run.pit[id];
    int result = (int)engine(id)->revenue + (int)(p->initial_till + p->initial_operating + p->gallery_meter +
        p->external_support) - (int)(operating(id) + engine(id)->cash + money_pending(id) + p->draws);
    assert(result >= 0);
    return (unsigned)result;
}

static void recovery(void)
{
    PitTrace *p = &run.pit[RED_PIT];
    if (R.site[RED_PIT].owned && p->ready != ABSENT && p->recovery == ABSENT && delivered(RED_PIT) >= p->capital)
        p->recovery = R.turn;
}

static void audit(void)
{
    assert(R.cash + R.expenses == R.receipts);
    assert(!R.debt && !R.creditor && !R.fine && !R.ending);
    unsigned sold = 0;
    for (unsigned id = 0; id < PITS; ++id) {
        if (!R.site[id].owned) continue;
        const SimState *s = engine(id);
        assert(s->extracted == s->sold + cargo(id));
        assert(run.pit[id].rock_total == all_rock(id) + s->extracted);
        assert(R.site[id].earned == s->revenue);
        sold += s->sold;
    }
    assert(R.extracted == sold);
    for (unsigned ware = 0; ware < GOODS; ++ware)
        assert(run.purchases[ware] + run.generated[ware] ==
            R.inventory[ware] + goods_pending(ware) + run.sales[ware] + run.used[ware]);
}

static void start_pit(unsigned id)
{
    PitTrace *p = &run.pit[id];
    p->rock_total = all_rock(id) + engine(id)->extracted;
    p->initial_west = west(id);
    p->initial_east = east(id);
    p->initial_sold = p->previous_sold = engine(id)->sold;
    p->first_ship = p->last_ship = p->first_fault = p->first_reported_fault = ABSENT;
    p->grant = p->commission = p->first_east_use = p->review = p->unseen_loss = ABSENT;
    p->lease = p->ready = p->recovery = p->first_visit = ABSENT;
    p->initial_till = engine(id)->cash;
    p->initial_operating = operating(id);
}

static void opening(uint16_t seed, const Plan *plan, unsigned horizon)
{
    memset(&run,0,sizeof run);
    run.plan = plan;
    run.limit = horizon;
    run.first_departure = run.city_arrival = run.first_city_activity = ABSENT;
    run.last_counter_session = run.shop_recovery = run.first_batch = run.last_made = ABSENT;
    observing = false;
    sim_init(seed);
    house_reset();
    R.trial_rules = plan->rules;
    trial_set_pace();
    house_act(UI_A);
    for (unsigned n = 0; n < H_FIRST_BREAK + 16u && house.page == H_TOWN; ++n) house_tick();
    assert(house.page == H_DISPATCH && house.incident == H_FIRST_BREAK && !mine_sim.lift.hp);
    assert(!mine_sim.sold);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page == H_OFFER && house.offer == GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y) == P_OK);
    house_enter();
    assert(R.ready && !R.looking && R.active == HOME_PIT && !R.turn && !R.cash);
    start_pit(HOME_PIT);
    for (unsigned ware = 0; ware < GOODS; ++ware)
        run.generated[ware] = R.inventory[ware] + goods_pending(ware);
    audit();
    observing = true;
}

static bool equipment_ready(unsigned id)
{
    const SimState *s = engine(id);
    bool boiler = false;
    if (!s->lift.hp) return false;
    for (unsigned i = 0; i < s->machine_count; ++i) {
        const SimMachine *m = &s->machines[i];
        if (m->kind == B_CRANE && !m->hp) return false;
        if (m->kind == B_BOILER && m->hp) boiler = true;
    }
    return boiler;
}

static void observe_warrant_blocker(unsigned id)
{
    uint8_t permit = R.trial_permit[id];
    const Holding *h = &R.site[id];
    if (!permit || permit > STAFF) return;
    PitTrace *p = &run.pit[id];
    if (R.officer[permit - 1u].dead) {
        ++p->warrant_death;
        return;
    }
    const SimState *s = engine(id);
    bool unable = s->debt || (h->fault && h->fault != DRY) || !equipment_ready(id);
    if (west(id) > TRIGGER) {
        if (unable) ++p->warrant_stalled_before_trigger;
        return;
    }
    if (R.cash < GALLERY + FLOOR) ++p->warrant_short_house;
    else if (unable) ++p->warrant_equipment;
    else if (s->cash < SHIFT_RESERVE) ++p->warrant_short_till;
}

static void observe_warrant_report(void)
{
    PitTrace *p = &run.pit[HOME_PIT];
    if (p->grant == ABSENT || p->commission != ABSENT) return;
    unsigned permit = R.trial_permit[HOME_PIT];
    if (R.officer[0].dead == UNREPORTED) {
        assert(permit == 1u);
        if (p->unseen_loss == ABSENT) p->unseen_loss = R.turn;
    }
    if (R.officer[0].dead == DEAD) assert(permit == PERMIT_REVIEW);
    if (permit == PERMIT_REVIEW && p->review == ABSENT) p->review = R.turn;
}

uint8_t workload_native_next(void);

uint8_t campaign_next(void) MINE_BANKED
{
    if (!observing) return workload_native_next();
    unsigned before_turn = R.turn, before_cash = R.cash, before_spend = R.expenses, before_gross = R.receipts;
    unsigned before_crafted = R.crafted;
    unsigned before_ward_spent = R.site[PHYSIC].spent;
    unsigned before_pit_till[PITS], before_west[PITS], before_works[PITS], before_pit_expenses[PITS];
    for (unsigned id = 0; id < PITS; ++id) {
        if (!R.site[id].owned) continue;
        observe_warrant_blocker(id);
        before_pit_till[id] = engine(id)->cash;
        before_west[id] = west(id);
        before_works[id] = operating(id);
        before_pit_expenses[id] = R.site[id].spent;
    }
    uint8_t result = workload_native_next();
    assert(result == OKAY && R.turn == before_turn + 1u);
    assert(R.cash + R.expenses - before_spend == before_cash + R.receipts - before_gross);
    if (R.travelling) ++run.travel_bells;
    unsigned new_crafted = R.crafted - before_crafted;
    if (new_crafted) {
        assert(R.site[PHYSIC].autonomous && new_crafted <= 2);
        if (run.first_batch == ABSENT) run.first_batch = R.turn;
        ++run.staff_batches;
        run.produced += new_crafted;
        run.last_made = R.turn;
        run.generated[TONIC] += new_crafted;
        ++run.used[SALT];
        ++run.used[ICHOR];
        ++run.toll;
    }
    unsigned shop_bill = R.site[PHYSIC].spent - before_ward_spent;
    assert(shop_bill >= (new_crafted != 0));
    run.care += shop_bill - (new_crafted != 0);
    for (unsigned id = 0; id < PITS; ++id) {
        const Holding *h = &R.site[id];
        if (!h->owned) continue;
        PitTrace *p = &run.pit[id];
        unsigned freight = engine(id)->sold - p->previous_sold;
        if (freight) {
            assert(before_west[id] >= west(id));
            if (p->first_ship == ABSENT) p->first_ship = R.turn;
            p->last_ship = R.turn;
            ++p->ship_bells;
            p->previous_sold += freight;
            run.generated[h->product] += 1u + (freight >= 4u);
        }
        if (h->fault && h->fault != DRY) {
            ++p->blocked;
            if (p->previous_fault != h->fault) ++p->failures;
            if (p->first_fault == ABSENT) {
                p->first_fault = R.turn;
                p->fail_stock = installed_stock(id);
                p->fail_cargo = cargo(id);
            }
        }
        p->previous_fault = h->fault;
        if (p->previous_permit != PERMIT_DONE && R.trial_permit[id] == PERMIT_DONE) {
            assert(p->grant != ABSENT && p->commission == ABSENT);
            assert(before_west[id] <= TRIGGER && before_pit_till[id] >= SHIFT_RESERVE);
            assert(before_cash >= GALLERY + FLOOR && R.expenses >= before_spend + GALLERY);
            /* The placement meter records the pieces actually built. The
             * same bell's holding costs account for normal pit operations. */
            assert(operating(id) - before_works[id] >= h->spent - before_pit_expenses[id]);
            p->gallery_meter = operating(id) - before_works[id] - (h->spent - before_pit_expenses[id]);
            p->commission = R.turn;
            p->with_west = before_west[id];
            p->with_house = before_cash - GALLERY;
            p->with_till = before_pit_till[id];
            p->capital += id == RED_PIT ? GALLERY : 0;
        }
        p->previous_permit = R.trial_permit[id];
        if (p->commission != ABSENT && installed_east(id) < p->previous_east && p->first_east_use == ABSENT)
            p->first_east_use = R.turn;
        p->previous_east = p->commission == ABSENT ? east(id) : installed_east(id);
        if (p->first_reported_fault == ABSENT && h->known.fault && h->known.fault != DRY)
            p->first_reported_fault = R.turn;
    }
    observe_warrant_report();
    recovery();
    audit();
    return result;
}

static unsigned act(uint8_t code, uint8_t arg)
{
    unsigned before_turn = R.turn;
    unsigned result = campaign_act(code,arg);
    if (result != OKAY) return result;
    if (code == ACT_WAIT) ++run.waits;
    else {
        ++run.orders;
        if (code == ACT_TRAVEL) ++run.travel_orders;
        if (code == ACT_WORK) {
            ++run.works;
            run.wages += R.act_value;
        }
    }
    if (code == ACT_WAIT) assert(R.turn == before_turn + arg);
    return result;
}

static void insist(uint8_t code, uint8_t arg)
{
    unsigned result = act(code,arg);
    if (result != OKAY)
        fprintf(stderr,"%04X %s shift %u site %u order %u/%u returned %u, House %u pit %u\n",
            R.seed,run.plan->name,R.turn,R.where,code,arg,result,R.cash,mine_sim.cash);
    assert(result == OKAY);
}

static void wait_bell(void)
{
    assert(R.turn < run.limit);
    insist(ACT_WAIT,1);
}

static bool ride(unsigned day_site)
{
    unsigned turns = campaign_turns(R.home,R.posts[day_site]);
    if (R.turn + turns > run.limit) return false;
    unsigned old = R.where;
    if (day_site == old) return true;
    if (old == HOME_PIT && run.first_departure == ABSENT) run.first_departure = R.turn;
    insist(ACT_TRAVEL,R.posts[day_site]);
    assert(R.where == day_site);
    if (day_site == CITY && run.city_arrival == ABSENT) run.city_arrival = R.turn;
    if (day_site < PITS && R.site[day_site].owned) {
        PitTrace *p = &run.pit[day_site];
        if (p->first_visit == ABSENT) p->first_visit = R.turn;
        ++p->visits;
    }
    observe_warrant_report();
    recovery();
    audit();
    return true;
}

static void withdraw(void)
{
    unsigned till = mine_sim.cash;
    if (!sim_investment_cash()) return;
    insist(ACT_WITHDRAW,R.active);
    run.pit[R.active].draws += till - mine_sim.cash;
}

static bool fund(unsigned cash)
{
    while (R.cash < cash && R.turn < run.limit) wait_bell();
    return R.cash >= cash;
}

static unsigned best_officer(unsigned id)
{
    unsigned best = STAFF;
    for (unsigned i = 0; i < STAFF; ++i) {
        if (R.officer[i].hired || R.officer[i].dead) continue;
        if (best == STAFF || campaign_ability(i,id) > campaign_ability(best,id) ||
            (campaign_ability(i,id) == campaign_ability(best,id) && R.officer[i].cost < R.officer[best].cost))
            best = i;
    }
    return best;
}

static void commission(unsigned id)
{
    PitTrace *p = &run.pit[id];
    assert(p->commission == ABSENT && R.where == id && R.active == id);
    unsigned before = R.cash, till = mine_sim.cash, placement = mine_sim.spent;
    unsigned reason = act(ACT_LOCAL_BUILD,id);
    if (reason == NO_DRILL || reason == SHORT_CASH || reason == ALREADY) return;
    assert(reason == OKAY && R.act_cost == GALLERY && till == mine_sim.cash);
    assert(campaign_east_drill() && R.cash >= before - GALLERY);
    p->gallery_meter = mine_sim.spent - placement;
    ++p->gallery_orders;
    p->commission = R.turn;
    p->with_west = west(id);
    p->with_house = before - GALLERY;
    p->with_till = till;
    p->previous_east = installed_east(id);
    if (id == RED_PIT) p->capital += GALLERY;
    audit();
}

static void sign_warrant(unsigned id)
{
    PitTrace *p = &run.pit[id];
    unsigned cash = R.cash, spent = R.expenses;
    unsigned reason = act(ACT_WARRANT,id);
    if (reason != OKAY) {
        assert(reason == SHORT_CASH || reason == NO_TRANSFER || reason == NOT_READY ||
            reason == NO_DRILL || reason == OVERDRAWN || reason == NO_OFFICER);
        return;
    }
    assert(R.cash == cash && R.expenses == spent && R.trial_permit[id] == R.site[id].officer);
    assert(p->grant == ABSENT && cash >= GALLERY + FLOOR && mine_sim.cash >= SHIFT_RESERVE);
    p->grant = R.turn;
    p->previous_permit = R.trial_permit[id];
}

static void one_opening(void)
{
    withdraw();
    unsigned setup = R.officer[0].cost + 12u + GALLERY + FLOOR;
    if (!fund(setup)) return;
    insist(ACT_HIRE,0);
    insist(ACT_ASSIGN,1);
    insist(ACT_GUARD,HOME_PIT);
    if (run.plan->policy == WARRANT || run.plan->policy == SERVICE) sign_warrant(HOME_PIT);
    ride(CITY);
}

static void return_home(bool service, bool manual)
{
    PitTrace *p = &run.pit[HOME_PIT];
    const Holding *h = &R.site[HOME_PIT];
    if (R.where != CITY) return;
    bool alert = service && !p->service && h->known.fault && h->known.fault != DRY;
    bool needs_service = alert && R.cash >= 3u + 2u * h->known.strength;
    if (alert && !needs_service) ++p->alert_short_cash;
    bool needs_east = manual && p->commission == ABSENT && !p->gallery_orders &&
        (h->known.fault == CLEAR || h->known.fault == DRY) && h->known.stock <= TRIGGER &&
        R.cash >= GALLERY + FLOOR;
    if ((!needs_service && !needs_east) || p->visits >= 1u + (service && manual)) return;
    unsigned round_trip = campaign_turns(R.home,R.posts[HOME_PIT]) +
        campaign_turns(R.posts[HOME_PIT],R.posts[CITY]);
    if (R.turn + round_trip > run.limit) return;
    assert(ride(HOME_PIT));
    if (needs_service) {
        p->service = 1;
        if (h->fault && h->fault != DRY) {
            unsigned arrears = h->fault == STRIKE;
            unsigned why = act(ACT_REPAIR,HOME_PIT);
            if (why == OKAY) {
                p->service_cost = R.act_cost;
                if (arrears) p->external_support += R.act_cost;
            } else assert(why == SHORT_CASH);
        }
    }
    if (manual && p->commission == ABSENT && west(HOME_PIT) <= TRIGGER &&
        R.cash >= GALLERY + FLOOR && mine_sim.cash >= SHIFT_RESERVE &&
        (h->fault == CLEAR || h->fault == DRY)) commission(HOME_PIT);
    assert(ride(CITY));
}

static void two_opening(void)
{
    withdraw();
    if (!run.plan->warrant_opening) {
        if (!fund(GALLERY)) return;
        commission(HOME_PIT);
    }
    if (!fund(R.officer[0].cost)) return;
    insist(ACT_HIRE,0);
    insist(ACT_ASSIGN,1);
    if (run.plan->warrant_opening) {
        if (!fund(GALLERY + FLOOR)) return;
        sign_warrant(HOME_PIT);
    }
    if (!ride(RED_PIT)) return;
    unsigned price = campaign_price(RED_PIT);
    if (!fund(price)) return;
    insist(ACT_BUY,RED_PIT);
    start_pit(RED_PIT);
    PitTrace *p = &run.pit[RED_PIT];
    p->lease = R.turn;
    p->capital = price;
    if (!fund(GALLERY)) return;
    commission(RED_PIT);
    unsigned best = best_officer(RED_PIT);
    if (best == STAFF || !fund(R.officer[best].cost)) return;
    insist(ACT_HIRE,best);
    p->capital += R.act_cost;
    insist(ACT_ASSIGN,(RED_PIT << 3u) | (best + 1u));
    const Holding *h = &R.site[RED_PIT];
    if (h->known.fault && h->known.fault != DRY && R.cash >= campaign_bill(RED_PIT)) {
        unsigned arrears = h->fault == STRIKE;
        if (act(ACT_REPAIR,RED_PIT) == OKAY) {
            p->capital += R.act_cost;
            if (arrears) p->external_support += R.act_cost;
        }
    }
    p->ready = R.turn;
    recovery();
    ride(CITY);
}

static void city_action(void)
{
    ++run.city_orders;
    if (run.last_counter_session != R.turn) {
        ++run.counter_sessions;
        run.last_counter_session = R.turn;
    }
    if (run.first_city_activity == ABSENT) run.first_city_activity = R.turn;
}

static void city_order(uint8_t code, uint8_t arg)
{
    unsigned bell = R.turn;
    insist(code,arg);
    assert(bell == R.turn);
    city_action();
}

static unsigned offer(unsigned good, unsigned count)
{
    if (R.supply[good] + count > 99u) return 0;
    return trial_sale_total(good,R.supply[good],count);
}

static unsigned lot(uint8_t code, uint8_t good, uint8_t n)
{
    unsigned cash = R.cash, bell = R.turn, warehouse = R.inventory[good], shelf = R.supply[good];
    unsigned price = code == ACT_BUY_GOOD ? n * R.price[good] : offer(good,n);
    assert(n && campaign_lot_check(code,good,n) == OKAY);
    assert(campaign_lot(code,good,n) == OKAY && R.turn == bell);
    if (code == ACT_BUY_GOOD) {
        assert(R.cash + price == cash && R.inventory[good] == warehouse + n && R.supply[good] + n == shelf);
        run.purchases[good] += n;
    } else {
        assert(R.cash == cash + price && R.inventory[good] + n == warehouse && R.supply[good] == shelf + n);
        run.sales[good] += n;
        if (good < RAW) {
            run.raw_sales += price;
            run.raw_sold += n;
        } else {
            run.made_sales += price;
            run.made_sold += n;
        }
    }
    ++run.orders;
    city_action();
    return price;
}

static void sell(uint8_t ware)
{
    uint8_t n = campaign_lot_limit(ACT_SELL_GOOD,ware);
    if (n) lot(ACT_SELL_GOOD,ware,n);
}

static void buy_raw(uint8_t ware)
{
    run.bought += lot(ACT_BUY_GOOD,ware,1);
}

static bool prepare_shop(bool staffed)
{
    if (R.site[PHYSIC].owned) return true;
    unsigned best = staffed ? best_officer(PHYSIC) : STAFF;
    unsigned needed = campaign_price(PHYSIC) + R.price[GLASS] + 18u;
    if (best != STAFF) needed += R.officer[best].cost;
    if (!R.supply[GLASS] || R.cash < needed || (staffed && best == STAFF)) return false;
    unsigned before = R.cash;
    city_order(ACT_BUY,PHYSIC);
    lot(ACT_BUY_GOOD,GLASS,1);
    city_order(ACT_FIT,TWIN_PHIAL);
    ++run.used[GLASS];
    if (staffed) {
        city_order(ACT_HIRE,best);
        city_order(ACT_ASSIGN,(PHYSIC << 3u) | (best + 1u));
        city_order(ACT_AUTOMATE,TONIC_WARD);
    }
    run.setup_cost = before - R.cash;
    return true;
}

static bool shop_needs_service(void)
{
    if (!R.site[PHYSIC].fault) return false;
    if (R.cash < campaign_bill(PHYSIC)) return true;
    city_order(ACT_REPAIR,PHYSIC);
    run.care += R.act_cost;
    return false;
}

static void make_if_viable(bool staffed)
{
    if (!prepare_shop(staffed) || shop_needs_service()) return;
    if (staffed && !R.site[PHYSIC].officer) return;
    uint8_t recipe[] = {SALT, ICHOR};
    unsigned cash = staffed, sacrifice = 0;
    unsigned proceeds = offer(TONIC,socket_output(TONIC_WARD));
    for (unsigned i = 0; i < sizeof recipe; ++i) {
        uint8_t material = recipe[i];
        if (R.inventory[material]) sacrifice += offer(material,1);
        else if (R.supply[material]) cash += R.price[material];
        else {
            ++run.margin_no;
            return;
        }
    }
    if (R.cash < cash || proceeds <= cash + sacrifice) {
        ++run.margin_no;
        return;
    }
    ++run.margin_yes;
    for (unsigned i = 0; i < sizeof recipe; ++i)
        if (!R.inventory[recipe[i]]) buy_raw(recipe[i]);
    if (staffed) return;
    unsigned before = R.crafted;
    city_order(ACT_MAKE,TONIC_WARD);
    unsigned units = R.crafted - before;
    assert(units && units <= 2 && R.act_cost == 0);
    ++run.used[SALT];
    ++run.used[ICHOR];
    ++run.hand_batches;
    run.produced += units;
    run.generated[TONIC] += units;
    run.last_made = R.turn;
    if (run.first_batch == ABSENT) run.first_batch = R.turn;
    sell(TONIC);
}

static void stock_shop(void)
{
    if (!prepare_shop(true)) return;
    const uint8_t ingredients[] = {SALT, ICHOR};
    for (unsigned i = 0; i < sizeof ingredients; ++i) {
        uint8_t good = ingredients[i];
        unsigned need = R.inventory[good] < 3u ? 3u - R.inventory[good] : 0;
        unsigned available = campaign_lot_limit(ACT_BUY_GOOD,good);
        unsigned purchase = need < available ? need : available;
        if (purchase) run.bought += lot(ACT_BUY_GOOD,good,purchase);
    }
}

static void trade_policy(bool final)
{
    enum Policy policy = run.plan->policy;
    if (policy == RAW_SALE || (final && policy >= HAND))
        for (unsigned g = 0; g < RAW; ++g) sell(g);
    if (policy >= HAND) {
        if (final || policy != STOCKED) sell(TONIC);
        if (!final && policy == STOCKED && !run.setup_cost) stock_shop();
        if (!final && policy != STOCKED) make_if_viable(policy == STAFFED);
    }
    if (run.setup_cost && run.shop_recovery == ABSENT && run.made_sales + rent() >=
        run.setup_cost + run.bought + run.toll + run.care)
        run.shop_recovery = R.turn;
}

static void play(const Plan *plan, uint16_t seed, unsigned horizon)
{
    opening(seed,plan,horizon);
    if (plan->two_pits) two_opening();
    else one_opening();
    while (R.turn < run.limit) {
        if (!plan->two_pits) {
            return_home(plan->policy == SERVICE || plan->policy == MANUAL_SERVICE,
                plan->policy == MANUAL || plan->policy == MANUAL_SERVICE);
        } else if (R.where == CITY && R.turn >= CITY_START) {
            trade_policy(false);
        }
        if (R.turn == run.limit) break;
        if (plan->policy == WAGES && R.where == CITY && R.turn >= CITY_START) insist(ACT_WORK,0);
        else wait_bell();
    }
    if (plan->two_pits && R.where == CITY && R.turn >= CITY_START) trade_policy(true);
    assert(R.turn == horizon);
    audit();
    unsigned split = delivered(HOME_PIT) + (R.site[RED_PIT].owned ? delivered(RED_PIT) : 0);
    if (mine_received() != split)
        fprintf(stderr,"%04X %s shift %u, mine remittances %u differ from pit ledgers %u\n",
            R.seed,plan->name,R.turn,mine_received(),split);
    assert(mine_received() == split);
    observing = false;
}

typedef struct {
    unsigned leases, plots, spent, elapsed, result;
} TownProbe;

/* Fork off the stopping state after measuring the plan. The four parcel
 * orders may advance four bells. The next run opens a fresh deed. */
static TownProbe town_probe(void)
{
    TownProbe probe = {.result = BAD_SITE};
    if (R.where != CITY) return probe;
    unsigned before = R.expenses, turn = R.turn;
    probe.result = OKAY;
    for (unsigned id = DISTRICT; id < DISTRICT + 3u; ++id) {
        if (!R.site[id].owned) {
            probe.result = campaign_act(ACT_BUY,id);
            if (probe.result != OKAY) break;
        }
        ++probe.leases;
    }
    while (probe.leases == 3u && R.city_data[0] < 4u) {
        unsigned best = STREET_CELLS, price = ABSENT;
        for (unsigned cell = 0; cell < STREET_CELLS; ++cell) {
            if (street_ward(cell) != 0) continue;
            StreetQuote quote;
            street_quote(cell,&quote);
            if (quote.tile.held || !quote.sides || !quote.cost || quote.cost >= price) continue;
            best = cell;
            price = quote.cost;
        }
        if (best == STREET_CELLS) break;
        probe.result = campaign_act(ACT_BLOCK,best);
        if (probe.result != OKAY) break;
        assert(street_held(best) && street_sane());
    }
    probe.plots = R.city_data[0];
    probe.spent = R.expenses - before;
    probe.elapsed = R.turn - turn;
    assert(R.cash + R.expenses == R.receipts);
    return probe;
}

static void show(bool header, uint16_t seed, const char *group)
{
    const Plan *plan = run.plan;
    const SimState *home = engine(HOME_PIT);
    unsigned in_transit = money_pending(HOME_PIT) + money_pending(RED_PIT);
    unsigned held = 0, pending = 0, lost = 0, pit_till = 0;
    for (unsigned g = 0; g < RAW; ++g) {
        held += R.inventory[g];
        pending += goods_pending(g);
    }
    for (unsigned i = 0; i < STAFF; ++i) lost += R.officer[i].dead != 0;
    for (unsigned id = 0; id < PITS; ++id)
        if (R.site[id].owned) pit_till += engine(id)->cash;
    if (header) fputs("group,deed,plan",stdout);
    else printf("%s,%04X,%s",group,seed,plan->name);
#define COL(name,value) do { if (header) fputs("," #name,stdout); else printf(",%d",(int)(value)); } while (0)
    COL(cutoff,run.limit); COL(rules,plan->rules); COL(home_west_open,run.pit[HOME_PIT].initial_west);
    COL(home_east_open,run.pit[HOME_PIT].initial_east); COL(home_sold,home->sold-run.pit[HOME_PIT].initial_sold);
    COL(red_sold,R.site[RED_PIT].owned ? engine(RED_PIT)->sold : 0);
    COL(first_ship,run.pit[HOME_PIT].first_ship); COL(last_ship,run.pit[HOME_PIT].last_ship);
    COL(home_ship_bells,run.pit[HOME_PIT].ship_bells); COL(store_at_failure,run.pit[HOME_PIT].fail_stock);
    COL(cargo_at_failure,run.pit[HOME_PIT].fail_cargo); COL(first_fault,run.pit[HOME_PIT].first_fault);
    COL(first_reported_fault,run.pit[HOME_PIT].first_reported_fault);
    COL(failures,run.pit[HOME_PIT].failures); COL(blocked_bells,run.pit[HOME_PIT].blocked);
    COL(home_west,west(HOME_PIT)); COL(home_east_unmined,east(HOME_PIT)); COL(home_installed,installed_stock(HOME_PIT));
    COL(home_cargo,cargo(HOME_PIT)); COL(home_fault,R.site[HOME_PIT].fault);
    COL(red_installed,R.site[RED_PIT].owned ? installed_stock(RED_PIT) : 0);
    COL(red_cargo,R.site[RED_PIT].owned ? cargo(RED_PIT) : 0); COL(red_fault,R.site[RED_PIT].fault);
    COL(officer_deaths,lost); COL(shaw_dead,R.officer[0].dead != 0);
    COL(owner_orders,run.orders); COL(wait_orders,run.waits); COL(travel_orders,run.travel_orders);
    COL(travel_bells,run.travel_bells); COL(home_return_visits,run.pit[HOME_PIT].visits);
    COL(first_departure,run.first_departure); COL(first_return,run.pit[HOME_PIT].first_visit);
    COL(service_orders,run.pit[HOME_PIT].service_cost != 0); COL(service_cost,run.pit[HOME_PIT].service_cost);
    COL(grant,run.pit[HOME_PIT].grant); COL(commission,run.pit[HOME_PIT].commission);
    COL(manual_east_orders,run.pit[HOME_PIT].gallery_orders); COL(west_at_build,run.pit[HOME_PIT].with_west);
    COL(house_at_build,run.pit[HOME_PIT].with_house); COL(till_at_build,run.pit[HOME_PIT].with_till);
    COL(first_east_use,run.pit[HOME_PIT].first_east_use); COL(permit,R.trial_permit[HOME_PIT]);
    COL(warrant_short_house,run.pit[HOME_PIT].warrant_short_house);
    COL(warrant_short_till,run.pit[HOME_PIT].warrant_short_till);
    COL(warrant_equipment,run.pit[HOME_PIT].warrant_equipment);
    COL(warrant_stalled_before_trigger,run.pit[HOME_PIT].warrant_stalled_before_trigger);
    COL(warrant_death,run.pit[HOME_PIT].warrant_death);
    COL(warrant_unseen_loss,run.pit[HOME_PIT].unseen_loss);
    COL(warrant_review,run.pit[HOME_PIT].review);
    COL(alert_short_cash,run.pit[HOME_PIT].alert_short_cash);
    COL(cash,R.cash); COL(note_due,house.balance); COL(note_paid,house.paid); COL(net_of_note,(int)R.cash-(int)house.balance);
    COL(mine_received,mine_received()); COL(home_received,delivered(HOME_PIT));
    COL(red_received,R.site[RED_PIT].owned ? delivered(RED_PIT) : 0); COL(draws,run.pit[HOME_PIT].draws+run.pit[RED_PIT].draws);
    COL(till,pit_till); COL(mail,in_transit); COL(raw_held,held); COL(raw_pending,pending);
    COL(cash_spent,R.expenses); COL(raw_proceeds,run.raw_sales); COL(raw_sold,run.raw_sold);
    COL(tonic_proceeds,run.made_sales); COL(tonic_sold,run.made_sold); COL(rent,rent());
    COL(wages,run.wages); COL(work_orders,run.works); COL(city_arrival,run.city_arrival);
    COL(counter_sessions,run.counter_sessions); COL(city_orders,run.city_orders); COL(first_city_activity,run.first_city_activity);
    COL(shop_setup,run.setup_cost); COL(shop_inputs,run.bought); COL(shop_toll,run.toll); COL(shop_care,run.care);
    COL(shop_recovery,run.shop_recovery); COL(maker_net,(int)(run.made_sales+rent())-(int)(run.setup_cost+run.bought+run.toll+run.care));
    COL(hand_batches,run.hand_batches); COL(staff_batches,run.staff_batches); COL(first_batch,run.first_batch);
    COL(tonic_made,run.produced); COL(tonic_held,R.inventory[TONIC]); COL(tonic_pending,goods_pending(TONIC));
    COL(qualified_margin_checks,run.margin_yes); COL(unqualified_margin_checks,run.margin_no);
    COL(red_lease,R.site[RED_PIT].owned ? run.pit[RED_PIT].lease : ABSENT);
    COL(red_capital,run.pit[RED_PIT].capital); COL(red_ready,R.site[RED_PIT].owned ? run.pit[RED_PIT].ready : ABSENT);
    COL(red_recovery,R.site[RED_PIT].owned ? run.pit[RED_PIT].recovery : ABSENT);
    COL(ward_lease,campaign_price(PHYSIC));
    COL(shop_package_quote,campaign_price(PHYSIC) + R.price[GLASS] + 18u);
    COL(three_wards_quote,campaign_price(DISTRICT) + campaign_price(DISTRICT+1u) + campaign_price(DISTRICT+2u));
    COL(second_pit_quote,campaign_price(RED_PIT));
    TownProbe probe = {0};
    if (!header) probe = town_probe();
    COL(town_probe_leases,probe.leases); COL(town_probe_plots,probe.plots);
    COL(town_probe_spent,probe.spent); COL(town_probe_bells,probe.elapsed); COL(town_probe_result,probe.result);
#undef COL
    putchar('\n');
}

static void opening_pair(uint16_t seed)
{
    unsigned base_west = 0, base_east = 0;
    for (unsigned slow = 0; slow <= 1; ++slow) {
        opening(seed,&plans[slow],12);
        unsigned initial_west = west(HOME_PIT), initial_east = east(HOME_PIT);
        if (!slow) {
            base_west = initial_west;
            base_east = initial_east;
        } else {
            assert(initial_west == base_west + base_west / 2u);
            assert(initial_east == base_east + base_east / 2u);
        }
        assert(mine_sim.sold == 0);
        wait_bell();
        assert(mine_sim.sold == 3 && west(HOME_PIT) == initial_west - 3u);
        wait_bell();
        assert(mine_sim.sold == (slow ? 5u : 6u));
        observing = false;
    }
}

static void grouped_check(uint16_t seed, const Plan *plan)
{
    enum { REPEATS = 14 };
    Realm books[REPEATS];
    SimState active[REPEATS];
    Claim dormant[REPEATS];
    unsigned stock_at[REPEATS];
    for (unsigned grouped = 0; grouped <= 1; ++grouped) {
        opening(seed,plan,72);
        if (plan->two_pits) {
            two_opening();
            if (R.where != CITY) {
                observing = false;
                return;
            }
            while (R.turn < CITY_START) wait_bell();
            if (R.turn + REPEATS * 3u > run.limit) {
                observing = false;
                return;
            }
            stock_shop();
        } else one_opening();
        assert(R.where == CITY);
        for (unsigned n = 0; n < REPEATS; ++n) {
            for (unsigned i = 0; i < (grouped ? 1u : 3u); ++i) insist(ACT_WAIT,grouped ? 3 : 1);
            if (!grouped) {
                books[n] = R;
                active[n] = mine_sim;
                stock_at[n] = installed_stock(R.active);
                if (plan->two_pits) dormant[n] = K[HOME_PIT];
            } else {
                assert(!memcmp(&R,&books[n],sizeof R));
                assert(!memcmp(&mine_sim,&active[n],sizeof mine_sim));
                assert(stock_at[n] == installed_stock(R.active));
                if (plan->two_pits) assert(!memcmp(&K[HOME_PIT],&dormant[n],sizeof *dormant));
            }
        }
        observing = false;
    }
}

static void run_deed(uint16_t seed, const char *group)
{
    opening_pair(seed);
    grouped_check(seed,&plans[8]);
    for (unsigned i = 0; i < sizeof plans / sizeof *plans; ++i)
        if (plans[i].policy == STOCKED && plans[i].rules == (T_SEAMS | T_MARKET))
            grouped_check(seed,&plans[i]);
    for (unsigned i = 0; i < sizeof plans / sizeof *plans; ++i)
        for (unsigned j = 0; j < sizeof cutoffs / sizeof *cutoffs; ++j) {
            play(&plans[i],seed,cutoffs[j]);
            show(false,seed,group);
        }
}

int main(int argc, char **argv)
{
    if (argc < 2 || argc > 3) return 2;
    char *end;
    unsigned count = strtoul(argv[1],&end,10);
    if (*end || count > 65528u) return 2;
    show(true,0,"");
    if (argc == 3) {
        unsigned deed = strtoul(argv[2],&end,16);
        if (*end || deed > 65535u) return 2;
        run_deed((uint16_t)deed,"single");
        return 0;
    }
    for (unsigned i = 0; i < sizeof reference / sizeof *reference; ++i) run_deed(reference[i],"reference");
    for (unsigned i = 1, n = 0; n < count; ++i) {
        uint16_t deed = (uint16_t)(0x51a7u + 40503u * i);
        bool unique = true;
        for (unsigned j = 0; j < sizeof reference / sizeof *reference; ++j) unique &= deed != reference[j];
        if (unique) {
            run_deed(deed,"sample");
            ++n;
        }
    }
    return ferror(stdout) ? 1 : 0;
}
