#ifndef MINE_SIM_H
#define MINE_SIM_H

#include <stdint.h>
#include "banking.h"
#include "world.h"
#include "fsm.h"

#define SIM_CART_COUNT 4u
#define SIM_CART_UNASSIGNED_Y WORLD_H
#define SIM_ENEMY_CAPACITY 3
#define SIM_DEFENCE_LOCK_MASK 3u
#define SIM_DEFENCE_CONTACT_SHIFT 2u
#define SIM_MACHINE_CAPACITY 24
#define SIM_CART_CAPACITY 6
#define SIM_LIFT_CAPACITY SIM_CART_CAPACITY
#define SIM_TRUCK_CAPACITY 8
#define SIM_START_CASH 44
#define SIM_CASH_RESERVE 24

#define SIM_POWER_LIFT 1u
#define SIM_POWER_CRANE 2u
#define SIM_POWER_DEFENCE 4u
#define SIM_POWER_DRILL 8u

typedef enum {
    SIM_HAULAGE = MINE_RESEARCH_HAULAGE,
    SIM_EXTRACTION = MINE_RESEARCH_EXTRACTION,
    SIM_ARMOUR = MINE_RESEARCH_ARMOUR,
    SIM_GUNNERY = MINE_RESEARCH_GUNNERY,
    SIM_RESEARCH_COUNT
} SimResearch;

typedef enum {
    SIM_THREAT_NONE,
    SIM_THREAT_FUNGUS,
    SIM_THREAT_VINE,
    SIM_THREAT_OOZE,
#ifdef MINE_HOURS
    SIM_THREAT_BELL_MITE,
    SIM_THREAT_FLINTBACK,
    SIM_THREAT_GIANT_FUNGUS,
    SIM_THREAT_GIANT_OOZE,
#endif
} SimThreat;

typedef enum {
    SIM_IDLE = MINE_FREIGHT_IDLE,
    SIM_OUTBOUND = MINE_FREIGHT_OUTBOUND,
    SIM_LOADING = MINE_FREIGHT_LOADING,
    SIM_RETURNING = MINE_FREIGHT_RETURNING,
    SIM_UNLOADING = MINE_FREIGHT_UNLOADING
} SimPhase;

typedef struct {
    /* Defences use connected for a one-based threat slot. During impact its high
     * bits hold the contact column and tier holds the contact row. */
    uint8_t x, y, kind, hp, max_hp, timer, ore, powered, tier, phase, connected;
} SimMachine;

typedef struct {
    uint8_t x, y, load, tier, phase, timer, target;
} SimCart;

typedef struct {
    uint8_t y, target, load, tier, phase, timer, hp, max_hp;
} SimLift;

typedef struct {
    uint8_t x, y, kind, hp, timer, phase, target;
} SimEnemy;

typedef struct {
    uint16_t cash, extracted, sold, revenue, fuel_paid, wages_paid, spent;
    uint16_t tick, seed;
    uint8_t debt, power, demand, powered, fuel, tech, wave, machine_count;
    uint8_t steam_service, freight_service, labour_service, crew;
    uint8_t truck_load, truck_tier, truck_timer, truck_away;
    uint8_t crane_load, crane_tier;
    SimMachine machines[SIM_MACHINE_CAPACITY];
    SimCart carts[SIM_CART_COUNT];
    SimLift lift;
    SimEnemy enemies[SIM_ENEMY_CAPACITY];
    uint16_t salvage;
    uint8_t drill_basis[SIM_MACHINE_CAPACITY];
} SimState;

void sim_init(uint16_t seed);
void sim_tick(void);
/* Supply inputs are sampled at the start of each fixed step. */
void sim_tick_with_utilities(uint8_t steam_available, uint8_t freight_available);
void sim_tick_with_services(uint8_t steam_available, uint8_t freight_available,
                            uint8_t labour_available);
uint8_t sim_build(uint8_t x, uint8_t y, uint8_t kind);
uint8_t sim_build_reason(uint8_t x, uint8_t y, uint8_t kind);
uint8_t sim_build_price(uint8_t x, uint8_t y, uint8_t kind);
/* These queries describe the funding rule. Order validation still checks the site and equipment. */
uint8_t sim_build_uses_recovery_cash(uint8_t x, uint8_t y, uint8_t kind);
uint8_t sim_repair_uses_credit(uint8_t x, uint8_t y);
uint8_t sim_retire_drill(uint8_t x, uint8_t y);
uint8_t sim_retire_drill_reason(uint8_t x, uint8_t y);
uint8_t sim_retire_drill_value(uint8_t x, uint8_t y);
uint8_t sim_repair(uint8_t x, uint8_t y);
uint8_t sim_repair_reason(uint8_t x, uint8_t y);
uint8_t sim_research(uint8_t research) MINE_BANKED;
uint8_t sim_research_reason(uint8_t research) MINE_BANKED;
/* Base prices for callers that do not have a construction site. */
uint8_t sim_build_cost(uint8_t kind);
uint8_t sim_repair_cost(uint8_t x, uint8_t y);
/* Common steam supplied per firing tick at this construction depth. */
uint8_t sim_boiler_rating(uint8_t y);
uint8_t sim_research_cost(uint8_t research) MINE_BANKED;
uint8_t sim_ore_price(uint8_t tier);
uint16_t sim_investment_cash(void);
uint8_t sim_credit_available(void);
const SimMachine *sim_machine_at(uint8_t x, uint8_t y);
const SimState *sim_state(void);

#endif
