/* Host exercises of the real mine and House model. The native replay
 * checks input, layout, art and the same transactions on the cartridge. */
#include <assert.h>
#include <stdio.h>
#include "house.h"
#include "game.h"
#include "sim_internal.h"
#include "ui.h"

static void press(uint8_t pad, uint8_t page)
{
    house_act(pad);
    assert(house.page == page);
    assert(page == H_TOWN || house.cursor < house_choices());
}

static void start(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    assert(house.page == H_DEED && !house.away && !house.loan);
    assert(!house.foreman && !house.inspected && !house.drum && !house.balance);
    assert(house.book.till == SIM_START_CASH && house.book.lift == 20);
}

static void leave(void)
{
    press(UI_A,H_TOWN);
    assert(house.away && house.site == DEPOT && !house.steps);
    assert(house.book.till == mine_sim.cash);
}

static void navigate(uint8_t site)
{
    const uint8_t east = (site ^ house.ward) & 1u;
    press(east ? UI_RIGHT : UI_LEFT,H_TOWN);
    press(site >= DEPOT ? UI_DOWN : UI_UP,H_TOWN);
    assert(house.site == site);
}

static void wait_for_news(void)
{
    uint16_t departure = mine_sim.tick;
    uint16_t purse = mine_sim.cash;
    for (uint8_t i=1; i<=3u+house.delay; ++i) {
        house_tick();
        assert(mine_sim.tick == (uint16_t)(departure+i));
        if (i<3u) assert(mine_sim.lift.hp && house.condition==ON_THE_ROAD);
        else {
            assert(!mine_sim.lift.hp && house.drum==52);
            if (i<3u+house.delay) {
                assert(house.page==H_TOWN && house.condition==CABLE_SNAPPED);
                assert(house.book.lift && house.book.till==purse);
            }
        }
    }
    assert(house.page == H_DISPATCH && house.condition == NEWS_RECEIVED);
    assert((uint16_t)(house.report-house.incident)==house.delay);
    assert(!house.book.lift && house.book.till==mine_sim.cash);
    assert(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)==64);
    assert(!sim_repair_uses_credit(SHAFT_X,WORLD_SURFACE_Y));
    assert(sim_build_price(SHAFT_X,WORLD_SURFACE_Y,B_ARMOURED_LIFT)==74);
    house_tick();
    assert(house.report==mine_sim.tick);
    press(UI_A,H_TOWN);
}

static void bargain(uint8_t offer)
{
    uint8_t site = offer==TITHES ? WELL : offer==CLUB_NOTE ? CLUB : BANK;
    uint8_t room = site==BANK ? H_TELLER : site==CLUB ? H_BROKER : H_SHRINE;
    uint8_t choice = offer==GROWTH_NOTE;
    uint16_t till = mine_sim.cash, tick = mine_sim.tick, spent = mine_sim.spent;
    assert(sim_repair_reason(SHAFT_X,WORLD_SURFACE_Y)==P_FUNDS);
    navigate(site);
    press(UI_A,room);
    if (choice) press(UI_DOWN,room);
    press(UI_A,H_OFFER);
    assert(house.offer==offer);
    press(UI_B,room);
    assert(house.cursor==choice);
    press(UI_A,H_OFFER);
    press(UI_DOWN,H_OFFER);
    press(UI_A,room);
    assert(house.cursor==choice && !house.loan && !house.balance);
    assert(mine_sim.tick==tick && mine_sim.cash==till && mine_sim.spent==spent);
    assert(house.drum==52);
    press(UI_A,H_OFFER);
    press(UI_A,H_SIGNED);
    assert(house.loan==offer && house.balance==house_due(offer));
    assert(mine_sim.cash==till+house_principal(offer)-52 && mine_sim.spent==spent+52);
    assert(!house.drum && !mine_sim.lift.hp);
    assert(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)==12);
    assert(!house.paid && !house.sales);
    /* A second source cannot be signed by leaving the receipt open. */
    press(UI_DOWN,H_SIGNED);
    press(UI_A,H_TOWN);
    navigate(site==WELL ? BANK : WELL);
    press(UI_A,H_ENCOUNTER);
    press(UI_B,H_TOWN);
    press(UI_B,H_TOWN);
    assert(house.site==DEPOT);
    press(UI_A,H_RETURN);
    press(UI_A,H_FIELD);
    assert(house.loan==offer && !house.away && mine_sim.tick==tick);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(mine_sim.cash==till+house_principal(offer)-64 && mine_sim.spent==spent+64);
    assert(house.condition==WORKING && mine_sim.lift.hp==mine_sim.lift.max_hp);
}

static void take_note(uint16_t seed, uint8_t loan)
{
    start(seed);
    leave();
    wait_for_news();
    bargain(loan);
}

static void check_seed_range(void)
{
    uint16_t routes[4][3] = {{0}};
    uint32_t samples[8] = {0};
    for (uint32_t i=0; i<=65535u; ++i) {
        mine_sim.seed=(uint16_t)i;
        house_reset();
        assert(house.ward<4 && house.market<3 && house.delay>=9 && house.delay<=16);
        ++routes[house.ward][house.market];
        ++samples[house.delay-9u];
        for (uint8_t n=REPAIR_NOTE;n<=TITHES;++n) {
            assert(house_principal(n)>=64);
            if (n!=TITHES) assert(house_due(n)>house_principal(n));
        }
    }
    for (uint8_t j=0;j<8;++j) assert(samples[j]==8192u);
    for (uint8_t w=0;w<4;++w)
        for (uint8_t m=0;m<3;++m) assert(routes[w][m]>=5000u);
    puts("PASS 65536 House parameter sets, 4 town variants, 3 credit markets, 8 rider times");
}

static void check_live_freight(void)
{
    for (uint16_t i=0;i<256;++i) {
        uint16_t seed=(uint16_t)(MINE_DEFAULT_SEED+40503u*i);
        uint8_t note=1u+(i%4u);
        take_note(seed,note);
        uint16_t remaining=house.balance;
        /* No synthetic sales. The lift, crane and truck have to move. */
        for (uint16_t t=0;t<256u && !house.sales;++t) sim_tick();
        assert(mine_sim.sold && mine_sim.revenue && house.paid);
        assert(house.sales==1u && house.balance<remaining);
        if (note==TITHES) assert(house.paid==mine_sim.revenue && house.balance==2u);
        else assert(house.paid==mine_sim.revenue/(note==CLUB_NOTE ? 2u : 4u));
        assert((uint32_t)mine_sim.cash+mine_sim.spent+mine_sim.wages_paid+
               mine_sim.fuel_paid+house.paid==SIM_START_CASH+mine_sim.revenue+house_principal(note));
    }
    puts("PASS 256 full opening journeys, first deductions for all four sources from real freight");
}

static void open_backup(void)
{
    const uint8_t x=SHAFT_X+1u, d=WORLD_BACKUP_DRILL_X, y=WORLD_FIRST_LEVEL_Y;
    uint16_t before=mine_sim.spent;
    assert(sim_build(x,y,B_TUNNEL)==P_OK);
    assert(sim_build(d,y,B_TUNNEL)==P_OK);
    assert(sim_build(x,y,B_LAMP)==P_OK);
    assert(sim_build(x,y,B_RAIL)==P_OK);
    assert(sim_build(d,y,B_DRILL)==P_OK);
    assert(mine_sim.spent==before+23u);
}

/* Compare like-for-like shifts. In one policy leave the works alone. In
 * the other, fit a second drill as soon as the reserve allows it. No early
 * redemptions, off-site incidents or fabricated sales in these projections. */
static void check_balance(void)
{
    static const char *const source[]={"","repair","growth","club","well"};
    enum { RUNS=256, TICKS=500 };
    puts("BALANCE contract,second_drill,seeds,ticks,mean_ore_sold,mean_till,mean_collected,mean_cash_due,settled,penalties");
    for (uint8_t n=REPAIR_NOTE;n<=TITHES;++n) {
        for (uint8_t expand=0;expand<=1;++expand) {
            uint32_t sold=0, cash=0, paid=0, due=0;
            unsigned settled=0, penalties=0;
            for (unsigned i=0;i<RUNS;++i) {
                take_note((uint16_t)(MINE_DEFAULT_SEED+40503u*i),n);
                uint8_t built=0;
                for (unsigned t=0;t<TICKS;++t) {
                    if (expand && !built && sim_can_spend(23)) {
                        open_backup();
                        built=1;
                    }
                    sim_tick();
                }
                assert(expand==built && mine_sim.lift.hp && mine_sim.sold);
                if (n==TITHES) assert(house.sales==3u && !house.balance);
                else assert(house.paid+house.balance==
                            house_due(n)+(house.inspected==AUDIT_CALLED ? 40u : 0u));
                assert(sim_can_spend(house.balance));
                assert((uint32_t)mine_sim.cash+mine_sim.spent+mine_sim.wages_paid+
                       mine_sim.fuel_paid+house.paid==SIM_START_CASH+mine_sim.revenue+house_principal(n));
                sold+=mine_sim.sold;
                cash+=mine_sim.cash;
                paid+=house.paid;
                due+=house.balance;
                settled+=house.balance==0;
                penalties+=house.inspected==AUDIT_CALLED;
            }
            assert(penalties==(n==GROWTH_NOTE && !expand ? RUNS/2 : 0));
            printf("BALANCE %s,%u,%d,%d,%.2f,%.2f,%.2f,%.2f,%u,%u\n",
                   source[n],(unsigned)expand,RUNS,TICKS,sold/(double)RUNS,cash/(double)RUNS,
                   paid/(double)RUNS,due/(double)RUNS,settled,penalties);
        }
    }
    puts("PASS 2048 matched projections, all claims settled or affordable above the reserve");
}

static void check_finance(void)
{
    for (uint8_t loan=1;loan<=TITHES;loan++) {
        take_note(MINE_DEFAULT_SEED,loan);
        uint16_t due=house.balance;
        uint16_t start_cash=mine_sim.cash;
        sim_record_sale(0,3);
        assert(house.sales==0 && !house.paid);
        for (uint8_t i=0;i<16;i++) sim_record_sale(8,3);
        /* Three rich loads are worth $288, beyond a one-byte receipt. */
        if (loan==TITHES) { due=288; assert(house.sales==3); }
        if (loan==GROWTH_NOTE) { due+=40; assert(house.inspected==AUDIT_CALLED); }
        assert(!house.balance && house.paid==due);
        assert(mine_sim.cash==start_cash+(16u*96u)-due);
    }
    take_note(0x51a6,GROWTH_NOTE);
    sim_record_sale(4,1);
    sim_record_sale(4,1);
    assert(!house.inspected && house.paid==10 && house.balance==78);
    take_note(MINE_DEFAULT_SEED,GROWTH_NOTE);
    open_backup();
    for (uint16_t i=0;i<512u && house.sales<2u;++i) sim_tick();
    assert(house.inspected==AUDIT_CLEAR && house.balance+house.paid==88u);
    puts("PASS escrow, cancellation, no duplicate lien, final payment, tithe, inspected and unchecked declarations");
}

static void check_letter(void)
{
    start(MINE_DEFAULT_SEED);
    leave();
    for (uint8_t i=0;i<3u;++i) house_tick();
    uint16_t known=mine_sim.cash;
    /* An outbound truck pays after the messenger sets out. The player
     * should only discover its sale on arriving at the pit. */
    sim_record_sale(4u,1u);
    for (uint8_t i=0;i<house.delay;++i) house_tick();
    assert(house.page==H_DISPATCH && house.book.till==known && mine_sim.cash==known+20);
    press(UI_A,H_TOWN);
    navigate(BANK);
    press(UI_A,H_TELLER); press(UI_A,H_OFFER); press(UI_A,H_SIGNED);
    assert(house.book.till==known+12 && mine_sim.cash==known+32);
    press(UI_A,H_FIELD);
    house_enter();
    assert(house.book.till==known+32);
    puts("PASS in-transit sales stay unknown, including during signature");
}

static void check_early_return(void)
{
    start(MINE_DEFAULT_SEED);
    press(UI_B,H_FIELD);
    house_enter();
    leave();
    house_tick();
    press(UI_A,H_RETURN);
    press(UI_A,H_FIELD);
    assert(house.condition==ON_THE_ROAD && !house.away && mine_sim.lift.hp);
    house_enter(); leave();
    for (uint8_t i=0;i<4;++i) house_tick();
    press(UI_A,H_RETURN);
    press(UI_A,H_AT_MINE);
    assert(house.condition==NEWS_RECEIVED && !house.away && house.report==mine_sim.tick);
    press(UI_B,H_FIELD);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_FUNDS);
    assert(!mine_sim.debt && !mine_sim.spent);
    house_enter(); leave();
    for (uint8_t i=0;i<24;++i) house_tick();
    assert(house.page==H_TOWN);
    bargain(REPAIR_NOTE);

    start(MINE_DEFAULT_SEED);
    mine_sim.tick=65531u;
    mine_sim.cash=100;
    leave(); wait_for_news();
    press(UI_A,H_RETURN); press(UI_A,H_FIELD);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(house.condition==WORKING && !house.loan && !house.drum && mine_sim.spent==64);
    puts("PASS fast returns, no duplicate dispatch, clock rollover, self-finance");
}

static void check_payoff(void)
{
    for (uint8_t n=1;n<=TITHES;++n) {
        take_note(MINE_DEFAULT_SEED,n);
        house_enter();
        if (n==TITHES) {
            assert(!house_has_note());
            press(UI_UP,H_BOOK);
            press(UI_A,H_FIELD);
            assert(house.balance==3u);
            continue;
        }
        assert(house_has_note());
        press(UI_UP,H_BOOK); press(UI_A,H_PAYOFF);
        assert(house_choices()==1u);
        press(UI_A,H_BOOK);
        assert(house.balance==house_due(n));
        press(UI_B,H_FIELD);
        for (uint16_t i=0;i<512u && !sim_can_spend(house.balance);++i) sim_tick();
        uint16_t cash=mine_sim.cash, balance=house.balance;
        assert(balance && sim_can_spend(balance));
        house_enter();
        press(UI_UP,H_BOOK);
        press(UI_A,H_PAYOFF);
        press(UI_DOWN,H_PAYOFF);
        press(UI_A,H_BOOK);
        assert(house.balance==balance && mine_sim.cash==cash);
        press(UI_A,H_PAYOFF);
        press(UI_A,H_BOOK);
        assert(!house.balance && !house_has_note() && mine_sim.cash==cash-balance);
        assert(house.paid==house_due(n)+(n==GROWTH_NOTE?40:0));
        assert(mine_sim.cash>=SIM_CASH_RESERVE && mine_sim.spent==64);
        press(UI_B,H_FIELD);
        sim_record_sale(4u,1u);
        assert(mine_sim.cash==cash-balance+20u);
    }
    puts("PASS shortfall, cancelled redemption, full payoff and no cash substitution at the well");
}

static void check_delegation(uint16_t seed, uint8_t appoint)
{
    take_note(seed,REPAIR_NOTE);
    house_enter();
    assert(house_choices()==3u && house.page==H_BOOK);
    uint16_t till=mine_sim.cash;
    press(UI_DOWN,H_BOOK); press(UI_A,H_FOREMAN); press(UI_B,H_BOOK);
    assert(!house.foreman && till==mine_sim.cash);
    if (appoint) {
        press(UI_A,H_FOREMAN); press(UI_A,H_BOOK);
        assert(house.foreman && till==mine_sim.cash+8u && house_choices()==2u);
    } else press(UI_UP,H_BOOK);
    leave();
    uint8_t delay=house.delay;
    uint16_t snapshot=house.book.till;
    uint8_t balance=house.book.balance;
    for (uint8_t i=0;i<5u+delay-1u;++i) house_tick();
    assert(house.page==H_TOWN && house.book.till==snapshot && house.book.belt==QUIET);
    assert(house.book.balance==balance && !house.book.paid);
    const SimMachine *m=sim_machine_at(WORLD_START_BOILER_X,WORLD_SURFACE_Y);
    if (appoint && !(seed & 8u)) {
        assert(house.belt==BELT_HANDLED && m->hp==m->max_hp && mine_sim.spent==77);
        for (uint8_t i=0;i<160u;++i) house_tick();
        assert(house.page==H_TOWN && house.paid && !house.book.paid);
        assert(house.book.balance==balance && house.book.till==snapshot);
    } else {
        assert(house.belt==LOOSE_BELT && m->hp<m->max_hp);
        house_tick();
        assert(house.page==H_FOLLOWUP && house.belt==BELT_REPORTED);
        press(UI_B,H_TOWN);
    }
    press(UI_A,H_RETURN); press(UI_A,H_FIELD);
    if (house.belt==BELT_REPORTED) assert(sim_repair(m->x,m->y)==P_OK);
    house_enter();
    assert(house.book.till==mine_sim.cash && house.book.paid==house.paid);
    assert(house.book.belt==BELT_REPAIRED || house.book.belt==BELT_HANDLED);
}

int main(void)
{
    check_seed_range();
    check_live_freight();
    check_balance();
    check_finance();
    check_letter();
    check_early_return();
    check_payoff();
    check_delegation(MINE_DEFAULT_SEED,1);
    check_delegation(MINE_DEFAULT_SEED,0);
    check_delegation(MINE_DEFAULT_SEED ^ 8u,1);
    puts("PASS authority limit, escalation, dated ledger and repair receipt");
    return 0;
}
