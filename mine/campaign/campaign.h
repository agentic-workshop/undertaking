#ifndef UNDERTAKING_CAMPAIGN_H
#define UNDERTAKING_CAMPAIGN_H

#include <stdint.h>
#include "house.h"
#include "sim_internal.h"
#include "world_internal.h"
#ifdef MINE_HOURS
#include "hours/state.h"
#endif

/* The first five place numbers are also title numbers. The four town
 * holdings share a railway station, but have separate books and officers. */
enum Place { HOME_PIT, RED_PIT, DEEP_PIT, DEPOT_YARD, RELAY, CITY, CHAPEL, PEAK, PLACES };
enum { PITS=3, WARDS=4, TITLES=9, RAW=3, GOODS=7,
#ifdef MINE_HOURS
       STAFF=12,
#else
       STAFF=6,
#endif
       SPIRITS=3,
       CHARTS=16, CHART_COLS=7, CHART_ROWS=5, HEXES=35, LOG_SIZE=6, NONE=255,
       DISTRICT=5, CITY_COUNCIL=9, FIELD_TICKS=64, SHIFT_RESERVE=28 };
/* The first survey keeps its 35 addresses in the middle of the new map.
 * This lets a deed, witness or dispatch written before the railway age
 * continue to point at exactly the same place. */
enum { ATLAS_COLS=17, ATLAS_ROWS=13, ATLAS_SIZE=221, STATIONS=20,
       TOWN_COLS=13, TOWN_ROWS=11, TOWN_SIZE=143 };
enum Goods { CINDER, SALT, ICHOR, GLASS, TONIC, COIL, SEAL };
enum Totals { N_PITS, N_WARDS, N_VOTES, N_SITES, N_HIRES, N_REPORTS, N_STOCK, N_TRADES, N_KNOWN_VOTES };
enum Goal { G_FIRST, G_SECOND, G_WARDS, G_COUNCIL, G_TECH, G_SEAL, G_ELECT, G_SUMMIT, G_RITUAL, G_DONE };
enum Fault { CLEAR, BELT, RAID, STRIKE, DRY, RUIN, FALLEN };
enum Vital { ALIVE, DEAD, UNREPORTED };
enum { AUDIT_SKIPPED=3 };
enum Ending { UNFINISHED, SEALED, USURPED, ASCENDED, DEVOURED };
enum Events {
    EV_LEASE=1, EV_FRAY, EV_GUARD, EV_FIX, EV_EMPTY, EV_GIFT, EV_KILLED,
    EV_ESCALATE, EV_VOTE, EV_FAVOUR, EV_LENT, EV_REPAID, EV_AUDIT,
    EV_PACT, EV_WAKE, EV_CREDIT, EV_BREACH, EV_BOOM, EV_WRIT, EV_THEFT,
    EV_SUPPLY, EV_LOST, EV_SWORN, EV_STUDY, EV_ELECTION, EV_DARK, EV_FOUND,
    EV_OFFICER, EV_TRUCE, EV_REVOLUTION
};
enum Response {
    OKAY, SHORT_CASH, BAD_SITE, NO_STOCK, NO_ROOM, NEED_TECH, NEED_TITLES,
    NEED_VOTES, NEED_SEAL, NEED_PACT, NEED_BOOKS, OVERDRAWN, WAIT_DUE,
    NEED_MINES, ALREADY, FULL, NO_DRILL, NO_OFFICER, NOT_READY, NEED_GOODS,
    CLOSED, INSUFFICIENT, NO_TRANSFER, NO_SAVE, CANNOT_SAVE, RISK
};
enum Actions {
    ACT_WAIT, ACT_TRAVEL, ACT_SURVEY, ACT_BUY, ACT_REPAIR, ACT_UPGRADE,
    ACT_ASSIGN, ACT_HIRE, ACT_WITHDRAW, ACT_DEPOSIT, ACT_LOCAL_BUILD,
    ACT_RETIRE, ACT_BUY_GOOD, ACT_SELL_GOOD, ACT_STUDY, ACT_MAKE,
    ACT_AUTOMATE, ACT_CANVASS, ACT_LEND, ACT_CREDIT, ACT_SETTLE, ACT_SUMMIT,
    ACT_PACT, ACT_WARD, ACT_STAND, ACT_RITE, ACT_ADVANCE, ACT_FLEE, ACT_MERCY,
    ACT_CONTRACT, ACT_GUARD, ACT_WORK, ACT_TRADE, ACT_QUASH, ACT_FIT,
    ACT_BLOCK, ACT_IMPROVE, ACT_CONNECT, ACT_LIFT_LINE, ACT_EXPLORE, ACT_CHARTER, ACT_SERVICE,
    ACT_INVOICE, ACT_SPONSOR
#ifdef MINE_TRIAL
    , ACT_WARRANT
#endif
#ifdef MINE_HOURS
    , ACT_RECRUIT, ACT_RANK, ACT_OFFICE, ACT_FAVOUR, ACT_PLAN,
      ACT_CREW, ACT_FUEL, ACT_CASE, ACT_TRAIN,
      ACT_SECURE, ACT_RESEARCH, ACT_BUREAU, ACT_PLEDGE, ACT_RELIC,
      ACT_POLICY, ACT_PORT, ACT_CURATE, ACT_RELIEVE, ACT_RETIRE_STAFF
#endif
};

typedef struct {
    uint16_t tick;
    uint8_t kind, ref, value;
} Chronicle;

typedef struct {
    uint16_t tick, till, stock, note, gross, cost;
    uint8_t fault, units, officer, strength, incident, charge, audit, balance, cargo, sway;
} Ledger;

typedef struct {
    Ledger known, letter;
    uint16_t earned, spent, gross, cost, remitted, bag;
    uint8_t owned, rank, officer, fault, strength, timer, due;
    uint8_t product, cargo, units, autonomous, last, charge, patrol, since;
} Holding;

typedef struct {
    uint8_t name, grade, trade, cost, hired, dead, victories;
} Officer;

typedef struct {
    uint16_t seed, turn, cash, receipts, expenses, extracted, crafted, borrowed;
    uint16_t rng, wake_turn, field_sales, field_income, field_cost;
    uint8_t active, where, travelling, looking, map, focus, home;
    uint8_t street[9];
    uint8_t sleeper, patron, pact, agitation, research, city_stage, chartered;
    uint8_t crisis, route, round, strength, clock, ending, victory, shown;
    uint8_t debt, creditor, deadline, hearing, heat, leverage, fine, markets;
    uint8_t shifts, works, month, index, industry, last_sale, trade, shock;
    uint8_t price[GOODS], supply[GOODS], inventory[GOODS];
    uint8_t posts[PLACES], found[5], bargain[5], name[PITS], mineral[PITS];
    uint8_t votes[WARDS], dynasty[WARDS], maturity[WARDS], claim[WARDS];
    /* loan_terms bits 0..3 remember repaid advances. Bits 4..7 are the
     * four family waybills already honoured in the current six shifts.
     * Older books set the new bits to zero, leaving all offers open. */
    /* Two socket bits per ward. Existing v4 journals start with empty fittings. */
    uint8_t press, bonus, aid, loan_terms, deal, owed, limit, roll, strikes;
    uint8_t insight, regent, old_note, act_value, act_cost, act_good;
    uint8_t ready, muted, field_timer, notices, letters, unread, special, fatigue;
    Holding site[TITLES];
    Officer officer[STAFF];
    Chronicle log[LOG_SIZE];
    House copy;
    /* The version 4 record ends here. New fields use zero for an untouched
     * undertaking. The seed alone specifies geography and institutions. */
    uint8_t rail[24], rail_data[12];
    uint8_t blocks[18], city_data[8];
    uint8_t tutor[6], outer[24], contracts[2], freight[2];
#ifdef MINE_TRIAL
    /* Append only. The complete version 5 prefix stays at 1,008 bytes. */
    uint8_t trial_rules, trial_chapel, trial_permit[PITS];
#endif
#ifdef MINE_HOURS
    Hours hours;
#endif
} Realm;

typedef struct {
    SimState sim;
    uint8_t terrain[WORLD_H][WORLD_W];
    uint8_t surface[WORLD_W], depth;
    uint8_t fuel, wages, repairs, payroll, crew;
    uint8_t dispatch[SIM_MACHINE_CAPACITY], cursor, cart;
    uint16_t wave;
    uint8_t countdown, gap, member, order;
} Claim;

#ifdef MINE_BANKED_ROM
extern __at (0xd000) Realm realm;
#ifdef MINE_HOURS
extern __at (0xd540) Claim dormant;
#else
extern __at (0xd400) Claim dormant;
#endif
#define PIT(n) dormant
#else
extern Realm realm;
extern Claim claims[PITS];
#define PIT(n) claims[n]
#endif
enum { FIELD_BANK=1, BOOK_BANK=2, PIT_BANK=3, CHECKPOINT_BANK=6 };
uint8_t campaign_bank(uint8_t bank,uint8_t mirror) MINE_BANKED;
uint8_t *campaign_buffer(void) MINE_BANKED;
uint8_t campaign_volatile(void) MINE_BANKED;
void campaign_files(void) MINE_BANKED;
#define R realm
#define K claims

void campaign_reset(void) MINE_BANKED;
void campaign_open(void) MINE_BANKED;
uint16_t campaign_seed(void) MINE_BANKED;
void campaign_play(void) MINE_BANKED;
void campaign_tick(void) MINE_BANKED;
uint8_t campaign_sale(uint8_t amount) MINE_BANKED;
void campaign_accounts(uint8_t post) MINE_BANKED;
uint8_t campaign_surety_rate(void) MINE_BANKED;
uint8_t campaign_surety(void) MINE_BANKED;
void campaign_ready(void) MINE_BANKED;
void campaign_archive(void) MINE_BANKED;
void campaign_fetch(uint8_t pit) MINE_BANKED;
void campaign_new_pit(uint8_t pit) MINE_BANKED;
void campaign_detail(uint8_t pit) MINE_BANKED;
void campaign_report(uint8_t id, uint8_t forced) MINE_BANKED;
void campaign_start(uint16_t seed) MINE_BANKED;
void campaign_record(uint8_t kind, uint8_t ref, uint8_t value) MINE_BANKED;
uint8_t campaign_share(uint8_t gross, uint8_t drills) MINE_BANKED;
uint8_t campaign_save(void) MINE_BANKED;
uint8_t campaign_restore(void) MINE_BANKED;
uint8_t campaign_slot(void) MINE_BANKED;
uint16_t campaign_saved_turn(void) MINE_BANKED;
#ifdef MINE_HOURS
void campaign_new_deed(void) MINE_BANKED;
uint8_t campaign_replacing(void) MINE_BANKED;
uint8_t campaign_workshop_check(uint8_t code,uint8_t ward) MINE_BANKED;
uint8_t campaign_estate_check(uint8_t code,uint8_t id) MINE_BANKED;
uint8_t campaign_city_note_check(void) MINE_BANKED;
#endif
uint8_t campaign_next(void) MINE_BANKED;
uint8_t campaign_random(uint8_t bound) MINE_BANKED;
uint8_t campaign_enough(uint16_t price) MINE_BANKED;
uint16_t campaign_total(uint16_t current,uint16_t amount) MINE_BANKED;
void campaign_pay(uint16_t price) MINE_BANKED;
void campaign_gain(uint16_t amount) MINE_BANKED;
uint8_t campaign_distance(uint8_t a, uint8_t b) MINE_BANKED;
uint8_t campaign_turns(uint8_t a, uint8_t b) MINE_BANKED;
uint8_t campaign_at(uint8_t hex) MINE_BANKED;
uint8_t campaign_delay(uint8_t id) MINE_BANKED;
uint8_t campaign_yield(uint8_t pit) MINE_BANKED;
uint8_t campaign_count(uint8_t type) MINE_BANKED;
uint8_t campaign_price(uint8_t id) MINE_BANKED;
uint8_t campaign_bill(uint8_t id) MINE_BANKED;
uint8_t campaign_cost(uint8_t id) MINE_BANKED;
uint8_t campaign_grade(uint8_t id) MINE_BANKED;
uint8_t campaign_danger(void) MINE_BANKED;
uint8_t campaign_finance(uint8_t code,uint8_t arg) MINE_BANKED;
void campaign_industry(void) MINE_BANKED;
void campaign_incident(uint8_t id) MINE_BANKED;
void campaign_market(void) MINE_BANKED;
void campaign_politics(void) MINE_BANKED;
void campaign_reckoning(void) MINE_BANKED;
uint8_t campaign_economy(uint8_t code, uint8_t arg) MINE_BANKED;
uint8_t campaign_manage(uint8_t code, uint8_t arg) MINE_BANKED;
uint8_t campaign_ritual(uint8_t code, uint8_t arg) MINE_BANKED;
uint8_t campaign_act(uint8_t code, uint8_t arg) MINE_BANKED;
void campaign_deliver(uint8_t id) MINE_BANKED;
void campaign_dispatch(uint8_t id, uint8_t message, uint8_t charge) MINE_BANKED;
void campaign_credit(uint8_t id) MINE_BANKED;
uint8_t campaign_supplies(uint8_t ware, uint8_t side) MINE_BANKED;
uint8_t campaign_ability(uint8_t i, uint8_t id) MINE_BANKED;
uint8_t campaign_goal(void) MINE_BANKED;
uint8_t campaign_toll(uint8_t route, uint8_t round) MINE_BANKED;
uint8_t campaign_lending_quote(uint8_t ward) MINE_BANKED;
uint8_t campaign_east_drill(void) MINE_BANKED;
uint8_t campaign_canvass_price(uint8_t ward) MINE_BANKED;
uint8_t campaign_offer(uint8_t id) MINE_BANKED;
/* ACT_BUY_GOOD or ACT_SELL_GOOD. Quote the largest executable order.
 * Settlement rechecks live terms and records the last unit on the receipt. */
uint8_t campaign_lot_limit(uint8_t code,uint8_t ware) MINE_BANKED;
uint8_t campaign_lot_check(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED;
uint8_t campaign_lot(uint8_t code,uint8_t ware,uint8_t count) MINE_BANKED;
uint8_t campaign_need(uint8_t ware) MINE_BANKED;

#ifdef MINE_TRIAL
#include "trial.h"
#endif
#ifdef MINE_HOURS
#include "hours/hours.h"
#endif

#endif
