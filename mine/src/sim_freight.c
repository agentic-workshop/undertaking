#include "sim_internal.h"

#define BASE_CART_TICKS 4u
#define BASE_LIFT_TICKS 2u
#define CART_LOAD_TICKS 3u
#define CART_UNLOAD_TICKS 2u
#define LIFT_UNLOAD_TICKS 3u
#define TRUCK_WAIT_TICKS 12u
#define TRUCK_TRIP_TICKS 22u
#define CRANE_BATCH_SIZE 2u
#define CRANE_BUFFER 8u

static uint8_t drill_cursor[SIM_CART_COUNT];
static uint8_t lift_cursor, lift_level;

void sim_freight_init(void)
{
    uint8_t level;
    uint8_t y = WORLD_FIRST_LEVEL_Y;
    for (level = 0; level != SIM_CART_COUNT; ++level, y += WORLD_LEVEL_STRIDE) {
        SimCart *cart = &mine_sim.carts[level];
        cart->x = SHAFT_X;
        cart->y = y;
        cart->phase = MINE_FREIGHT_IDLE;
        drill_cursor[level] = 0;
    }
    lift_cursor = 0;
    lift_level = 0;
    mine_sim.lift.y = WORLD_SURFACE_Y;
    mine_sim.lift.phase = MINE_FREIGHT_IDLE;
    mine_sim.lift.hp = 20;
    mine_sim.lift.max_hp = 20;
    mine_sim.truck_away = MINE_TRUCK_DOCKED;
}

void sim_freight_sync_landing(uint8_t y)
{
    /* The first cut fixes this landing before a cart can start hauling here. */
    uint8_t level = world_level_index(y);
    mine_sim.carts[level].y = world_level_y(level);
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
        if (world_building(x, cart->y) == B_FAST_CART) return BASE_CART_TICKS - 2u;
    }
    return BASE_CART_TICKS - 1u;
}

static void cart_dispatch(SimCart *cart, uint8_t level)
{
    uint8_t checked;
    uint8_t slot = drill_cursor[level];

    for (checked = 0; checked != mine_sim.machine_count; ++checked) {
        const SimMachine *machine = &mine_sim.machines[slot];
        uint8_t next = slot + 1u;
        if (next == mine_sim.machine_count) next = 0;
        if (machine->y == cart->y && machine->connected && machine->ore &&
            (machine->ore >= SIM_CART_CAPACITY || !machine->hp ||
             !world_ore_remaining(machine->x, machine->y))) {
            cart->target = slot;
            cart->timer = cart_move_ticks(cart);
            drill_cursor[level] = next;
            freight_event(&cart->phase, MINE_FREIGHT_DISPATCH);
            return;
        }
        slot = next;
    }
}

static void cart_tick(SimCart *cart, uint8_t level)
{
    SimMachine *drill;
    if (wait_ticks(&cart->timer)) return;

    switch (cart->phase) {
    case MINE_FREIGHT_IDLE:
        cart_dispatch(cart, level);
        break;
    case MINE_FREIGHT_OUTBOUND:
        drill = &mine_sim.machines[cart->target];
        if (move_one(&cart->x, drill_dock(drill))) {
            freight_event(&cart->phase, MINE_FREIGHT_ARRIVE);
            cart->timer = CART_LOAD_TICKS;
        } else {
            cart->timer = cart_move_ticks(cart);
        }
        break;
    case MINE_FREIGHT_LOADING:
        drill = &mine_sim.machines[cart->target];
        cart->load = drill->ore;
        if (cart->load > SIM_CART_CAPACITY) cart->load = SIM_CART_CAPACITY;
        drill->ore -= cart->load;
        cart->tier = drill->tier;
        cart->timer = cart_move_ticks(cart);
        freight_event(&cart->phase, MINE_FREIGHT_LOAD);
        break;
    case MINE_FREIGHT_RETURNING:
        if (move_one(&cart->x, SHAFT_X)) {
            freight_event(&cart->phase, MINE_FREIGHT_ARRIVE);
            cart->timer = CART_UNLOAD_TICKS;
        } else {
            cart->timer = cart_move_ticks(cart);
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

uint8_t sim_freight_wants_lift(void)
{
    uint8_t level;
    if (mine_sim.lift.phase != MINE_FREIGHT_IDLE) return 1;
    for (level = 0; level != SIM_CART_COUNT; ++level) {
        if (waiting_for_lift(&mine_sim.carts[level])) return 1;
    }
    return 0;
}

uint8_t sim_freight_wants_crane(void)
{
    return mine_sim.crane_load != 0 || mine_sim.lift.phase == MINE_FREIGHT_UNLOADING;
}

uint8_t sim_freight_wants_crew(void)
{
    uint8_t level;
    if (mine_sim.lift.phase != MINE_FREIGHT_IDLE || mine_sim.crane_load) return 1;
    for (level = 0; level != SIM_CART_COUNT; ++level) {
        if (mine_sim.carts[level].phase != MINE_FREIGHT_IDLE) return 1;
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
    uint8_t level = lift_cursor;
    for (i = 0; i != SIM_CART_COUNT; ++i) {
        if (waiting_for_lift(&mine_sim.carts[level])) {
            lift_level = level;
            lift->target = mine_sim.carts[level].y;
            lift->timer = lift_move_ticks();
            lift_cursor = (level + 1u) & (SIM_CART_COUNT - 1u);
            freight_event(&lift->phase, MINE_FREIGHT_DISPATCH);
            return;
        }
        level = (level + 1u) & (SIM_CART_COUNT - 1u);
    }
}

static void lift_pick_up(SimLift *lift)
{
    SimCart *cart = &mine_sim.carts[lift_level];

    lift->load = cart->load;
    lift->tier = cart->tier;
    cart->load = 0;
    cart->tier = 0;
    freight_event(&cart->phase, MINE_FREIGHT_UNLOAD);
    lift->target = WORLD_SURFACE_Y;
    lift->timer = lift_move_ticks();
    freight_event(&lift->phase, MINE_FREIGHT_LOAD);
}

static void lift_drop_off(SimLift *lift)
{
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

void sim_freight_tick(void)
{
    uint8_t level;
    if (!mine_sim.freight_service) return;
    if (mine_sim.labour_service) {
        uint8_t bottom = world_shaft_bottom();
        for (level = 0; level != SIM_CART_COUNT && mine_sim.carts[level].y <= bottom; ++level) {
            cart_tick(&mine_sim.carts[level], level);
        }
    }
    lift_tick();
    crane_tick();
    truck_tick();
}
