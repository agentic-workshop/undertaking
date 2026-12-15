#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "cases.h"
#include "standing.h"

static uint8_t votes, routes;
Realm realm;

/* Isolate the case kernel. These adapters supply cash, holdings, votes,
 * research and the one-bit award latch without running an economy. */
uint8_t campaign_enough(uint16_t price) { return R.cash >= price; }
void campaign_pay(uint16_t price) { R.cash -= price; }
uint8_t campaign_count(uint8_t kind) { return kind == N_VOTES ? votes : 0; }
uint8_t rail_count(void) { return routes; }
uint8_t hours_standing(uint8_t faction) { return HRS.standing[faction]; }
void hours_repute_for(uint8_t faction, int8_t delta, uint8_t reason)
{
    assert(reason == HF_CAUSE_TESTIMONY || reason == HF_CAUSE_BARGAIN);
    HRS.standing[faction] += delta;
}
uint8_t hours_level(uint8_t tech) { return HRS.science[tech]; }
uint8_t hours_relic(uint8_t id) { return HRS.relic[id / 8] & (1u << (id % 8)); }
uint8_t hours_award(uint8_t id, uint8_t choice)
{
    assert(HRS.cases[id] == CASE_CLOSED + choice);
    if (hours_relic(id)) return 0;
    HRS.relic[id / 8] |= 1u << (id % 8);
    return 1;
}

static void unused_docket(uint8_t id, uint8_t field, uint8_t step, uint8_t line, void *out)
{
    (void)id; (void)field; (void)step; (void)line; (void)out;
    assert(!"other cycle queried in Stag fixture");
}

void hours_docket_bell(uint8_t id, uint8_t field, uint8_t step, uint8_t line, void *out)
{
    unused_docket(id, field, step, line, out);
}
void hours_docket_moth(uint8_t id, uint8_t field, uint8_t step, uint8_t line, void *out)
{
    unused_docket(id, field, step, line, out);
}
void hours_docket_petitions(uint8_t id, uint8_t field, uint8_t step, uint8_t line, void *out)
{
    unused_docket(id, field, step, line, out);
}

static void refuse(uint8_t arg, uint8_t reason)
{
    Realm before = R;
    assert(hours_case_check(arg) == reason);
    assert(hours_case_order(arg) == reason);
    assert(memcmp(&R, &before, sizeof R) == 0);
}

static void transact(uint8_t id, uint8_t step, uint8_t expected_cash)
{
    HoursCaseRule rule;
    uint8_t arg = HOURS_CASE_ARG(id, step);
    hours_case_rule(id, step, &rule);
    R.where = NONE;
    refuse(arg, BAD_SITE);
    R.where = rule.at;
    assert(hours_case_price(&rule) == expected_cash);
    if (rule.amount) {
        uint8_t stock = R.inventory[rule.good];
        R.inventory[rule.good] = 0;
        refuse(arg, NEED_GOODS);
        R.inventory[rule.good] = stock;
    }
    uint16_t cash = R.cash;
    R.cash = expected_cash - 1u;
    refuse(arg, SHORT_CASH);
    R.cash = cash;
    Realm before = R;
    assert(hours_case_check(arg) == OKAY);
    assert(memcmp(&R, &before, sizeof R) == 0);
    assert(hours_case_order(arg) == OKAY);
    assert(R.cash == before.cash - expected_cash);
    assert(HRS.cases[id] == step + 1);
    if (rule.amount) assert(R.inventory[rule.good] == before.inventory[rule.good] - rule.amount);
    for (uint8_t j = 0; j < HOURS_FACTIONS; ++j) {
        int change = 0;
        for (uint8_t i = 0; i < 2; ++i)
            if (rule.patron[i] == j) change += rule.change[i];
        assert(HRS.standing[j] == before.hours.standing[j] + change);
    }
    if (step >= CASE_FIRST_VERDICT) {
        assert(hours_relic(id));
        refuse(HOURS_CASE_ARG(id, CASE_FIRST_VERDICT), ALREADY);
        refuse(HOURS_CASE_ARG(id, CASE_FIRST_VERDICT + 1), ALREADY);
    }
}

static void follow(uint8_t choices, uint8_t bell)
{
    static const uint8_t base[6][5] = {
        {2, 3, 4, 6, 4}, {3, 4, 5, 7, 5}, {3, 5, 4, 8, 6},
        {5, 5, 4, 8, 6}, {3, 5, 5, 8, 7}, {4, 6, 6, 10, 9}
    };
    memset(&R, 0, sizeof R);
    memset(R.inventory, 10, sizeof R.inventory);
    memset(HRS.standing, 50, sizeof HRS.standing);
    R.cash = 500;
    R.ready = 1;
    HRS.cases[0] = bell;
    votes = routes = 0;
    for (uint8_t id = 7; id <= 11; ++id) refuse(HOURS_CASE_ARG(id, 0), NEED_BOOKS);

    for (uint8_t id = 6; id <= 11; ++id) {
        uint8_t choice = (choices >> (id - 6)) & 1u;
        uint8_t verdict = CASE_FIRST_VERDICT + choice;
        R.where = HOME_PIT;
        refuse(HOURS_CASE_ARG(id, verdict), NEED_BOOKS);
        transact(id, 0, base[id - 6][0] - (id == 9 && bell == CASE_CLOSED ? 2u : 0u));

        if (id == 8) {
            R.where = RED_PIT;
            refuse(HOURS_CASE_ARG(id, 1), NOT_READY);
            R.site[RED_PIT].owned = 1;
        }
        if (id == 9) {
            R.where = RELAY;
            refuse(HOURS_CASE_ARG(id, 1), NOT_READY);
            HRS.science[HX_DRAINAGE] = 1;
        }
        if (id == 10) {
            R.where = DEPOT_YARD;
            refuse(HOURS_CASE_ARG(id, 1), NOT_READY);
            routes = 1;
        }
        transact(id, 1, base[id - 6][1]);

        if (id == 11) {
            R.where = CITY;
            refuse(HOURS_CASE_ARG(id, 2), NOT_READY);
            votes = 1;
        }
        uint8_t archive = (id == 6 || id == 7 || id == 9) ? HRS.science[HX_ARCHIVES] : 0;
        uint8_t ward_aid = id == 11 && HRS.cases[10] == CASE_CLOSED ? 3 : 0;
        transact(id, 2, base[id - 6][2] - archive - ward_aid);
        transact(id, verdict, base[id - 6][verdict]);
        HRS.science[HX_ARCHIVES] = 2;
    }
}

int main(void)
{
    for (uint8_t choices = 0; choices < 64; ++choices)
        for (uint8_t bell = CASE_CLOSED; bell <= CASE_LAST_VERDICT; ++bell)
            follow(choices, bell);
    puts("Stag: 128 complete ledgers, 2304 signed stages and 768 signed verdicts.");
    puts("Checked location, cost, resources, route, possession, research, votes, aid and one award.");
    return 0;
}
