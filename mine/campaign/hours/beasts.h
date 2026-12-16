#ifndef HOURS_BEASTS_H
#define HOURS_BEASTS_H

#include "sim.h"

/* Pigment alone. A stable field slot keeps the same form on both lenses
 * and in the reader. Never ask the campaign which patron is asleep. */
#define HOURS_CHASM(seed,slot) ((((uint8_t)(seed) >> 3) ^ (uint8_t)(slot)) & 1u)

enum {
    BEAST_UP = 1, BEAST_RIGHT, BEAST_DOWN, BEAST_LEFT,
    BEAST_CART_TARGET = 240,
    BEAST_PUSH_TARGET = BEAST_CART_TARGET + SIM_CART_COUNT,
    BEAST_WINDUP_TICKS = 8
};

enum { BEAST_BLOCKED, BEAST_MOVED, BEAST_BRACING };

uint8_t hours_beast_direction(const SimEnemy *enemy, uint8_t x, uint8_t y) MINE_BANKED;
uint8_t hours_beast_windup(const SimEnemy *enemy) MINE_BANKED;
uint8_t hours_beast_facing(const SimEnemy *enemy) MINE_BANKED;
uint8_t hours_beast_step(SimEnemy *enemy, uint8_t direction) MINE_BANKED;
void hours_beast_push(SimEnemy *enemy, uint8_t direction) MINE_BANKED;
uint8_t hours_beast_entrance_clear(void) MINE_BANKED;
uint8_t hours_mite_cart(const SimEnemy *enemy, uint8_t fallback) MINE_BANKED;
uint8_t hours_cart_target(uint8_t target, uint8_t *x, uint8_t *y) MINE_BANKED;
void hours_cart_brake(uint8_t target) MINE_BANKED;

#endif
