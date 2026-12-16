#ifndef HOURS_MENU_CASH_H
#define HOURS_MENU_CASH_H
#include "sim_internal.h"
#include "hours/workers.h"

/* The next full field payroll covers a shift worked in the books as
 * well. Coal orders and standing plans use the House account. */
enum { PIT_RED, PIT_AMBER, PIT_YELLOW, PIT_CUSHION=6, PIT_ALL=128 };
static inline uint16_t pit_expense(void)
{
    return (uint16_t)mine_sim.debt+hours_field_pay;
}

static inline uint8_t pit_band(uint16_t cash,uint16_t expense)
{
    if (cash<expense) return PIT_RED;
    return cash-expense<PIT_CUSHION ? PIT_AMBER : PIT_YELLOW;
}

static inline uint16_t pit_keep(uint8_t hands)
{
    return (uint16_t)hands*HOURS_CREW_RATE+PIT_CUSHION;
}

static inline uint32_t pit_surplus(uint32_t cash,uint16_t payroll)
{
    uint16_t keep=payroll+PIT_CUSHION;
    return cash>keep ? cash-keep : 0;
}

static inline uint16_t pit_transfer(uint8_t all)
{
    if (mine_sim.debt) return 0;
    if (all) return mine_sim.cash;
    return (uint16_t)pit_surplus(mine_sim.cash,hours_field_pay);
}
#endif
