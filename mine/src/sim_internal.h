#ifndef MINE_SIM_INTERNAL_H
#define MINE_SIM_INTERNAL_H

#include "sim.h"
#include "fsm.h"

extern SimState mine_sim;

uint8_t sim_can_spend(uint8_t cost);
void sim_spend(uint8_t cost);
void sim_record_sale(uint8_t load, uint8_t tier);

void sim_freight_init(void);
void sim_freight_sync_landing(uint8_t y);
void sim_freight_tick(void);
uint8_t sim_freight_wants_lift(void);
uint8_t sim_freight_wants_crane(void);
uint8_t sim_freight_wants_crew(void);

void sim_combat_init(uint16_t seed);
void sim_threat_tick(void);
uint8_t sim_defence_wants_power(const SimMachine *machine);
void sim_defence_tick(SimMachine *machine);

#endif
