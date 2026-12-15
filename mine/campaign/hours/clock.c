#include "campaign.h"
#include "clock.h"
#include "fuel.h"
#include "articles.h"

/* Additional time due at signature. Full-shift orders keep the timing in
 * their own handlers. The Exchange uses its lot path for every quantity. */
uint8_t hours_time(uint8_t code,uint8_t arg) MINE_BANKED
{
    switch (code) {
    case ACT_LOCAL_BUILD: case ACT_MAKE:
        return 2;
    case ACT_FUEL:
        return (arg>>2)==HH_FUEL_HAND ? 2u : 1u;
    case ACT_PLAN:
        return (arg&15u)!=HP_NONE;
    case ACT_PLEDGE:
        return (arg>>2)!=0;
    case ACT_OFFICE:
        return arg!=HOURS_ARTICLE_ORDER;
    case ACT_BUY: case ACT_REPAIR: case ACT_UPGRADE: case ACT_ASSIGN:
    case ACT_HIRE: case ACT_WITHDRAW: case ACT_DEPOSIT: case ACT_RETIRE:
    case ACT_AUTOMATE: case ACT_LEND: case ACT_CREDIT: case ACT_SETTLE:
    case ACT_PACT: case ACT_WARD: case ACT_STAND: case ACT_MERCY:
    case ACT_GUARD: case ACT_QUASH: case ACT_FIT: case ACT_IMPROVE:
    case ACT_SERVICE: case ACT_RECRUIT: case ACT_RANK:
    case ACT_FAVOUR: case ACT_CREW: case ACT_CASE: case ACT_TRAIN:
    case ACT_SECURE: case ACT_RESEARCH: case ACT_BUREAU:
    case ACT_RELIC: case ACT_CURATE: case ACT_POLICY:
    case ACT_RELIEVE: case ACT_RETIRE_STAFF:
        return 1;
    default:
        return 0;
    }
}

void hours_spend_time(uint8_t quarters) MINE_BANKED
{
    if (!quarters || !R.ready || R.looking || R.ending) return;
    uint16_t elapsed=(uint16_t)HRS.quarter+quarters;
    HRS.quarter=elapsed%HOURS_QUARTERS_PER_SHIFT;
    if (elapsed<HOURS_QUARTERS_PER_SHIFT) return;

    /* Standing orders and events close the shift after the signed order.
     * Leave its values on the receipt, even if the deadline expired. */
    uint8_t cost=R.act_cost,value=R.act_value,good=R.act_good;
    do {
        elapsed-=HOURS_QUARTERS_PER_SHIFT;
        campaign_next();
    } while (elapsed>=HOURS_QUARTERS_PER_SHIFT && !R.ending);
    R.act_cost=cost;
    R.act_value=value;
    R.act_good=good;
}
