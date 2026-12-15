#include "sim_internal.h"

#ifdef MINE_HOURS
/* The field's technology mask is a projection of the House patent book.
 * Placement still reads it, while all upgrades settle against House cash. */
uint8_t sim_research_cost(uint8_t research) MINE_BANKED
{
    (void)research;
    return 0;
}

uint8_t sim_research_reason(uint8_t research) MINE_BANKED
{
    return research<SIM_RESEARCH_COUNT ? P_LOCKED : P_KIND;
}

uint8_t sim_research(uint8_t research) MINE_BANKED
{
    return sim_research_reason(research);
}
#else
static uint8_t research_flag(uint8_t research)
{
    switch (research) {
    case SIM_HAULAGE: return TECH_FAST_CART;
    case SIM_EXTRACTION: return TECH_HEAVY_DRILL;
    case SIM_ARMOUR: return TECH_ARMOURED_LIFT;
    case SIM_GUNNERY: return TECH_ARC;
    default: return 0;
    }
}

uint8_t sim_research_cost(uint8_t research) MINE_BANKED
{
    switch (research) {
    case SIM_HAULAGE: return 18;
    case SIM_EXTRACTION: return 24;
    case SIM_ARMOUR: return 28;
    case SIM_GUNNERY: return 28;
    default: return 0;
    }
}

uint8_t sim_research_reason(uint8_t research) MINE_BANKED
{
    uint8_t flag = research_flag(research);

    if (!flag) return P_KIND;
    if (mine_sim.tech & flag) return P_OCCUPIED;
    if (!mine_fsm_can(MINE_FSM_RESEARCH, mine_sim.tech, research)) return P_LOCKED;
    if (!sim_can_spend(sim_research_cost(research))) return P_FUNDS;
    return P_OK;
}

uint8_t sim_research(uint8_t research) MINE_BANKED
{
    uint8_t reason = sim_research_reason(research);

    if (reason != P_OK) return reason;
    mine_sim.tech = mine_fsm_next(MINE_FSM_RESEARCH, mine_sim.tech, research);
    sim_spend(sim_research_cost(research));
    return P_OK;
}
#endif
