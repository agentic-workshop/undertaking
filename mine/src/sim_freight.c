#include "sim_internal.h"
#ifdef MINE_HOURS
#include "house.h"
#include "hours/engineering.h"
#endif
#ifdef MINE_HOURS
#include "hours/fuel.h"
#endif

#define BASE_CART_TICKS 4u
#define BASE_LIFT_TICKS 2u
#define CART_LOAD_TICKS 3u
#define CART_UNLOAD_TICKS 2u
#define LIFT_UNLOAD_TICKS 3u
#define TRUCK_WAIT_TICKS 12u
#define TRUCK_TRIP_TICKS 22u
#define CRANE_BATCH_SIZE 2u
#define CRANE_BUFFER 8u

SIM_LOCAL uint8_t drill_order[SIM_MACHINE_CAPACITY];
SIM_LOCAL uint8_t lift_cursor, lift_cart;

void sim_freight_init(void) MINE_BANKED
{
    uint8_t slot;
    for (slot = 0; slot != SIM_CART_COUNT; ++slot) {
        SimCart *cart = &mine_sim.carts[slot];
        cart->x = SHAFT_X;
        cart->y = SIM_CART_UNASSIGNED_Y;
        cart->phase = MINE_FREIGHT_IDLE;
    }
    /* New machine slots join the end of the dispatch order as they are built. */
    for (slot = 0; slot != SIM_MACHINE_CAPACITY; ++slot) drill_order[slot] = slot;
    lift_cursor = 0;
    lift_cart = 0;
    mine_sim.lift.y = WORLD_SURFACE_Y;
    mine_sim.lift.phase = MINE_FREIGHT_IDLE;
    mine_sim.lift.hp = 20;
    mine_sim.lift.max_hp = 20;
    mine_sim.truck_away = MINE_TRUCK_DOCKED;
}

uint8_t sim_freight_drill_busy(uint8_t target) MINE_BANKED
{
    uint8_t slot;
    for (slot = 0; slot != SIM_CART_COUNT; ++slot) {
        const SimCart *cart = &mine_sim.carts[slot];
        if (cart->phase != MINE_FREIGHT_IDLE && cart->target == target) return 1;
    }
    return 0;
}

void sim_freight_remove_drill(uint8_t target) MINE_BANKED
{
    uint8_t index, write = 0;

    for (index = 0; index != mine_sim.machine_count; ++index) {
        uint8_t slot = drill_order[index];
        if (slot != target) drill_order[write++] = slot > target ? slot - 1u : slot;
    }
    drill_order[write] = write;
    for (index = 0; index != SIM_CART_COUNT; ++index) {
        SimCart *cart = &mine_sim.carts[index];
        if (cart->target == target) {
            cart->target = SIM_MACHINE_CAPACITY;
        } else if (cart->target > target && cart->target < mine_sim.machine_count) {
            --cart->target;
        }
    }
}

static uint8_t wait_ticks(uint8_t *timer)
{
    if (*timer) --*timer;
    return *timer != 0;
}

static uint8_t move_one(uint8_t *position, uint8_t target)
{
    if (*position < target) ++*position;
    else if (*position > target) --*position;
    return *position == target;
}

static void freight_event(uint8_t *phase, uint8_t event)
{
    *phase = mine_fsm_next(MINE_FSM_FREIGHT, *phase, event);
}

static uint8_t drill_dock(const SimMachine *machine)
{
    return machine->x < SHAFT_X ? machine->x + 1u : machine->x - 1u;
}

#ifndef MINE_HOURS
static uint8_t cart_move_ticks(const SimCart *cart)
{
    const SimMachine *drill;
    uint8_t left, right, x;
    if (!(mine_sim.tech & TECH_FAST_CART)) return BASE_CART_TICKS;
    drill = &mine_sim.machines[cart->target];
    x = drill_dock(drill);
    left = x < SHAFT_X ? x : SHAFT_X;
    right = x > SHAFT_X ? x : SHAFT_X;
    for (x = left; x <= right; ++x) {
        if (world_rail_kind(x, cart->y) == B_FAST_CART) return BASE_CART_TICKS - 2u;
    }
    return BASE_CART_TICKS - 1u;
}
#endif

#ifdef MINE_HOURS
enum {
    CART_EDGE_LENGTH = 40, CART_EDGE_CLOCK = 0x80, CART_FAST_EDGE = 0x40,
    CART_EDGE_CREDIT = 0x3f, CART_BRAKE = 0x20, CART_BRAKE_TICKS = 0x1f,
    CART_LOADING_TICKS = 7, CART_LOADING_CREDIT_SHIFT = 3
};

uint8_t sim_freight_braked(const SimCart *cart) MINE_BANKED
{
    return (cart->phase == MINE_FREIGHT_OUTBOUND || cart->phase == MINE_FREIGHT_RETURNING) &&
           (cart->timer & (CART_EDGE_CLOCK | CART_BRAKE)) == CART_BRAKE;
}

void hours_freight_pause(SimCart *cart, uint8_t ticks) MINE_BANKED
{
    if (!ticks || (cart->phase != MINE_FREIGHT_OUTBOUND &&
                   cart->phase != MINE_FREIGHT_RETURNING)) return;
    if (ticks > CART_BRAKE_TICKS) ticks = CART_BRAKE_TICKS;
    if ((cart->timer & (CART_EDGE_CLOCK | CART_BRAKE)) != CART_BRAKE ||
        (cart->timer & CART_BRAKE_TICKS) < ticks) {
        cart->timer = CART_BRAKE | ticks;
    }
}

static void cart_start_edge(SimCart *cart, uint8_t destination, uint8_t credit)
{
    if (house.condition == WORKING) {
        uint8_t rail_x = cart->x;
        if (destination != SHAFT_X) move_one(&rail_x, destination);
        /* Both directions use the rail at the edge's end away from the shaft. */
        cart->timer = CART_EDGE_CLOCK | credit;
        if (world_rail_kind(rail_x, cart->y) == B_FAST_CART) cart->timer |= CART_FAST_EDGE;
        return;
    }
    cart->timer = BASE_CART_TICKS;
}

static uint8_t cart_wait(SimCart *cart, uint8_t destination, uint8_t *credit)
{
    uint8_t timer = cart->timer;
    if (cart->phase == MINE_FREIGHT_LOADING) {
        /* Keep the partial edge across loading, so it counts on the return trip. */
        if (timer & CART_LOADING_TICKS) --cart->timer;
        *credit = timer >> CART_LOADING_CREDIT_SHIFT;
        return cart->timer & CART_LOADING_TICKS;
    }
    if (cart->phase == MINE_FREIGHT_OUTBOUND || cart->phase == MINE_FREIGHT_RETURNING) {
        if (timer & CART_EDGE_CLOCK) {
            uint8_t speed = 10u + hours_field_level(HX_HAULAGE);
            if (timer & CART_FAST_EDGE) speed <<= 1u;
            *credit = (timer & CART_EDGE_CREDIT) + speed;
            if (*credit < CART_EDGE_LENGTH) {
                cart->timer = (timer & (CART_EDGE_CLOCK | CART_FAST_EDGE)) | *credit;
                return 1;
            }
            *credit -= CART_EDGE_LENGTH;
            return 0;
        }
        if (timer & CART_BRAKE) {
            if (--cart->timer == CART_BRAKE) cart_start_edge(cart, destination, 0);
            return 1;
        }
        /* A cart from an older journal finishes its current edge at the old pace. */
    }
    return wait_ticks(&cart->timer);
}
#endif

static uint8_t available_row(uint8_t row, const uint8_t *occupied, uint8_t count)
{
    uint8_t i;
    for (i = 0; i != count; ++i) {
        if (occupied[i] == row) return 0;
    }
    return 1;
}

static void dispatch_carts(const uint8_t *idle, uint8_t idle_count,
                           uint8_t *occupied, uint8_t occupied_count)
{
    uint8_t index = 0;
    uint8_t checked = mine_sim.machine_count;
    uint8_t assigned = 0;
    while (checked && assigned != idle_count) {
        uint8_t target = drill_order[index];
        const SimMachine *machine = &mine_sim.machines[target];
        --checked;
        if (machine->ore && machine->connected &&
            available_row(machine->y, occupied, occupied_count) &&
            (machine->ore >= SIM_CART_CAPACITY || !machine->hp ||
             !world_ore_remaining(machine->x, machine->y))) {
            uint8_t next;
            SimCart *cart = &mine_sim.carts[idle[assigned++]];
            cart->y = machine->y;
            occupied[occupied_count++] = cart->y;
            cart->target = target;
#ifdef MINE_HOURS
            freight_event(&cart->phase, MINE_FREIGHT_DISPATCH);
            cart_start_edge(cart, drill_dock(machine), 0);
#else
            cart->timer = cart_move_ticks(cart);
            freight_event(&cart->phase, MINE_FREIGHT_DISPATCH);
#endif

            /* A dispatched machine goes to the back so waiting drills get the next opening. */
            for (next = index + 1u; next != mine_sim.machine_count; ++next) {
                drill_order[next - 1u] = drill_order[next];
            }
            drill_order[next - 1u] = target;
        } else {
            ++index;
        }
    }
}

static void cart_tick(SimCart *cart)
{
    SimMachine *drill;
#ifdef MINE_HOURS
    uint8_t credit = 0;
    uint8_t destination = SHAFT_X;
    if (cart->phase == MINE_FREIGHT_OUTBOUND) destination = drill_dock(&mine_sim.machines[cart->target]);
    if (cart_wait(cart, destination, &credit)) return;
#else
    if (wait_ticks(&cart->timer)) return;
#endif

    switch (cart->phase) {
    case MINE_FREIGHT_OUTBOUND:
#ifdef MINE_HOURS
        if (move_one(&cart->x, destination)) {
#else
        drill = &mine_sim.machines[cart->target];
        if (move_one(&cart->x, drill_dock(drill))) {
#endif
            freight_event(&cart->phase, MINE_FREIGHT_ARRIVE);
            cart->timer = CART_LOAD_TICKS;
#ifdef MINE_HOURS
            cart->timer |= credit << CART_LOADING_CREDIT_SHIFT;
#endif
        } else {
#ifdef MINE_HOURS
            cart_start_edge(cart, destination, credit);
#else
            cart->timer = cart_move_ticks(cart);
#endif
        }
        break;
    case MINE_FREIGHT_LOADING:
        drill = &mine_sim.machines[cart->target];
        cart->load = drill->ore;
        if (cart->load > SIM_CART_CAPACITY) cart->load = SIM_CART_CAPACITY;
        drill->ore -= cart->load;
#ifdef MINE_HOURS
        cart->tier = hours_fuel_is_coal(drill->x, drill->y) ? HH_COAL_TIER : drill->tier;
        freight_event(&cart->phase, MINE_FREIGHT_LOAD);
        cart_start_edge(cart, SHAFT_X, credit);
#else
        cart->tier = drill->tier;
        cart->timer = cart_move_ticks(cart);
        freight_event(&cart->phase, MINE_FREIGHT_LOAD);
#endif
        break;
    case MINE_FREIGHT_RETURNING:
        if (move_one(&cart->x, SHAFT_X)) {
            freight_event(&cart->phase, MINE_FREIGHT_ARRIVE);
            cart->timer = CART_UNLOAD_TICKS;
        } else {
#ifdef MINE_HOURS
            cart_start_edge(cart, SHAFT_X, credit);
#else
            cart->timer = cart_move_ticks(cart);
#endif
        }
        break;
    default:
        break;
    }
}

static uint8_t waiting_for_lift(const SimCart *cart)
{
    return cart->phase == MINE_FREIGHT_UNLOADING && !cart->timer;
}

uint8_t sim_freight_wants_lift(void) MINE_BANKED
{
    uint8_t slot;
    if (mine_sim.lift.phase != MINE_FREIGHT_IDLE) return 1;
    for (slot = 0; slot != SIM_CART_COUNT; ++slot) {
        if (waiting_for_lift(&mine_sim.carts[slot])) return 1;
    }
    return 0;
}

uint8_t sim_freight_wants_crane(void) MINE_BANKED
{
#ifdef MINE_HOURS
    if (mine_sim.lift.load && mine_sim.lift.tier == HH_COAL_TIER) return mine_sim.crane_load != 0;
#endif
    return mine_sim.crane_load != 0 || mine_sim.lift.phase == MINE_FREIGHT_UNLOADING;
}

uint8_t sim_freight_wants_crew(void) MINE_BANKED
{
    uint8_t slot;
    if (mine_sim.lift.phase != MINE_FREIGHT_IDLE || mine_sim.crane_load) return 1;
    for (slot = 0; slot != SIM_CART_COUNT; ++slot) {
        if (mine_sim.carts[slot].phase != MINE_FREIGHT_IDLE) return 1;
    }
    return 0;
}

static uint8_t lift_move_ticks(void)
{
    return world_building(SHAFT_X, WORLD_SURFACE_Y) == B_ARMOURED_LIFT
        ? 1u : BASE_LIFT_TICKS;
}

static void lift_dispatch(SimLift *lift)
{
    uint8_t i;
    uint8_t slot = lift_cursor;
    for (i = 0; i != SIM_CART_COUNT; ++i) {
        if (waiting_for_lift(&mine_sim.carts[slot])) {
            lift_cart = slot;
            lift->target = mine_sim.carts[slot].y;
            lift->timer = lift_move_ticks();
            lift_cursor = (slot + 1u) & (SIM_CART_COUNT - 1u);
            freight_event(&lift->phase, MINE_FREIGHT_DISPATCH);
            return;
        }
        slot = (slot + 1u) & (SIM_CART_COUNT - 1u);
    }
}

static void lift_pick_up(SimLift *lift)
{
    SimCart *cart = &mine_sim.carts[lift_cart];

    lift->load = cart->load;
    lift->tier = cart->tier;
    cart->load = 0;
    cart->tier = 0;
    cart->y = SIM_CART_UNASSIGNED_Y;
    freight_event(&cart->phase, MINE_FREIGHT_UNLOAD);
    lift->target = WORLD_SURFACE_Y;
    lift->timer = lift_move_ticks();
    freight_event(&lift->phase, MINE_FREIGHT_LOAD);
}

static void lift_drop_off(SimLift *lift)
{
#ifdef MINE_HOURS
    if (lift->load && lift->tier == HH_COAL_TIER) {
        lift->load -= hours_fuel_unload(lift->load);
        if (!lift->load) freight_event(&lift->phase, MINE_FREIGHT_UNLOAD);
        return;
    }
#endif
    if (!(mine_sim.powered & SIM_POWER_CRANE)) return;
    if (mine_sim.crane_load != 0 && mine_sim.crane_tier != lift->tier) return;
    if (lift->load > CRANE_BUFFER - mine_sim.crane_load) return;

    mine_sim.crane_load += lift->load;
    mine_sim.crane_tier = lift->tier;
    lift->load = 0;
    lift->tier = 0;
    freight_event(&lift->phase, MINE_FREIGHT_UNLOAD);
}

static void lift_tick(void)
{
    SimLift *lift = &mine_sim.lift;
    if (!(mine_sim.powered & SIM_POWER_LIFT) || wait_ticks(&lift->timer)) return;

    switch (lift->phase) {
    case MINE_FREIGHT_IDLE:
        lift_dispatch(lift);
        break;
    case MINE_FREIGHT_OUTBOUND:
    case MINE_FREIGHT_RETURNING:
        if (move_one(&lift->y, lift->target)) {
            freight_event(&lift->phase, MINE_FREIGHT_ARRIVE);
            lift->timer = LIFT_UNLOAD_TICKS;
        } else {
            lift->timer = lift_move_ticks();
        }
        break;
    case MINE_FREIGHT_LOADING:
        if (mine_sim.labour_service) lift_pick_up(lift);
        break;
    case MINE_FREIGHT_UNLOADING:
        lift_drop_off(lift);
        break;
    }
}

static void crane_tick(void)
{
    uint8_t i, amount;
    SimMachine *machine;

    if (!mine_sim.crane_load || mine_sim.truck_away == MINE_TRUCK_AWAY) return;
    if (mine_sim.truck_load && mine_sim.truck_tier != mine_sim.crane_tier) return;

    machine = mine_sim.machines;
    for (i = 0; i != mine_sim.machine_count; ++i, ++machine) {
        if (machine->kind != B_CRANE || !machine->powered) continue;
        if (wait_ticks(&machine->timer)) continue;
        amount = CRANE_BATCH_SIZE;
        if (amount > mine_sim.crane_load) amount = mine_sim.crane_load;
        if (amount > SIM_TRUCK_CAPACITY - mine_sim.truck_load) {
            amount = SIM_TRUCK_CAPACITY - mine_sim.truck_load;
        }
        if (!amount) return;
        if (!mine_sim.truck_load) mine_sim.truck_timer = TRUCK_WAIT_TICKS;
        mine_sim.truck_tier = mine_sim.crane_tier;
        mine_sim.truck_load += amount;
        mine_sim.crane_load -= amount;
        machine->timer = LIFT_UNLOAD_TICKS;
    }
}

static void truck_tick(void)
{
    if (mine_sim.truck_away == MINE_TRUCK_AWAY) {
        if (!wait_ticks(&mine_sim.truck_timer)) {
            mine_sim.truck_away = mine_fsm_next(MINE_FSM_TRUCK, mine_sim.truck_away,
                                                MINE_TRUCK_RETURN);
        }
        return;
    }
    if (!mine_sim.truck_load) return;
    if (wait_ticks(&mine_sim.truck_timer) && mine_sim.truck_load < SIM_TRUCK_CAPACITY) return;

    mine_sim.truck_away = mine_fsm_next(MINE_FSM_TRUCK, mine_sim.truck_away,
                                       MINE_TRUCK_DEPART);
    sim_record_sale(mine_sim.truck_load, mine_sim.truck_tier);
    mine_sim.truck_load = 0;
    mine_sim.truck_tier = 0;
    mine_sim.truck_timer = TRUCK_TRIP_TICKS;
}

void sim_freight_tick(void) MINE_BANKED
{
    uint8_t slot;
    if (!mine_sim.freight_service) return;
    if (mine_sim.labour_service) {
        uint8_t occupied[SIM_CART_COUNT], idle[SIM_CART_COUNT];
        uint8_t occupied_count = 0, idle_count = 0;
        for (slot = 0; slot != SIM_CART_COUNT; ++slot) {
            SimCart *cart = &mine_sim.carts[slot];
            if (cart->phase == MINE_FREIGHT_IDLE) {
                idle[idle_count++] = slot;
            } else {
                occupied[occupied_count++] = cart->y;
                cart_tick(cart);
            }
        }
        if (idle_count) dispatch_carts(idle, idle_count, occupied, occupied_count);
    }
    lift_tick();
    crane_tick();
    truck_tick();
}
