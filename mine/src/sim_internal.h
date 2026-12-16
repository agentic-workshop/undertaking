#ifndef MINE_SIM_INTERNAL_H
#define MINE_SIM_INTERNAL_H

#include "sim.h"
#include "fsm.h"

#define SIM_DRILL_BUFFER 8u

extern SimState mine_sim;

/* A campaign moves these otherwise local timers with the matching pit. */
#ifdef MINE_CAMPAIGN
#define SIM_LOCAL
#else
#define SIM_LOCAL static
#endif

uint8_t sim_can_spend(uint8_t cost);
void sim_spend(uint8_t cost);
void sim_record_sale(uint8_t load, uint8_t tier);

void sim_freight_init(void) MINE_BANKED;
void sim_freight_tick(void) MINE_BANKED;
uint8_t sim_freight_wants_lift(void) MINE_BANKED;
uint8_t sim_freight_wants_crane(void) MINE_BANKED;
uint8_t sim_freight_wants_crew(void) MINE_BANKED;
uint8_t sim_freight_drill_busy(uint8_t slot) MINE_BANKED;
void sim_freight_remove_drill(uint8_t slot) MINE_BANKED;
#ifdef MINE_HOURS
uint8_t sim_freight_braked(const SimCart *cart) MINE_BANKED;
#endif

void sim_combat_init(uint16_t seed) MINE_BANKED;
void sim_combat_remove_machine(uint8_t slot) MINE_BANKED;
void sim_threat_tick(void) MINE_BANKED;
uint8_t sim_defence_wants_power(const SimMachine *machine) MINE_BANKED;
void sim_defence_reset(SimMachine *machine) MINE_BANKED;
void sim_defence_tick(SimMachine *machine) MINE_BANKED;

#endif
