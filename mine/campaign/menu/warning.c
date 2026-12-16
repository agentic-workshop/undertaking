#include "warning.h"

#include <string.h>
#include "cash.h"

static uint16_t cash_after(uint8_t cost)
{
    return mine_sim.cash>=cost ? mine_sim.cash-cost : 0u;
}

static uint8_t borrow(uint8_t cost)
{
    return mine_sim.cash<cost ? cost-(uint8_t)mine_sim.cash : 0u;
}

uint8_t pit_warning_needed(uint8_t cost) MINE_BANKED
{
    return cost && cash_after(cost)<pit_expense()+borrow(cost);
}

static char *write_cash(char *text, const char *label, uint16_t value)
{
    char digits[5];
    uint8_t n=0u;
    while (*label) *text++=*label++;
    do {
        digits[n++]='0'+value%10u;
        value/=10u;
    } while (value);
    while (n) *text++=digits[--n];
    *text='\0';
    return text;
}

void pit_warning_line(char *text, uint8_t row, uint8_t cost) MINE_BANKED
{
    uint16_t after=cash_after(cost);
    uint8_t loan=borrow(cost);
    uint16_t expense=pit_expense()+loan;
    switch (row) {
    case 0:
        strcpy(text,"UNPAID CREWS CAN STOP WORK");
        break;
    case 1:
        text=write_cash(text,"PRICE $",cost);
        write_cash(text,"  CASH AFTER $",after);
        break;
    case 2:
        text=write_cash(text,"EXPENSE $",expense);
        write_cash(text,"  SHORT $",expense>after ? expense-after : 0u);
        break;
    case 3:
        strcpy(text,"CANCEL PURCHASE");
        break;
    case 4:
        if (loan) write_cash(text,"SPEND / BORROW $",loan);
        else strcpy(text,"SPEND ANYWAY");
        break;
    case 5:
        strcpy(text,"U/D CHOOSE  A OK  B BACK");
        break;
    }
}

void pit_order_cash_line(char *text, uint8_t cost, uint8_t flags) MINE_BANKED
{
    if (flags&PIT_ORDER_DENIED) {
        if (flags&PIT_ORDER_DRUM) strcpy(text,"ARRANGE A DRUM IN THE HOUSE");
        else {
            uint8_t missing=borrow(cost);
            if (flags&PIT_ORDER_CREDIT) {
                uint8_t credit=sim_credit_available();
                text=write_cash(text,"CREDIT LEFT $",credit);
                missing=missing>credit ? missing-credit : 0u;
            } else text=write_cash(text,"CASH $",mine_sim.cash);
            if (missing) write_cash(text,"  NEED $",missing);
        }
    } else {
        text=write_cash(text,"CASH $",mine_sim.cash);
        write_cash(text,"  AFTER $",cash_after(cost));
    }
}
