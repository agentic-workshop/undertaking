#include <string.h>
#include "minerals.h"
#include "sim_internal.h"
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
#include "hours/machinery.h"
#include "ui.h"
#endif
#ifdef MINE_CAMPAIGN
#include "campaign.h"
#endif
#ifdef MINE_HOUSE
#include "house.h"
#endif
#ifdef MINE_HOURS
#include "hours/workers.h"
#include "hours/fuel.h"
#include "hours/engineering.h"
#include "hours/response.h"
#endif

#define FUEL_PRICE 2u
#define FUEL_TICKS 32u
#define SURFACE_BOILER_POWER 8u
#define GALLERY_BOILER_POWER 10u
#ifdef MINE_HOURS
#define WAGE_PRICE hours_field_pay
#define WAGE_TICKS HOURS_CREW_PAY_TICKS
#else
#define WAGE_PRICE 4u
#define WAGE_TICKS 96u
#endif
#define CREDIT_LIMIT 48u

#define ASK_DRILL 2u
#define ASK_LIFT 2u
#define ASK_CRANE 2u
#define ASK_TURRET 2u
#define ASK_ARC 3u
#define ASK_HEAVY 3u

SimState mine_sim;

SIM_LOCAL uint8_t fuel_owed, wages_owed, repairs_owed;
SIM_LOCAL uint8_t payroll_timer, crew_work;
#ifdef MINE_TRIAL
uint8_t trial_slow_field;
#endif

const SimState *sim_state(void)
{
    return &mine_sim;
}

static uint8_t is_drill(uint8_t kind)
{
    return kind == B_DRILL || kind == B_HEAVY_DRILL;
}

static uint8_t is_turret(uint8_t kind)
{
    return kind == B_TURRET || kind == B_ARC;
}

static uint8_t machine_health(uint8_t kind)
{
    switch (kind) {
    case B_DRILL: return 12;
    case B_HEAVY_DRILL: return 18;
    case B_BOILER: return 16;
    case B_TURRET: return 14;
    case B_ARC: return 20;
    case B_CRANE: return 14;
    default: return 0;
    }
}

static SimMachine *find_machine(uint8_t x, uint8_t y)
{
    uint8_t i;
    SimMachine *machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (machine->x == x && machine->y == y) return machine;
    }
    return 0;
}

const SimMachine *sim_machine_at(uint8_t x, uint8_t y)
{
    return find_machine(x, y);
}

static void install_machine(uint8_t x, uint8_t y, uint8_t kind, uint8_t cost)
{
    uint8_t hp = machine_health(kind);
    SimMachine *machine;

    if (!hp) return;
    machine = find_machine(x, y);
    if (!machine) {
        machine = &mine_sim.machines[mine_sim.machine_count++];
        machine->x = x;
        machine->y = y;
    } else if (is_turret(machine->kind)) {
        sim_defence_reset(machine);
    }
    machine->kind = kind;
    machine->max_hp = hp;
    machine->hp = hp;
    machine->timer = 0;
    machine->powered = 0;
    if (is_turret(kind)) {
        machine->phase = MINE_DEFENCE_DOWN;
        machine->connected = machine->tier = 0;
    } else {
        machine->phase = MINE_DRILL_IDLE;
        machine->tier = world_ore_tier(x, y);
    }
    if (is_drill(kind)) mine_sim.drill_basis[machine - mine_sim.machines] += cost;
}

static void refresh_routes(void)
{
    uint8_t i;
    SimMachine *machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (is_drill(machine->kind)) {
            machine->connected = world_drill_connected(machine->x, machine->y);
        }
    }
}

uint8_t sim_can_spend(uint8_t cost)
{
#ifdef MINE_HOURS
    /* The order screen warns before a purchase would use payroll. */
    return mine_sim.cash>=cost;
#else
    return mine_sim.debt == 0 && mine_sim.cash >= cost + SIM_CASH_RESERVE;
#endif
}

uint16_t sim_investment_cash(void)
{
#ifdef MINE_HOURS
    return mine_sim.cash;
#else
    return sim_can_spend(0) ? mine_sim.cash - SIM_CASH_RESERVE : 0;
#endif
}

void sim_spend(uint8_t cost)
{
    mine_sim.cash -= cost;
    mine_sim.spent += cost;
}

uint8_t sim_credit_available(void)
{
    return CREDIT_LIMIT - mine_sim.debt;
}

static uint8_t can_charge(uint8_t amount)
{
    if (mine_sim.cash >= amount) return 1;
    return amount - mine_sim.cash <= sim_credit_available();
}

static uint8_t charge(uint8_t amount, uint8_t *owed, uint16_t *paid)
{
    uint8_t from_cash;
    uint8_t shortfall;

    if (!can_charge(amount)) return 0;
    from_cash = mine_sim.cash >= amount ? amount : (uint8_t)mine_sim.cash;
    shortfall = amount - from_cash;
    mine_sim.cash -= from_cash;
    *paid += from_cash;
    *owed += shortfall;
    mine_sim.debt += shortfall;
    return 1;
}

static void settle(uint8_t *owed, uint16_t *paid)
{
    uint8_t amount = *owed;
    if (amount > mine_sim.cash) amount = (uint8_t)mine_sim.cash;
    mine_sim.cash -= amount;
    mine_sim.debt -= amount;
    *owed -= amount;
    *paid += amount;
}

uint8_t sim_ore_price(uint8_t tier)
{
    static const uint8_t prices[] = {0, 5, 8, 12};
    return tier < sizeof prices ? prices[tier] : 0;
}

static void settle_debt(void)
{
    if (!mine_sim.debt) return;
    settle(&wages_owed, &mine_sim.wages_paid);
    settle(&fuel_owed, &mine_sim.fuel_paid);
    settle(&repairs_owed, &mine_sim.spent);
}

void sim_record_sale(uint8_t load, uint8_t tier)
{
    uint8_t sales = load * sim_ore_price(tier);
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    uint16_t paid = house.paid;
#endif

    mine_sim.sold += load;
    mine_sim.cash += sales;
    mine_sim.revenue += sales;
#ifdef MINE_HOUSE
    house_collect(sales);
#endif
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    if (mine_sim.sold == load && house.condition == WORKING)
        ui_first_load(load, sales, (uint8_t)(house.paid - paid));
#endif
    settle_debt();
}

uint8_t sim_build_cost(uint8_t kind)
{
    static const uint8_t costs[B_COUNT] = {0, 12, 4, 22, 16, 12, 24, 18, 10, 22, 8, 2, 3};
    return kind < B_COUNT ? costs[kind] : 0;
}

uint8_t sim_build_price(uint8_t x, uint8_t y, uint8_t kind)
{
    uint8_t cost = sim_build_cost(kind);
    uint8_t depth, distance;

    if (!cost || x >= WORLD_W || y >= WORLD_H) return 0;
#ifdef MINE_HOUSE
    if (kind == B_ARMOURED_LIFT) cost += house.drum;
#endif
    if (y <= WORLD_FIRST_LEVEL_Y) depth = 0;
    else depth = y - WORLD_FIRST_LEVEL_Y;
    if (kind == B_SINK) return cost + depth / WORLD_SINK_STEP;
    depth /= WORLD_LEVEL_STRIDE / 2u;
    if (kind == B_TUNNEL) {
        distance = x < SHAFT_X ? SHAFT_X - x : x - SHAFT_X;
        return cost + depth + (distance ? (distance - 1u) >> 1 : 0);
    }
    if (kind == B_HEAVY_DRILL && world_building(x, y) == B_DRILL) cost -= 10u;
    return cost + depth;
}

uint8_t sim_build_uses_recovery_cash(uint8_t x, uint8_t y, uint8_t kind)
{
#ifdef MINE_HOURS
    /* All cash-funded jobs now use the same payroll warning. */
    (void)x; (void)y; (void)kind;
    return 0;
#else
    /* Pay for one complete recovery route from the reserve once the starter seam runs out. */
    if (y != world_recovery_y() ||
        world_ore_remaining(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y) ||
        !world_ore_remaining(WORLD_BACKUP_DRILL_X, y)) return 0;
    if (kind == B_TUNNEL || kind == B_LAMP) {
        if (x != SHAFT_X + 1u && x != WORLD_BACKUP_DRILL_X) return 0;
        return kind == B_TUNNEL || (!world_has_lamp(SHAFT_X + 1u, y) &&
                                   !world_has_lamp(WORLD_BACKUP_DRILL_X, y));
    }
    if (kind == B_RAIL) return x == SHAFT_X + 1u;
    return kind == B_DRILL && x == WORLD_BACKUP_DRILL_X;
#endif
}

uint8_t sim_build_reason(uint8_t x, uint8_t y, uint8_t kind)
{
    uint8_t reason = world_place_reason(x, y, kind, mine_sim.tech);
    uint8_t cost;

    if (reason != P_OK) return reason;
#ifdef MINE_CAMPAIGN
    /* The works will only release a drum against a signed instrument. */
    if (house.drum && kind == B_ARMOURED_LIFT) return P_FUNDS;
#endif
    if (machine_health(kind) && mine_sim.machine_count == SIM_MACHINE_CAPACITY
        && !find_machine(x, y)) return P_LIMIT;
    cost = sim_build_price(x, y, kind);
#ifdef MINE_HOURS
    if (!sim_can_spend(cost)) return P_FUNDS;
#else
    if (!sim_can_spend(cost) &&
        !(sim_build_uses_recovery_cash(x, y, kind) && mine_sim.cash >= cost)) return P_FUNDS;
#endif
    return P_OK;
}

uint8_t sim_build(uint8_t x, uint8_t y, uint8_t kind)
{
    uint8_t reason = sim_build_reason(x, y, kind);
    uint8_t phase, cost;

    phase = mine_fsm_next(MINE_FSM_CONSTRUCTION, MINE_CONSTRUCTION_PENDING,
                          reason == P_OK ? MINE_CONSTRUCTION_COMMIT : MINE_CONSTRUCTION_REFUSE);
    if (reason != P_OK) return reason;
    if (phase != MINE_CONSTRUCTION_ACCEPTED) return P_KIND;

    cost = sim_build_price(x, y, kind);
    reason = world_place(x, y, kind, mine_sim.tech);
    if (reason != P_OK) return reason;
    sim_spend(cost);
    if (kind == B_ARMOURED_LIFT) {
        mine_sim.lift.max_hp = 32;
        mine_sim.lift.hp = mine_sim.lift.max_hp;
#ifdef MINE_HOUSE
        house_repaired();
#endif
    } else {
        install_machine(x, y, kind, cost);
    }
    refresh_routes();
    return P_OK;
}

uint8_t sim_retire_drill_value(uint8_t x, uint8_t y)
{
    const SimMachine *machine = find_machine(x, y);
    if (!machine || !is_drill(machine->kind)) return 0;
    return mine_sim.drill_basis[machine - mine_sim.machines] >> 1;
}

uint8_t sim_retire_drill_reason(uint8_t x, uint8_t y)
{
    const SimMachine *machine = find_machine(x, y);
    if (!machine || !is_drill(machine->kind)) return P_KIND;
    if (world_ore_remaining(x, y)) return P_ORE_REMAINS;
    if (machine->ore || sim_freight_drill_busy(machine - mine_sim.machines))
        return P_FREIGHT_PENDING;
    return P_OK;
}

uint8_t sim_retire_drill(uint8_t x, uint8_t y)
{
    uint8_t reason = sim_retire_drill_reason(x, y);
    uint8_t phase, slot, last, value;

    phase = mine_fsm_next(MINE_FSM_RETIREMENT, MINE_RETIREMENT_PENDING,
                          reason == P_OK ? MINE_RETIREMENT_COMMIT : MINE_RETIREMENT_REFUSE);
    if (reason != P_OK) return reason;
    if (phase != MINE_RETIREMENT_ACCEPTED) return P_KIND;

    slot = find_machine(x, y) - mine_sim.machines;
    value = mine_sim.drill_basis[slot] >> 1;
    world_remove_drill(x, y);
    sim_freight_remove_drill(slot);
    sim_combat_remove_machine(slot);
#ifdef MINE_HOURS
    hours_crew_remove(slot);
#endif
    last = --mine_sim.machine_count;
    for (; slot < last; ++slot) {
        mine_sim.machines[slot] = mine_sim.machines[slot + 1u];
        mine_sim.drill_basis[slot] = mine_sim.drill_basis[slot + 1u];
    }
    memset(&mine_sim.machines[last], 0, sizeof mine_sim.machines[last]);
    mine_sim.drill_basis[last] = 0;
    mine_sim.salvage += value;
    mine_sim.cash += value;
    settle_debt();
    return P_OK;
}

static uint8_t is_lift(uint8_t x, uint8_t y)
{
    return x == SHAFT_X && y == WORLD_SURFACE_Y;
}

uint8_t sim_repair_cost(uint8_t x, uint8_t y)
{
    SimMachine *machine;
    uint8_t missing;
    if (is_lift(x, y)) {
        missing = mine_sim.lift.max_hp - mine_sim.lift.hp;
#ifdef MINE_HOUSE
        if (house.drum) return house.drum + 2u + (missing >> 1);
#endif
    } else {
        machine = find_machine(x, y);
        if (!machine) return 0;
        missing = machine->max_hp - machine->hp;
    }
    return missing ? 2u + (missing >> 1) : 0;
}

uint8_t sim_repair_uses_credit(uint8_t x, uint8_t y)
{
#ifdef MINE_HOUSE
    if (house.drum && is_lift(x, y)) return 0;
#endif
    return is_lift(x, y) || !is_turret(world_building(x, y));
}

uint8_t sim_repair_reason(uint8_t x, uint8_t y)
{
    uint8_t cost = sim_repair_cost(x, y);
    if (!cost) {
        return is_lift(x, y) || find_machine(x, y) ? P_OCCUPIED : P_KIND;
    }
#ifdef MINE_CAMPAIGN
    if (house.drum && is_lift(x, y)) return P_FUNDS;
#endif
    if (sim_repair_uses_credit(x, y)) {
        return can_charge(cost) ? P_OK : P_FUNDS;
    }
#if defined(MINE_HOUSE) && !defined(MINE_CAMPAIGN)
    if (is_lift(x, y)) return mine_sim.cash >= cost ? P_OK : P_FUNDS;
#endif
    return sim_can_spend(cost) ? P_OK : P_FUNDS;
}

uint8_t sim_repair(uint8_t x, uint8_t y)
{
    uint8_t reason = sim_repair_reason(x, y);
    uint8_t cost;
    SimMachine *machine;

    if (reason != P_OK) return reason;
    cost = sim_repair_cost(x, y);
    charge(cost, &repairs_owed, &mine_sim.spent);
    if (is_lift(x, y)) {
        mine_sim.lift.hp = mine_sim.lift.max_hp;
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        hours_plant_repaired(HOURS_PLANT_LIFT);
#endif
#ifdef MINE_HOUSE
        house_repaired();
#endif
    } else {
        machine = find_machine(x, y);
        machine->hp = machine->max_hp;
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        hours_plant_repaired(machine - mine_sim.machines);
#endif
    }
    return P_OK;
}

static uint8_t drill_event(const SimMachine *machine)
{
    if (!machine->hp) return MINE_DRILL_TO_DISABLED;
    if (!mine_sim.labour_service || machine->ore >= SIM_DRILL_BUFFER
        || !mine_sim.lift.hp) return MINE_DRILL_TO_BLOCKED;
    if (!world_ore_remaining(machine->x, machine->y)) return MINE_DRILL_TO_IDLE;
    if (!machine->powered) return MINE_DRILL_TO_NO_POWER;
    return MINE_DRILL_TO_RUNNING;
}

static uint8_t drill_request(const SimMachine *machine)
{
    uint8_t event = drill_event(machine);
    if (event == MINE_DRILL_TO_RUNNING || event == MINE_DRILL_TO_NO_POWER) {
        return machine->kind == B_HEAVY_DRILL ? ASK_HEAVY : ASK_DRILL;
    }
    return 0;
}

static uint8_t machine_request(const SimMachine *machine, uint8_t crane)
{
    if (!machine->hp) return 0;
    if (machine->kind == B_CRANE) return crane;
    if (is_turret(machine->kind) && sim_defence_wants_power(machine)) {
        return machine->kind == B_ARC ? ASK_ARC : ASK_TURRET;
    }
    if (is_drill(machine->kind)) return drill_request(machine);
    return 0;
}

static uint8_t give_power(uint8_t *free, uint8_t requested, uint8_t service)
{
    if (!requested || *free < requested) return 0;
    *free -= requested;
    mine_sim.powered |= service;
    return 1;
}

uint8_t sim_boiler_rating(uint8_t y)
{
    return y == WORLD_SURFACE_Y ? SURFACE_BOILER_POWER : GALLERY_BOILER_POWER;
}

static void fire_boilers(uint8_t surface, uint8_t essential)
{
    uint8_t i;
    SimMachine *machine = mine_sim.machines;
#ifdef MINE_HOURS
    uint8_t use_bunker = house.condition == WORKING;
    if (use_bunker && !mine_sim.steam_service) return;
#endif

    for (i = 0; i != mine_sim.machine_count && mine_sim.power < mine_sim.demand; ++i, ++machine) {
        if (machine->kind != B_BOILER || !machine->hp ||
            (machine->y == WORLD_SURFACE_Y) != surface) continue;
        if (!machine->timer) {
#ifdef MINE_HOURS
            if (use_bunker) {
                machine->timer = hours_fuel_ignite();
                if (!machine->timer) continue;
            } else
#endif
            {
                uint8_t credit = essential && !mine_sim.power;
                if (!credit && mine_sim.cash < FUEL_PRICE + SIM_CASH_RESERVE) continue;
                if (!charge(FUEL_PRICE, &fuel_owed, &mine_sim.fuel_paid)) continue;
                machine->timer = FUEL_TICKS;
            }
        }
        --machine->timer;
        machine->powered = 1;
        mine_sim.power += sim_boiler_rating(machine->y);
        if (mine_sim.fuel < machine->timer) mine_sim.fuel = machine->timer;
    }
}

static void allocate_power(void)
{
    uint8_t i, lift, crane, free, essential, prefer_surface;
    uint8_t drill_floor;
    uint8_t requests[SIM_MACHINE_CAPACITY];
    SimMachine *machine;

    lift = sim_freight_wants_lift() && mine_sim.lift.hp;
    crane = sim_freight_wants_crane() && mine_sim.labour_service ? ASK_CRANE : 0;
    mine_sim.power = 0;
    mine_sim.powered = 0;
    mine_sim.fuel = 0;
    mine_sim.demand = lift ? ASK_LIFT : 0;
    drill_floor = 0;
    crew_work = sim_freight_wants_crew();
    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        machine->powered = 0;
    }
    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
#ifdef MINE_HOURS
        uint8_t request = 0;
        if (machine->kind == B_CRANE || (mine_sim.labour_service && hours_worker(i)))
            request = machine_request(machine, crane);
#else
        uint8_t request = machine_request(machine, crane);
#endif
        requests[i] = request;
        if (request && !drill_floor && is_drill(machine->kind)) drill_floor = request;
        mine_sim.demand += request;
    }
    crew_work = mine_sim.labour_service && (crew_work || drill_floor != 0);
    essential = crew_work || lift;
    prefer_surface = mine_sim.demand <= SURFACE_BOILER_POWER;
    fire_boilers(prefer_surface, essential);
    fire_boilers(!prefer_surface, essential);
    if (!mine_sim.steam_service) mine_sim.power = 0;
    mine_sim.crew = crew_work;
    free = mine_sim.power;
    give_power(&free, lift ? ASK_LIFT : 0, SIM_POWER_LIFT);
    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (machine->kind == B_CRANE) machine->powered = give_power(&free, requests[i], SIM_POWER_CRANE);
    }
    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (is_turret(machine->kind)) {
            /* Hold enough capacity for one working drill whenever possible. */
            if (free < requests[i] + drill_floor) continue;
            machine->powered = give_power(&free, requests[i], SIM_POWER_DEFENCE);
        }
    }
    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (is_drill(machine->kind)) machine->powered = give_power(&free, requests[i], SIM_POWER_DRILL);
    }
}

static void tick_drills(void)
{
    uint8_t i, quantity, rate;
    SimMachine *machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        Terrain ore;
        if (!is_drill(machine->kind)) continue;
#ifdef MINE_HOURS
        if (!hours_response_work(i)) {
            machine->phase = MINE_DRILL_BLOCKED;
            continue;
        }
#endif
        machine->phase = mine_fsm_next(MINE_FSM_DRILL, machine->phase, drill_event(machine));
        if (machine->phase != MINE_DRILL_RUNNING) continue;
        ore = machine->tier > 1u ? world_ore_kind(machine->x, machine->y) : TERRAIN_ORE1;
#ifdef MINE_HOURS
        rate = 18u;
#else
        rate = mine_sim.tech & TECH_HEAVY_DRILL ? 14u : 18u;
#endif
        if (ore == TERRAIN_ORE_FOXFIRE) rate += MINE_FOXFIRE_EXTRA_TICKS;
#ifdef MINE_TRIAL
        if (trial_slow_field) rate += rate >> 1;
#endif
#ifdef MINE_HOURS
        rate = hours_drill_ticks(rate);
#endif
        if (++machine->timer < rate) continue;
        machine->timer = 0;
        quantity = 2u;
        if (machine->kind == B_HEAVY_DRILL) {
            quantity = ore == TERRAIN_ORE_CLEAVABLE ? MINE_CLEAVABLE_HEAVY_QUANTITY : 3u;
        }
        if (quantity > SIM_DRILL_BUFFER - machine->ore) quantity = SIM_DRILL_BUFFER - machine->ore;
        quantity = world_ore_take(machine->x, machine->y, quantity);
        machine->ore += quantity;
#ifdef MINE_HOURS
        if (!hours_fuel_is_coal(machine->x,machine->y))
#endif
        mine_sim.extracted += quantity;
    }
}

static void tick_wages(void)
{
#ifdef MINE_HOURS
    if (!mine_sim.labour_service) return;
#else
    if (!crew_work) return;
#endif
    if (payroll_timer) --payroll_timer;
    if (!payroll_timer && charge(WAGE_PRICE, &wages_owed, &mine_sim.wages_paid)) {
        payroll_timer = WAGE_TICKS;
    }
}

static void tick_defence(void)
{
    uint8_t i;
    SimMachine *machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if ((machine->powered || machine->phase != MINE_DEFENCE_DOWN) &&
            is_turret(machine->kind)) sim_defence_tick(machine);
    }
}

void sim_init(uint16_t seed)
{
    memset(&mine_sim, 0, sizeof mine_sim);
    world_init(seed);
    mine_sim.cash = SIM_START_CASH;
    mine_sim.seed = seed;
    mine_sim.tech = mine_fsm_initial(MINE_FSM_RESEARCH);
    mine_sim.steam_service = 1;
    mine_sim.freight_service = 1;
    mine_sim.labour_service = 1;
    fuel_owed = 0;
    wages_owed = 0;
    repairs_owed = 0;
    payroll_timer = WAGE_TICKS;
    crew_work = 0;
    install_machine(WORLD_START_BOILER_X, WORLD_SURFACE_Y, B_BOILER, 0);
    install_machine(WORLD_START_CRANE_X, WORLD_SURFACE_Y, B_CRANE, 0);
    /* The preinstalled drill carries the standard base value without a cash debit. */
    install_machine(WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y, B_DRILL, sim_build_cost(B_DRILL));
#ifdef MINE_HOURS
    hours_crew_bootstrap();
#endif
    refresh_routes();
    sim_freight_init();
    sim_combat_init(seed);
}

void sim_tick_with_services(uint8_t steam_available, uint8_t freight_available,
                            uint8_t labour_available)
{
    mine_sim.steam_service = steam_available;
    mine_sim.freight_service = freight_available;
    mine_sim.labour_service = labour_available && (payroll_timer || can_charge(WAGE_PRICE));
#ifdef MINE_HOURS
    if (!WAGE_PRICE) mine_sim.labour_service = 0;
#endif
    ++mine_sim.tick;
#define MINE_STAGE(function, description) function();
#include "fsm.def"
#undef MINE_STAGE
}

void sim_tick_with_utilities(uint8_t steam_available, uint8_t freight_available)
{
    sim_tick_with_services(steam_available, freight_available, 1);
}

void sim_tick(void)
{
#ifdef MINE_CAMPAIGN
    if (house.condition != WORKING) {
        house_first_shift();
        return;
    }
#endif
    sim_tick_with_utilities(1, 1);
#ifdef MINE_CAMPAIGN
    campaign_tick();
#endif
}
