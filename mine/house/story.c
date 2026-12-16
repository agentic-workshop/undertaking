#include <string.h>
#include "house.h"
#include "sim_internal.h"
#include "ui.h"
#ifdef MINE_CAMPAIGN
#include "campaign.h"
#include "tutorial.h"
#ifdef MINE_HOURS
#include "menu/arrival.h"
#endif
#endif

#ifdef MINE_BANKED_ROM
#ifdef MINE_CAMPAIGN
__at (0xdc10) House house;
#else
__at (0xda10) House house;
#endif
#else
House house;
#endif
typedef char HouseRecordFits[sizeof(House) <= 0x30u ? 1 : -1];

/* The prototype has one outstanding agreement. The last contract is counted
 * in shipments, so the price of the promise moves with the ore market. */
uint8_t house_principal(uint8_t loan) MINE_BANKED
{
    static const uint8_t advances[] = {0, 64, 80, 88, 80};
    return advances[loan];
}

uint8_t house_due(uint8_t loan) MINE_BANKED
{
    /* There is always credit. A tight exchange makes the club relatively
     * cheaper, an easy one lets the club charge for its discretion. */
    static const uint8_t totals[3][5] = {
        {0, 76, 88, 128, H_TITHE_LOADS},
        {0, 72, 84, 136, H_TITHE_LOADS},
        {0, 84, 96, 112, H_TITHE_LOADS},
    };
    return totals[house.market][loan];
}

static uint8_t drills(void)
{
    uint8_t n = 0;
    for (uint8_t i=0; i<mine_sim.machine_count; ++i) {
        uint8_t kind = mine_sim.machines[i].kind;
        if (kind == B_DRILL || kind == B_HEAVY_DRILL) ++n;
    }
    return n;
}

static void go(uint8_t page)
{
    house.page = page;
    house.cursor = 0;
}

/* The station's copy cannot learn of sales, fees or shutdowns taking
 * place after a rider left. Never read the live till from a town page. */
static void copy_ledger(HouseReport *report)
{
    report->till = mine_sim.cash;
    report->paid = house.paid;
    report->balance = house.balance;
    report->audit = house.inspected;
    report->lift = mine_sim.lift.hp;
    report->belt = house.belt;
}

void house_reset(void) MINE_BANKED
{
    memset(&house, 0, sizeof house);
    house.delay = 9u + ((mine_sim.seed >> 2) & 7u);
    house.ward = (mine_sim.seed >> 9) & 3u;
    house.market = ((mine_sim.seed >> 5) + 1u) % 3u;
    copy_ledger(&house.book);
    go(H_DEED);
#ifdef MINE_CAMPAIGN
#ifdef MINE_BANKED_ROM
    guide_open = 0;
#endif
    campaign_reset();
#endif
}

void house_enter(void) MINE_BANKED
{
#ifdef MINE_CAMPAIGN
    if (house.condition == WORKING) {
        campaign_open();
        go(H_CAMPAIGN);
        return;
    }
#endif
    if (house.belt == BELT_REPORTED) {
        const SimMachine *boiler = sim_machine_at(WORLD_START_BOILER_X, WORLD_SURFACE_Y);
        if (boiler && boiler->hp == boiler->max_hp) house.belt = BELT_REPAIRED;
    }
    copy_ledger(&house.book);
    go(house.condition == FIRST_TRIP ? H_DEED : H_BOOK);
}

static void depart(void)
{
    if (house.condition == FIRST_TRIP) house.condition = ON_THE_ROAD;
    house.away = 1;
    copy_ledger(&house.book);
    house.steps = 0;
    house.site = DEPOT;
    go(H_TOWN);
}

static void arrive(void)
{
    house.away = 0;
    /* A fast return can beat the messenger. The player sees the damage
     * in person and there is no duplicate notice on the following visit. */
    if (house.condition == CABLE_SNAPPED) {
        house.report = mine_sim.tick;
        house.condition = NEWS_RECEIVED;
#ifdef MINE_CAMPAIGN
        house.book = house.in_transit;
#endif
        go(H_AT_MINE);
    } else {
        if (house.belt == LOOSE_BELT) house.belt = BELT_REPORTED;
        go(H_FIELD);
    }
}

static uint16_t advance_till(uint16_t till, uint8_t amount)
{
    return till > 65535u - amount ? 65535u : till + amount;
}

static void sign(void)
{
    if (house.condition != NEWS_RECEIVED || house.loan || !house.offer) return;
    house.loan = house.offer;
    house.initial_drills = drills();
    house.balance = house_due(house.loan);
    /* The supplier is paid directly. Only the uncommitted portion can be
     * spent elsewhere, and fitting the part is still a real repair order. */
    uint8_t net = house_principal(house.loan) - house.drum;
    mine_sim.cash = advance_till(mine_sim.cash, net);
    mine_sim.spent += house.drum;
    house.drum = 0;
    house.book.till = advance_till(house.book.till, net);
    house.book.balance = house.balance;
    go(H_SIGNED);
}

void house_repaired(void) MINE_BANKED
{
    if (house.condition == NEWS_RECEIVED) {
        house.drum = 0;
        house.condition = WORKING;
#ifdef MINE_CAMPAIGN
        campaign_ready();
#ifdef MINE_BANKED_ROM
        if (guide_open) go(H_TUTOR);
#endif
#endif
    }
}

static uint8_t collect(uint8_t gross, uint8_t installed, uint16_t seed)
{
    if (!house.balance || !gross) return 0;
    uint8_t amount = gross;
    ++house.sales;
    if (house.loan == TITHES) {
        --house.balance;
    } else {
        if (house.loan == GROWTH_NOTE && house.sales == 2u && (seed & 1u)) {
            /* Only a site inspection reveals that the funded drill is absent.
             * No roll is made against the player's ability to persuade. */
            if (installed <= house.initial_drills) {
                house.inspected = AUDIT_CALLED;
                house.balance += 40u;
            } else {
                house.inspected = AUDIT_CLEAR;
            }
        }
        amount >>= house.loan == CLUB_NOTE ? 1 : 2;
        if (!amount) amount = 1;
        if (amount > house.balance) amount = house.balance;
        house.balance -= amount;
    }
    house.paid += amount;
    return amount;
}

void house_collect(uint8_t gross) MINE_BANKED
{
#ifdef MINE_CAMPAIGN
    if (!gross) return;
    if (house.condition == WORKING && !campaign_sale(gross)) return;
#endif
    if (house.balance) mine_sim.cash -= collect(gross, drills(), mine_sim.seed);
}

#ifdef MINE_CAMPAIGN
uint8_t campaign_share(uint8_t gross, uint8_t installed) MINE_BANKED
{
    return collect(gross, installed, R.seed);
}
#endif

/* One smaller, seeded incident gives the appointment a real consequence.
 * A steward can settle routine work, never borrow against the House. */
static void belt_slips(void)
{
    for (uint8_t i=0; i<mine_sim.machine_count; ++i) {
        SimMachine *m = &mine_sim.machines[i];
        if (m->x != WORLD_START_BOILER_X || m->y != WORLD_SURFACE_Y || m->kind != B_BOILER) continue;
        uint8_t damage = (mine_sim.seed & 8u) ? 10u : 6u;
        m->hp = m->hp > damage ? m->hp - damage : 0;
        uint8_t bill = sim_repair_cost(m->x, m->y);
        if (house.foreman && bill <= H_REPAIR_LIMIT && sim_can_spend(bill) &&
            sim_repair(m->x, m->y) == P_OK) {
            house.belt = BELT_HANDLED;
        } else {
            house.belt = LOOSE_BELT;
            house.belt_sent = mine_sim.tick;
            copy_ledger(&house.in_transit);
        }
        return;
    }
}

#ifdef MINE_CAMPAIGN
/* An emergency quote on the pit's means at the accident. Keep one quote
 * even if the player changes the till while deciding. The starter shaft
 * has spent $2 on coal and cannot have sold anything by T32. Its $24
 * reserve gives $22..42 left. The works takes half the excess over $22
 * on top of a $42 base. The smallest note still covers drum and labour. */
uint8_t house_drum_bill(void) MINE_BANKED
{
    uint16_t till = house.in_transit.till;
    if (till <= 22u) return 42u;
    if (till >= 42u) return H_DRUM;
    return 42u + ((uint8_t)(till - 22u) >> 1);
}

void house_first_shift(void) MINE_BANKED
{
    /* Stand the crew down. A stranded cart must never consume the
     * fitting money, pay freight or keep the drill and threats alive.
     * The rider alone still measures the distance to town. */
    if (house.condition >= CABLE_SNAPPED) {
        if (house.condition == CABLE_SNAPPED) ++mine_sim.tick;
        return;
    }
    sim_tick_with_utilities(1, 1);
    if (mine_sim.tick < H_FIRST_BREAK) return;
    house.incident = mine_sim.tick;
    mine_sim.lift.hp = 0;
    mine_sim.crew = mine_sim.power = mine_sim.demand = mine_sim.powered = 0;
    for (uint8_t i = 0; i < mine_sim.machine_count; ++i) {
        SimMachine *m = &mine_sim.machines[i];
        m->powered = 0;
        if (m->kind == B_DRILL || m->kind == B_HEAVY_DRILL)
            m->phase = MINE_DRILL_BLOCKED;
    }
    copy_ledger(&house.in_transit);
    house.drum = house_drum_bill();
    house.condition = CABLE_SNAPPED;
    if (!house.away) arrive();
}
#endif

void house_tick(void) MINE_BANKED
{
    if (house.page != H_TOWN) return;
    sim_tick();
    ++house.steps;
#ifndef MINE_CAMPAIGN
    if (house.condition == ON_THE_ROAD && house.steps == 3u) {
        house.incident = mine_sim.tick;
        mine_sim.lift.hp = 0;
        house.drum = H_DRUM;
        house.condition = CABLE_SNAPPED;
        copy_ledger(&house.in_transit);
    } else
#endif
    if (house.condition == CABLE_SNAPPED &&
        (uint16_t)(mine_sim.tick - house.incident) >= house.delay) {
        house.report = mine_sim.tick;
        house.condition = NEWS_RECEIVED;
        house.book = house.in_transit;
        go(H_DISPATCH);
    } else if (house.condition == WORKING) {
        if (house.belt == QUIET && house.steps == 5u) belt_slips();
        if (house.belt == LOOSE_BELT && (uint16_t)(mine_sim.tick-house.belt_sent) >= house.delay) {
            house.belt = BELT_REPORTED;
            house.book = house.in_transit;
            house.book.belt = BELT_REPORTED;
            go(H_FOLLOWUP);
        }
    }
}

static uint8_t can_appoint(void)
{
    return !house.away && house.condition == WORKING && !house.foreman;
}

uint8_t house_has_note(void) MINE_BANKED
{
    return !house.away && house.condition == WORKING && house.balance && house.loan != TITHES;
}

uint8_t house_choices(void) MINE_BANKED
{
    switch (house.page) {
    case H_TOWN: return 0;
    case H_DISPATCH: case H_ENCOUNTER: case H_FOLLOWUP: return 1;
    case H_BOOK: return can_appoint() ? 3 : 2;
    case H_FOREMAN: return sim_can_spend(H_FEE) ? 2 : 1;
    case H_PAYOFF: return sim_can_spend(house.balance) ? 2 : 1;
    default: return 2;
    }
}

static void visit(void)
{
    static const uint8_t pages[] = {H_TELLER,H_BROKER,H_RETURN,H_SHRINE};
    if (house.site != DEPOT && (house.condition != NEWS_RECEIVED || house.loan))
        go(H_ENCOUNTER);
    else go(pages[house.site]);
}

static void recommend(uint8_t loan)
{
    house.return_page = house.page;
    house.offer = loan;
    go(H_OFFER);
}

static void cancel(void)
{
    switch (house.page) {
    case H_OFFER:
        go(house.return_page);
        if (house.offer == GROWTH_NOTE) house.cursor = 1;
        break;
    case H_FOREMAN: go(H_BOOK); house.cursor = 1; break;
    case H_PAYOFF: go(H_BOOK); house.cursor = can_appoint() ? 2 : 1; break;
    default: go(house.away ? H_TOWN : H_FIELD); break;
    }
}

static void select_row(void)
{
    uint8_t row = house.cursor;
    switch (house.page) {
    case H_DEED:
    case H_AT_MINE:
        if (!row) depart(); else go(H_FIELD);
        break;
    case H_TELLER: recommend(row ? GROWTH_NOTE : REPAIR_NOTE); break;
    case H_BROKER:
    case H_SHRINE:
        if (!row) recommend(house.page == H_BROKER ? CLUB_NOTE : TITHES);
        else cancel();
        break;
    case H_OFFER:
        if (row) cancel(); else sign();
        break;
    case H_SIGNED:
    case H_RETURN:
        if (!row) arrive(); else go(H_TOWN);
        break;
    case H_BOOK:
        if (!row) {
            if (house.away) go(H_RETURN); else depart();
        } else if (row == 1u && can_appoint()) go(H_FOREMAN);
        else if (house_has_note()) go(H_PAYOFF);
        else cancel();
        break;
    case H_PAYOFF:
        if (!row && house_has_note() && sim_can_spend(house.balance)) {
            /* A cash redemption and a deduction from sales use the same
             * account. Neither is an equipment order or a second expense. */
            mine_sim.cash -= house.balance;
            house.paid += house.balance;
            house.balance = 0;
            copy_ledger(&house.book);
            go(H_BOOK);
        } else cancel();
        break;
    case H_FOREMAN:
        if (!row && sim_can_spend(H_FEE)) {
            sim_spend(H_FEE);
            house.foreman = 1;
            copy_ledger(&house.book);
        }
        go(H_BOOK);
        break;
    default: cancel(); break;
    }
}

void house_act(uint8_t pressed) MINE_BANKED
{
    if (house.page == H_TOWN) {
#ifdef MINE_HOURS
        if (pressed & UI_B) house.site = DEPOT;
        else if (pressed & UI_A) visit();
        else house.site = hours_opening_city_move(house.site,pressed);
#else
        if (pressed & UI_SELECT) go(H_BOOK);
        else if (pressed & UI_B) house.site = DEPOT;
        else if (pressed & UI_A) visit();
        else {
            uint8_t side = house.ward & 1u;
            if (pressed & UI_RIGHT) house.site = (house.site | 1u) ^ side;
            if (pressed & UI_LEFT) house.site = (house.site & 2u) ^ side;
            if (pressed & UI_UP) house.site &= 1u;
            if (pressed & UI_DOWN) house.site |= 2u;
        }
#endif
    } else if (pressed & UI_B || (house.page == H_BOOK && pressed & UI_SELECT)) cancel();
    else if (pressed & UI_A) select_row();
    else if (pressed & (UI_UP|UI_DOWN)) {
        uint8_t n = house_choices();
#ifdef MINE_HOURS
        if (pressed & UI_UP) {
            if (house.cursor) --house.cursor;
        } else if (house.cursor+1u < n) ++house.cursor;
#else
        if (pressed & UI_UP) house.cursor = house.cursor ? house.cursor-1u : n-1u;
        else house.cursor = house.cursor+1u == n ? 0u : house.cursor+1u;
#endif
    }
}
