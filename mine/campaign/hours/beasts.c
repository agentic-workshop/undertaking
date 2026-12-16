#include "beasts.h"
#include "engineering.h"
#ifdef MINE_BANKED_ROM
#include "machinery.h"
#endif
#include "sim_internal.h"

#define PUSH_PAUSE 8u
#define MITE_REACH 4u
#define MITE_BRAKE 12u

static uint8_t giant(const SimEnemy *enemy)
{
    return enemy->kind == SIM_THREAT_GIANT_FUNGUS || enemy->kind == SIM_THREAT_GIANT_OOZE;
}

uint8_t hours_beast_direction(const SimEnemy *enemy, uint8_t x, uint8_t y) MINE_BANKED
{
    if (enemy->y != y) {
        if (enemy->x != SHAFT_X) x = SHAFT_X;
        else return enemy->y > y ? BEAST_UP : BEAST_DOWN;
    }
    if (enemy->x == x) return 0;
    return enemy->x < x ? BEAST_RIGHT : BEAST_LEFT;
}

uint8_t hours_beast_windup(const SimEnemy *enemy) MINE_BANKED
{
    if (enemy->phase != MINE_THREAT_ATTACKING || !giant(enemy) ||
        enemy->target < BEAST_PUSH_TARGET || enemy->target >= BEAST_PUSH_TARGET + 4u) return 0;
    return enemy->target - BEAST_PUSH_TARGET + BEAST_UP;
}

static void step(uint8_t *x, uint8_t *y, uint8_t direction)
{
    switch (direction) {
    case BEAST_UP: --*y; break;
    case BEAST_RIGHT: ++*x; break;
    case BEAST_DOWN: ++*y; break;
    case BEAST_LEFT: --*x; break;
    }
}

static uint8_t vertical(uint8_t direction)
{
    return direction == BEAST_UP || direction == BEAST_DOWN;
}

static uint8_t walkable(uint8_t x, uint8_t y)
{
    if (x >= WORLD_W || y < WORLD_SURFACE_Y || y > world_shaft_bottom()) return 0;
    if (x == SHAFT_X) return world_terrain(x, y) == TERRAIN_SHAFT;
    if (y == WORLD_SURFACE_Y) return 1;
    return world_is_gallery_pad(x, y);
}

static SimEnemy *enemy_at(uint8_t x, uint8_t y)
{
    uint8_t i;
    SimEnemy *enemy = mine_sim.enemies;
    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i, ++enemy) {
        if (enemy->hp && enemy->x == x && enemy->y == y) return enemy;
    }
    return 0;
}

static SimCart *cart_at(uint8_t x, uint8_t y)
{
    uint8_t i;
    SimCart *cart = mine_sim.carts;
    for (i = 0; i < SIM_CART_COUNT; ++i, ++cart) {
        if (cart->phase != MINE_FREIGHT_IDLE && cart->x == x && cart->y == y) return cart;
    }
    return 0;
}

static uint8_t cart_in_motion(const SimCart *cart)
{
    return cart->phase == MINE_FREIGHT_OUTBOUND || cart->phase == MINE_FREIGHT_RETURNING;
}

static uint8_t cart_path(const SimCart *cart, uint8_t x)
{
    const SimMachine *drill;
    uint8_t dock;

    if (cart->target >= mine_sim.machine_count) return 0;
    drill = &mine_sim.machines[cart->target];
    if (drill->y != cart->y || (drill->kind != B_DRILL && drill->kind != B_HEAVY_DRILL)) return 0;
    dock = drill->x < SHAFT_X ? drill->x + 1u : drill->x - 1u;
    if (dock < SHAFT_X ? (x < dock || x > SHAFT_X) : (x > dock || x < SHAFT_X)) return 0;
    return world_rail_connected(x, cart->y);
}

static uint8_t landing_free(uint8_t x, uint8_t y)
{
    BuildingKind kind;

    if (!walkable(x, y) || enemy_at(x, y) || cart_at(x, y)) return 0;
    if (x == SHAFT_X && mine_sim.lift.y == y) return 0;
    if (x == WORLD_TRUCK_X && y == WORLD_SURFACE_Y && mine_sim.truck_away == MINE_TRUCK_DOCKED) return 0;
    kind = world_building(x, y);
    return kind == B_NONE || kind == B_RAIL || kind == B_FAST_CART;
}

/* A shove braces against one path cell. The next tick can change the
 * occupants before release, so only current positions determine impact. */
uint8_t hours_beast_step(SimEnemy *enemy, uint8_t direction) MINE_BANKED
{
    uint8_t x = enemy->x, y = enemy->y;
    const SimEnemy *other;
    const SimCart *cart;

    if (!direction || (vertical(direction) && x != SHAFT_X)) return BEAST_BLOCKED;
    step(&x, &y, direction);
    if (!walkable(x, y)) return BEAST_BLOCKED;
    other = enemy_at(x, y);
    cart = cart_at(x, y);
    if (cart || other) {
        if (giant(enemy) && ((other && !giant(other) && !cart) ||
            (cart && !other && !vertical(direction) && cart_in_motion(cart)))) return BEAST_BRACING;
        return BEAST_BLOCKED;
    }
    enemy->x = x;
    enemy->y = y;
    return BEAST_MOVED;
}

void hours_beast_push(SimEnemy *enemy, uint8_t direction) MINE_BANKED
{
    uint8_t x = enemy->x, y = enemy->y;
    uint8_t landing_x, landing_y, distance;
    SimEnemy *other;
    SimCart *cart;

    if (!direction || (vertical(direction) && x != SHAFT_X)) return;
    step(&x, &y, direction);
    if (!walkable(x, y)) return;
    other = enemy_at(x, y);
    cart = cart_at(x, y);
    if (cart) {
        if (other || vertical(direction) || !cart_in_motion(cart)) return;
    } else if (!other || giant(other)) {
        return;
    }

    landing_x = x;
    landing_y = y;
    distance = enemy->kind == SIM_THREAT_GIANT_OOZE ? 2u : 1u;
    while (distance--) {
        uint8_t next_x = landing_x, next_y = landing_y;
        step(&next_x, &next_y, direction);
        if (!landing_free(next_x, next_y) || (cart && !cart_path(cart, next_x))) break;
        landing_x = next_x;
        landing_y = next_y;
    }
    if (landing_x == x && landing_y == y) return;

    if (cart) {
        cart->x = landing_x;
        hours_freight_pause(cart, PUSH_PAUSE);
#ifdef MINE_BANKED_ROM
        hours_plant_strike(enemy - mine_sim.enemies, HOURS_PLANT_CART + (cart - mine_sim.carts));
#endif
    } else {
        other->x = landing_x;
        other->y = landing_y;
        if (other->timer < PUSH_PAUSE) other->timer = PUSH_PAUSE;
    }
}

uint8_t hours_beast_entrance_clear(void) MINE_BANKED
{
    uint8_t y = world_shaft_bottom();
    return !enemy_at(SHAFT_X, y) && !cart_at(SHAFT_X, y);
}

uint8_t hours_mite_cart(const SimEnemy *enemy, uint8_t fallback) MINE_BANKED
{
    uint8_t i;
    const SimCart *cart;

    for (i = 0, cart = mine_sim.carts; i < SIM_CART_COUNT; ++i, ++cart) {
        uint8_t offset = enemy->x < cart->x ? cart->x - enemy->x : enemy->x - cart->x;
        if (cart->y == enemy->y && offset <= MITE_REACH && cart_in_motion(cart)) {
            return BEAST_CART_TARGET + i;
        }
    }
    return fallback;
}

uint8_t hours_cart_target(uint8_t target, uint8_t *x, uint8_t *y) MINE_BANKED
{
    const SimCart *cart = &mine_sim.carts[target - BEAST_CART_TARGET];
    if (!cart_in_motion(cart)) return 0;
    *x = cart->x;
    *y = cart->y;
    return 1;
}

void hours_cart_brake(uint8_t target) MINE_BANKED
{
    SimCart *cart = &mine_sim.carts[target - BEAST_CART_TARGET];
    hours_freight_pause(cart, MITE_BRAKE);
}
