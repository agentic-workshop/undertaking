/* Test ROM only. Link the build's actual market, survey and street objects.
 * Unexpected travel, time or workshop calls make the probe fail. */
#include <gb/gb.h>
#include "campaign.h"
#include "streets.h"
#include "socket.h"
#include "rail.h"
#include "reach.h"

__at (0xd000) Realm realm;
__at (0xc500) volatile uint8_t report[4];
uint8_t campaign_next(void) MINE_BANKED { return ++report[2]; }
uint8_t socket_fit(uint8_t n) MINE_BANKED { (void)n; return ++report[2]; }
uint8_t rail_city(uint8_t n) MINE_BANKED { (void)n; return ++report[2]; }
uint8_t rail_trip(uint8_t a,uint8_t b,uint8_t d) MINE_BANKED
{
    (void)a; (void)b; (void)d;
    return ++report[2];
}
uint8_t reach_x(uint8_t n) MINE_BANKED { (void)n; return ++report[2]; }
uint8_t reach_y(uint8_t n) MINE_BANKED { (void)n; return ++report[2]; }

#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)

static uint8_t test(void)
{
    campaign_start(0x51a7);
    R.ready=1;
    R.where=CITY;
    R.turn=64;
    uint16_t rng=R.rng;
    R.price[SEAL]=255;
    R.supply[SEAL]=99;
    R.cash=25244;
    CHECK(campaign_lot_limit(ACT_BUY_GOOD,SEAL)==98);
    CHECK(campaign_lot_check(ACT_BUY_GOOD,SEAL,99)==SHORT_CASH);
    CHECK(campaign_lot(ACT_BUY_GOOD,SEAL,99)==SHORT_CASH);
    CHECK(R.cash==25244 && !R.expenses && R.supply[SEAL]==99 && !R.inventory[SEAL]);
    R.cash=R.receipts=25245;
    CHECK(campaign_lot(ACT_BUY_GOOD,SEAL,99)==OKAY);
    CHECK(!R.cash && R.expenses==25245 && R.act_cost==255 && !R.act_value);
    CHECK(!R.supply[SEAL] && R.inventory[SEAL]==99);
    CHECK(campaign_lot(ACT_SELL_GOOD,SEAL,99)==OKAY);
    CHECK(R.cash==25047 && R.receipts==50292 && !R.act_cost && R.act_value==253);
    CHECK(R.supply[SEAL]==99 && !R.inventory[SEAL]);
    R.heat=6;
    R.inventory[GLASS]=99;
    R.supply[GLASS]=0;
    R.price[GLASS]=22;
    R.receipts=65530;
    R.cash=65288;
    CHECK(campaign_lot_limit(ACT_SELL_GOOD,GLASS)==13);
    CHECK(campaign_lot_check(ACT_SELL_GOOD,GLASS,13)==OKAY);
    R.heat=5;
    CHECK(campaign_lot_limit(ACT_SELL_GOOD,GLASS)==12);
    CHECK(campaign_lot(ACT_SELL_GOOD,GLASS,13)==FULL);
    CHECK(R.inventory[GLASS]==99 && R.cash==65288 && R.receipts==65530);
    R.heat=6;
    CHECK(campaign_lot(ACT_SELL_GOOD,GLASS,13)==OKAY);
    CHECK(R.inventory[GLASS]==86 && R.supply[GLASS]==13 && R.act_value==19);
    CHECK(R.cash==65535 && R.receipts==65535);
    CHECK(campaign_lot(ACT_SELL_GOOD,GLASS,1)==FULL);
    CHECK(R.inventory[GLASS]==86 && R.turn==64 && R.rng==rng);
    return 0;
}

void main(void)
{
    SVBK_REG=2;
    report[0]=0xa7;
    report[1]=report[2]=report[3]=0;
    report[1]=test();
    report[3]=0x51;
    while (1) vsync();
}
