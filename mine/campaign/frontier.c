/* A second business is possible at each outer station. Distance to a
 * timetable, rather than distance as the crow flies, sets its cadence.
 * Turn the order off without selling the concession or lifting its line. */
#include "type.h"
#include "reach.h"
#include "rail.h"

void reach_name(uint8_t row_number,uint8_t station) MINE_BANKED
{
    static const char *const stops[]={
        "Coal Hospice","White Stair","Vein Abbey",
        "Linden Baths","Soft Waters","Mercy Spa",
        "Fir Cross","Black Bough","Orra Timber",
        "Lacuna","The Oratory","Blind Zenith"
    };
    add(row_number,station<STATIONS ? (station<PLACES ? place(station) : stops[station-PLACES]) : "Open ground");
}

uint8_t reach_running(uint8_t station) MINE_BANKED
{
    if (station<PLACES || station>=STATIONS) return 0;
    station-=PLACES;
    return !!(R.freight[station>>3]&(1u<<(station&7u)));
}

uint8_t reach_frequency(uint8_t n) MINE_BANKED
{
    if (n<PLACES || !rail_city(n)) return 0;
    return 2u+rail_service(n,CITY);
}

uint8_t reach_price(uint8_t n) MINE_BANKED
{
    static const uint8_t base[]={18,24,21,32};
    if (n<PLACES || n>=STATIONS) return 0;
    return base[(uint8_t)(n-PLACES)/3u]+((R.seed^(R.seed>>9)^n*5u)&7u);
}

uint8_t reach_value(uint8_t n) MINE_BANKED
{
    if (n<11u || n>=STATIONS) return 0;
    if (n<14u) return R.price[TONIC]+10u;
    return n<17u ? 4u : R.price[COIL]+13u;
}

uint8_t reach_sample(uint8_t hex) MINE_BANKED
{
    uint8_t node=reach_node(hex);
    if (node>=8u && node<11u) return node-PLACES;
    uint8_t terrain=reach_terrain(hex);
    if (terrain==RIFT) return ICHOR;
    if (terrain==RIVER || terrain==FEN) return SALT;
    return terrain==ASHFIELD || terrain==CRAG ? CINDER : NONE;
}

uint8_t reach_wage(uint8_t hex) MINE_BANKED
{
    uint8_t wage=5u+((R.seed^(R.seed>>7)^hex)&3u)+(reach_node(hex)!=NONE ? 4u : 0u);
    uint8_t item=reach_sample(hex);
    if (item!=NONE && R.inventory[item]>=99u) wage+=3u;
    if (wage>65535u-R.cash) wage=(uint8_t)(65535u-R.cash);
    return wage;
}

static uint8_t scout(uint8_t h)
{
    if (h<HEXES || h>=ATLAS_SIZE || h!=R.home || R.where!=NONE) return BAD_SITE;
    if (reach_seen(h)) return ALREADY;
    uint8_t wage=reach_wage(h),item=reach_sample(h);
    /* At a full warehouse the survey office will buy the sample.
     * A surplus of ore must never lock the station's charter. */
    if (item!=NONE && R.inventory[item]>=99u) item=NONE;
    uint8_t bit=h-HEXES;
    R.outer[bit>>3]|=1u<<(bit&7u);
    if (item!=NONE) ++R.inventory[item];
    campaign_gain(wage);
    R.act_value=wage;
    R.act_good=item;
    return campaign_next();
}

uint8_t reach_order(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code==ACT_EXPLORE) return scout(arg);
    if (arg<PLACES || arg>=STATIONS) return BAD_SITE;
    uint8_t bit=arg-PLACES,off=bit>>3,mask=1u<<(bit&7u);
    if (code==ACT_CHARTER) {
        if (R.where!=NONE || R.home!=reach_hex(arg)) return BAD_SITE;
        if (!reach_seen(R.home)) return NOT_READY;
        if (R.contracts[off]&mask) return ALREADY;
        uint8_t price=reach_price(arg);
        if (!campaign_enough(price)) return SHORT_CASH;
        campaign_pay(price);
        R.act_cost=price;
        R.contracts[off]|=mask;
        /* An export consuming stock always needs its own signed order. */
        if (arg<11u || (arg>=14u && arg<17u)) R.freight[off]|=mask;
        return campaign_next();
    }
    if (code==ACT_SERVICE && (R.contracts[off]&mask)) {
        R.freight[off]^=mask;
        return OKAY;
    }
    return BAD_SITE;
}

void reach_shift(void) MINE_BANKED
{
    if (!(R.freight[0]|R.freight[1]) || !rail_count()) return;
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        if (!reach_running(n)) continue;
        uint8_t period=reach_frequency(n);
        if (!period || R.turn%period!=n%period) continue;
        if (n<11u) {
            if (R.inventory[n-PLACES]<99u) ++R.inventory[n-PLACES];
            continue;
        }
        uint8_t payment=reach_value(n);
        if (payment>65535u-R.cash) continue;
        if (n<14u || n>=17u) {
            uint8_t input=n<14u ? TONIC : COIL;
            if (!R.inventory[input]) continue;
            --R.inventory[input];
            if (input==COIL) {
                if (R.insight<9u) ++R.insight;
                if (R.agitation<255u) ++R.agitation;
            }
        }
        campaign_gain(payment);
    }
}
