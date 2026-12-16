#ifndef UNDERTAKING_HOUSE_H
#define UNDERTAKING_HOUSE_H
#include <stdint.h>
#include "banking.h"

/* The optional opening uses the ordinary game, reticle, tick and till. */
enum HousePage {
    H_FIELD, H_TOWN, H_DEED, H_DISPATCH, H_TELLER, H_BROKER, H_SHRINE,
    H_OFFER, H_SIGNED, H_BOOK, H_RETURN, H_FOREMAN, H_ENCOUNTER,
    H_AT_MINE, H_FOLLOWUP, H_PAYOFF, H_CAMPAIGN
};
enum HouseSite { BANK, CLUB, DEPOT, WELL };
enum HouseLoan { NO_LOAN, REPAIR_NOTE, GROWTH_NOTE, CLUB_NOTE, TITHES };
enum HouseCondition { FIRST_TRIP, ON_THE_ROAD, CABLE_SNAPPED, NEWS_RECEIVED, WORKING };
enum { H_DRUM = 52, H_FEE = 8, H_REPAIR_LIMIT = 6, H_TITHE_LOADS = 3 };
enum { AUDIT_NONE, AUDIT_CALLED, AUDIT_CLEAR };
enum { QUIET, LOOSE_BELT, BELT_HANDLED, BELT_REPORTED, BELT_REPAIRED };

typedef struct {
    uint16_t till, paid;
    uint8_t balance, audit, lift, belt;
} HouseReport;

typedef struct {
    uint8_t page, site, cursor, offer, condition;
    uint8_t loan, balance, sales, inspected, drum;
    uint8_t delay, steps, foreman, away, belt, initial_drills;
    uint8_t street_frame, return_page;
    uint16_t incident, report, paid;
    /* The ledger travels with the player. It can disagree with the mine. */
    HouseReport book;
    uint8_t ward, market;
    HouseReport in_transit;
    uint16_t belt_sent;
} House;

typedef struct { uint8_t group, x, y, base, alt; } HousePatch;
typedef struct {
    uint8_t line[320];
    HousePatch patch[24];
    uint8_t count, frame, focus, choices, art, invalid, mask;
    uint8_t alternate, ready;
    char text[8];
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
    const char *button[3];
    uint8_t ledger_visit;
#endif
} HouseVideo;

#if defined(MINE_BANKED_ROM)
#ifdef MINE_CAMPAIGN
extern __at (0xdc10) House house;
#else
extern __at (0xda10) House house;
#endif
extern __at (0xda40) HouseVideo house_video;
#else
extern House house;
extern HouseVideo house_video;
#endif
void house_reset(void) MINE_BANKED;
void house_enter(void) MINE_BANKED;
void house_play(void) MINE_BANKED;
void house_collect(uint8_t gross) MINE_BANKED;
void house_repaired(void) MINE_BANKED;
void house_resume_view(void) MINE_BANKED;
void house_act(uint8_t pressed) MINE_BANKED;
void house_tick(void) MINE_BANKED;
#ifdef MINE_CAMPAIGN
/* One running clock whether Shaw can reach us on foot or has to ride. */
enum { H_FIRST_BREAK=32 };
void house_first_shift(void) MINE_BANKED;
uint8_t house_drum_bill(void) MINE_BANKED;
#endif
uint8_t house_choices(void) MINE_BANKED;
uint8_t house_has_note(void) MINE_BANKED;
uint8_t house_principal(uint8_t loan) MINE_BANKED;
uint8_t house_due(uint8_t loan) MINE_BANKED;
void load_orra(void) MINE_BANKED;
void load_foundry(void) MINE_BANKED;
void load_rider(void) MINE_BANKED;
void load_director(void) MINE_BANKED;
void load_broker(void) MINE_BANKED;
void load_master(void) MINE_BANKED;
void load_veil(void) MINE_BANKED;
#ifdef MINE_HOURS
/* Paint one compact command from a RAM caption into the shared line buffer. */
void house_button(const char *label, uint8_t selected) MINE_BANKED;
#endif
#endif
