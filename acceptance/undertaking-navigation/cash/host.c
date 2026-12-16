#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "hours/fuel.h"
#include "hours/orders.h"
#include "menu/cash.h"

Album album;
extern uint8_t payroll_timer, wages_owed;

static void roster(uint8_t pit, uint8_t hands)
{
    hours_crew_init(pit, 0);
    HRS.crew[pit].hands = hands;
    if (!hands) HRS.crew[pit].assigned[0] = 0;
    if (pit == R.active) hours_crew_fetch(pit);
}

static void start(uint8_t hands, uint16_t cash)
{
    memset(&house, 0, sizeof house);
    sim_init(0x51a7);
    campaign_start(0x51a7);
    house.condition = WORKING;
    campaign_ready();
    campaign_open();
    R.site[HOME_PIT].timer = 100;
    roster(HOME_PIT, hands);
    mine_sim.cash = cash;
    R.cash = 100;
}

static void bands(void)
{
    const uint8_t hands[] = {0, 1, 7, 24};
    const uint8_t debts[] = {0, 17, 48};

    for (unsigned i = 0; i < sizeof hands; ++i) {
        start(hands[i], 0);
        for (unsigned j = 0; j < sizeof debts; ++j) {
            mine_sim.debt = debts[j];
            uint16_t expense = debts[j] + 4u * hands[i];
            assert(pit_expense() == expense);
            if (expense) assert(pit_band(expense - 1u, expense) == PIT_RED);
            for (uint8_t extra = 0; extra < 6; ++extra)
                assert(pit_band(expense + extra, expense) == PIT_AMBER);
            assert(pit_band(expense + 6u, expense) == PIT_YELLOW);
            assert(pit_band(UINT16_MAX, expense) == PIT_YELLOW);
        }
    }
    puts("PASS expense and colour thresholds for 0, 1, 7 and 24 hands with $0, $17 and $48 debt");
}

static void refused(uint8_t code, uint8_t arg, uint8_t result)
{
    Realm book = R;
    SimState sim = mine_sim;
    assert(campaign_act(code, arg) == result);
    assert(!memcmp(&R, &book, sizeof R));
    assert(!memcmp(&mine_sim, &sim, sizeof mine_sim));
}

static void transfers(void)
{
    const uint8_t hands[] = {0, 1, 7, 24};
    for (unsigned i = 0; i < sizeof hands; ++i) {
        uint16_t keep = 4u * hands[i] + 6u;
        start(hands[i], keep);
        assert(!pit_transfer(0) && pit_transfer(PIT_ALL) == keep);
        refused(ACT_WITHDRAW, HOME_PIT, NO_TRANSFER);
        ++mine_sim.cash;
        assert(pit_transfer(0) == 1);
        assert(campaign_act(ACT_WITHDRAW, HOME_PIT) == OKAY);
        assert(mine_sim.cash == keep && R.cash == 101 && HRS.quarter == 1);
        assert(campaign_act(ACT_WITHDRAW, PIT_ALL | HOME_PIT) == OKAY);
        assert(!mine_sim.cash && R.cash == 101u + keep && HRS.quarter == 2);
        refused(ACT_WITHDRAW, PIT_ALL | HOME_PIT, NO_TRANSFER);
    }

    start(1, 52);
    assert(pit_transfer(0) == 42 && pit_transfer(PIT_ALL) == 52);
    assert(campaign_act(ACT_WITHDRAW, HOME_PIT) == OKAY);
    assert(mine_sim.cash == 10 && R.cash == 142 && R.act_value == 42);
    mine_sim.debt = wages_owed = 1;
    assert(!pit_transfer(0) && !pit_transfer(PIT_ALL));
    refused(ACT_WITHDRAW, HOME_PIT, NO_TRANSFER);
    refused(ACT_WITHDRAW, PIT_ALL | HOME_PIT, NO_TRANSFER);

    start(1, 52);
    R.cash = UINT16_MAX - 41u;
    refused(ACT_WITHDRAW, HOME_PIT, FULL);
    --R.cash;
    assert(campaign_act(ACT_WITHDRAW, HOME_PIT) == OKAY);
    assert(R.cash == UINT16_MAX && mine_sim.cash == 10);
    refused(ACT_WITHDRAW, PIT_ALL | HOME_PIT, FULL);

    start(1, UINT16_MAX);
    R.cash = 0;
    assert(campaign_act(ACT_WITHDRAW, PIT_ALL | HOME_PIT) == OKAY);
    assert(R.cash == UINT16_MAX && R.receipts == UINT16_MAX && !mine_sim.cash);

    start(1, 52);
    campaign_archive();
    PIT(RED_PIT) = PIT(HOME_PIT);
    R.site[RED_PIT].owned = 1;
    roster(RED_PIT, 3);
    refused(ACT_WITHDRAW, PIT_ALL | RED_PIT, BAD_SITE);
    R.where = RED_PIT;
    R.home = R.posts[RED_PIT];
    assert(campaign_act(ACT_WITHDRAW, RED_PIT) == OKAY);
    assert(R.active == RED_PIT && hours_field_pay == 12);
    assert(mine_sim.cash == 18 && PIT(HOME_PIT).sim.cash == 52 && R.cash == 134);
    assert(campaign_act(ACT_WITHDRAW, PIT_ALL | RED_PIT) == OKAY);
    assert(!mine_sim.cash && PIT(HOME_PIT).sim.cash == 52 && R.cash == 152);
    puts("PASS signed spare and send-all orders, debt and empty-till refusals, exact House limit");
}

static void tunnel(void)
{
    const uint8_t x = SHAFT_X + 1u, y = WORLD_FIRST_LEVEL_Y;
    start(1, 1);
    assert(sim_build_price(x, y, B_TUNNEL) == 2);
    assert(sim_build_price(SHAFT_X + 2u, 8, B_TUNNEL) == 2);
    assert(sim_build_price(SHAFT_X + 3u, 16, B_TUNNEL) == 4);
    assert(sim_build_reason(x, y, B_TUNNEL) == P_FUNDS);
    assert(sim_build(x, y, B_TUNNEL) == P_FUNDS && mine_sim.cash == 1);
    assert(!world_is_gallery_pad(x, y) && !mine_sim.spent);
    mine_sim.debt = wages_owed = 1;
    assert(!sim_can_spend(2) && sim_build_reason(x, y, B_TUNNEL) == P_FUNDS);
    ++mine_sim.cash;
    assert(sim_investment_cash() == 2);
    assert(sim_can_spend(2) && sim_build_reason(x, y, B_TUNNEL) == P_OK);
    assert(sim_build(x, y, B_TUNNEL) == P_OK && world_is_gallery_pad(x, y));
    assert(!mine_sim.cash && mine_sim.spent == 2 && R.cash == 100);
    assert(mine_sim.debt == 1 && wages_owed == 1);
    puts("PASS actual $2 tunnel refuses at $1 and spends the last $2 once, leaving existing debt due");
}

static void house_funds(void)
{
    start(1, 0);
    R.cash = 23;
    refused(ACT_DEPOSIT, HOME_PIT, SHORT_CASH);
    R.cash = 24;
    assert(campaign_act(ACT_DEPOSIT, HOME_PIT) == OKAY);
    assert(!R.cash && R.expenses == 24 && R.act_cost == 24 && mine_sim.cash == 24);
    assert(!mine_sim.spent && HRS.quarter == 1);

    start(1, UINT16_MAX - 23u);
    refused(ACT_DEPOSIT, HOME_PIT, FULL);
    --mine_sim.cash;
    assert(campaign_act(ACT_DEPOSIT, HOME_PIT) == OKAY);
    assert(R.cash == 76 && mine_sim.cash == UINT16_MAX);

    start(1, 0);
    mine_sim.debt = wages_owed = 2;
    assert(campaign_act(ACT_DEPOSIT, HOME_PIT) == OKAY);
    assert(R.cash == 76 && mine_sim.cash == 24 && mine_sim.debt == 2 && wages_owed == 2);

    start(1, 0);
    HRS.crew[HOME_PIT].bunker = 0;
    hours_fuel_fetch(HOME_PIT);
    uint8_t bid = HH_FUEL_ARG(HOME_PIT, HH_FUEL_SMALL);
    assert(campaign_act(ACT_FUEL, bid) == OKAY);
    assert(R.act_value == HH_BID_LOT && R.act_cost == HH_BID_LOT * hours_fuel_price());
    assert(R.expenses == R.act_cost && R.cash + R.expenses == 100 && !mine_sim.cash);
    assert(hours_fuel_stock() == HH_BID_LOT);
    puts("PASS $24 House deposit (including exact balance limit) and House-funded coal at a $0 pit");
}

static void house_plan(void)
{
    start(3, 3);
    mine_sim.lift.hp = 0;
    HoursPlanQuote quote;
    uint8_t budget = hours_plan_cap(HP_THRIFT);
    hours_plan_quote(HOME_PIT, HP_THRIFT, budget, &quote);
    assert(quote.result == HPO_RESERVE);
    refused(ACT_LOCAL_BUILD, HOME_PIT, NOT_READY);
    ++mine_sim.cash;
    hours_plan_quote(HOME_PIT, HP_THRIFT, budget, &quote);
    assert(quote.result == HPO_PROGRESS && quote.work == HOURS_PLAN_REPAIR && quote.cost);
    R.cash = HOURS_PLAN_HOUSE_FLOOR + quote.cost - 1u;
    refused(ACT_LOCAL_BUILD, HOME_PIT, SHORT_CASH);
    ++R.cash;
    assert(campaign_act(ACT_LOCAL_BUILD, HOME_PIT) == OKAY);
    assert(mine_sim.lift.hp == mine_sim.lift.max_hp && mine_sim.cash == 4 && !mine_sim.spent);
    assert(R.cash == HOURS_PLAN_HOUSE_FLOOR && R.expenses == quote.cost && R.act_cost == quote.cost);
    puts("PASS House-funded lift plan checks away payroll and the House floor, then leaves the pit till alone");
}

static void field_payroll(void)
{
    start(0, 0);
    payroll_timer = 0;
    sim_tick_with_services(0, 0, 1);
    assert(!mine_sim.wages_paid && !mine_sim.debt && !mine_sim.labour_service);

    start(2, 2);
    assert(sim_credit_available() == 48);
    payroll_timer = 0;
    sim_tick_with_services(0, 0, 1);
    assert(mine_sim.wages_paid == 2 && mine_sim.debt == 6 && wages_owed == 6);
    assert(!mine_sim.cash && sim_credit_available() == 42 && mine_sim.labour_service);
    house.loan = GROWTH_NOTE;
    house.balance = 20;
    sim_record_sale(2, 1);
    assert(mine_sim.sold == 2 && mine_sim.revenue == 10 && house.paid == 2);
    assert(!mine_sim.debt && !wages_owed && mine_sim.wages_paid == 8 && mine_sim.cash == 2);

    start(12, 0);
    payroll_timer = 0;
    sim_tick_with_services(0, 0, 1);
    assert(mine_sim.debt == 48 && wages_owed == 48 && !sim_credit_available());
    payroll_timer = 0;
    sim_tick_with_services(0, 0, 1);
    assert(!mine_sim.labour_service && mine_sim.debt == 48 && wages_owed == 48);
    mine_sim.lift.hp = mine_sim.lift.max_hp - 4u;
    assert(sim_repair(SHAFT_X, WORLD_SURFACE_Y) == P_FUNDS);

    start(13, 3);
    payroll_timer = 0;
    sim_tick_with_services(0, 0, 1);
    assert(mine_sim.cash == 3 && !mine_sim.debt && !mine_sim.labour_service);
    ++mine_sim.cash;
    sim_tick_with_services(0, 0, 1);
    assert(!mine_sim.cash && mine_sim.debt == 48 && wages_owed == 48);
    assert(mine_sim.wages_paid == 4 && mine_sim.labour_service);

    start(1, UINT16_MAX - 5u);
    uint16_t opening = mine_sim.cash;
    sim_record_sale(3, 1);
    assert(mine_sim.revenue == 15 && mine_sim.sold == 3);
    assert((uint32_t)mine_sim.cash + R.site[HOME_PIT].remitted == (uint32_t)opening + 15u);
    puts("PASS field wages, exhausted credit, note and arrears settled by a live sale, near-limit sale");
}

static void off_site(void)
{
    R.where = CITY;
    R.home = R.posts[CITY];
}

static void automatic_sales(void)
{
    start(1, 52);
    /* Copy only the known drill layout and ore face. Each pit has its own
       staffed roster, coal, ledger, cash and active/archive representation. */
    HRS.crew[HOME_PIT].bunker = 2;
    hours_fuel_fetch(HOME_PIT);
    campaign_archive();
    PIT(RED_PIT) = PIT(HOME_PIT);
    R.site[RED_PIT].owned = 1;
    R.site[RED_PIT].timer = 100;
    roster(RED_PIT, 3);
    HRS.crew[RED_PIT].bunker = 2;
    PIT(RED_PIT).sim.cash = UINT16_MAX;
    off_site();

    assert(hours_field_pay == 4 && hours_crew_pay(HOME_PIT) == 2);
    assert(hours_crew_pay(RED_PIT) == 4);
    assert(!hours_coal(mine_sim.seed, WORLD_START_DRILL_X, WORLD_FIRST_LEVEL_Y));
    ++R.turn;
    campaign_industry();
    const uint16_t closing[] = {10, 18};
    const uint16_t opening[] = {52, UINT16_MAX};
    const uint8_t pay[] = {2, 4};
    for (uint8_t pit = HOME_PIT; pit <= RED_PIT; ++pit) {
        const Holding *h = &R.site[pit];
        const SimState *s = pit == R.active ? &mine_sim : &PIT(pit).sim;
        assert(h->units && h->gross && h->gross == s->revenue && h->due);
        assert(h->letter.till == closing[pit] && s->cash == closing[pit]);
        assert(h->cost == pay[pit] && s->wages_paid == pay[pit] && !s->debt);
        assert((uint32_t)opening[pit] + h->gross ==
               (uint32_t)s->cash + pay[pit] + h->bag + h->remitted);
    }
    uint16_t home_letter = R.site[HOME_PIT].bag;
    assert(R.cash == 100 && home_letter > 0);
    campaign_deliver(HOME_PIT);
    assert(R.cash == 100u + home_letter && R.receipts == home_letter);
    assert(!R.site[HOME_PIT].due && !R.site[HOME_PIT].bag);
    campaign_deliver(HOME_PIT);
    assert(R.cash == 100u + home_letter && R.receipts == home_letter);

    start(7, 8);
    HRS.crew[HOME_PIT].bunker = 2;
    off_site();
    campaign_industry();
    assert(mine_sim.sold && mine_sim.cash == mine_sim.revenue);
    assert(mine_sim.cash < 34 && !R.site[HOME_PIT].bag);
    assert(mine_sim.wages_paid == 8 && !mine_sim.debt);

    start(1, 65500);
    HRS.crew[HOME_PIT].bunker = 2;
    off_site();
    Holding *h = &R.site[HOME_PIT];
    h->due = 4;
    h->remitted = UINT16_MAX - 5u;
    campaign_industry();
    assert(h->gross && h->due == 3 && h->remitted == UINT16_MAX);
    assert(mine_sim.cash == 65500u - 2u + h->gross - 5u && R.cash == 100);
    puts("PASS away sales leave $10/$18 for distinct pits, including a $65,535 starting till");
    puts("PASS below-reserve and nearly full envelope cases conserve proceeds; a letter delivers once");
}

static void away_strike(void)
{
    start(0, 52);
    off_site();
    campaign_industry();
    assert(mine_sim.cash == 52 && !mine_sim.wages_paid && !mine_sim.sold);
    assert(!R.site[HOME_PIT].bag && !R.site[HOME_PIT].fault);

    start(3, 2);
    HRS.crew[HOME_PIT].bunker = 2;
    off_site();
    campaign_industry();
    assert(!mine_sim.cash && mine_sim.wages_paid == 2 && !mine_sim.sold);
    assert(mine_sim.debt == 2 && wages_owed == 2 && R.site[HOME_PIT].fault == STRIKE);
    assert(R.site[HOME_PIT].letter.incident == EV_ESCALATE);
    campaign_industry();
    assert(mine_sim.debt == 2 && wages_owed == 2 && mine_sim.wages_paid == 2);
    assert(!mine_sim.sold && !R.site[HOME_PIT].bag);
    R.where = HOME_PIT;
    R.home = R.posts[HOME_PIT];
    R.cash = 25;
    refused(ACT_RELIEVE, HOME_PIT, SHORT_CASH);
    ++R.cash;
    assert(campaign_act(ACT_RELIEVE, HOME_PIT) == OKAY);
    assert(!R.cash && R.expenses == 26 && R.act_cost == 26 && mine_sim.cash == 24);
    assert(!mine_sim.debt && !wages_owed && mine_sim.wages_paid == 4);
    assert(!R.site[HOME_PIT].fault && !mine_sim.sold);
    puts("PASS no-staff away shift and partial-pay strike, stopped payroll, $2 arrears plus $24 relief");
}

int main(void)
{
    bands();
    transfers();
    tunnel();
    house_funds();
    house_plan();
    field_payroll();
    automatic_sales();
    away_strike();
    return 0;
}
