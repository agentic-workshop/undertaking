#include "type.h"
#include "security.h"
#include "talents.h"

typedef struct {
    const char *name;
    uint8_t fee;
    int8_t exposure[HZ_COUNT];
} Gear;

static const Gear fittings[HG_COUNT]={
    {"Plain fitting",3,{0,0,0,0}},
    {"Loading crane",16,{0,0,0,5}},
    {"Hooded lamps",10,{-8,4,0,0}},
    {"Lock boxes",12,{0,0,3,-8}}
};

int8_t hours_gear_exposure(uint8_t gear,uint8_t hazard) MINE_BANKED
{
    return gear<HG_COUNT && hazard<HZ_COUNT ? fittings[gear].exposure[hazard] : 0;
}

uint8_t hours_gear_sane(void) MINE_BANKED
{
    for (uint8_t id=0;id<TITLES;++id) {
        uint8_t gear=HRS.gear[id];
        if (gear>=HG_COUNT || (gear && !R.site[id].owned)) return 0;
    }
    return 1;
}

static uint8_t active_crane(uint8_t id,uint8_t gear)
{
    return gear==HG_CRANE && R.site[id].owned && !R.site[id].fault &&
           hours_post_talent(id,HS_CARGO_TALLY);
}

uint8_t hours_gear_output(uint8_t id) MINE_BANKED
{
    return id<PITS && active_crane(id,HRS.gear[id]);
}

uint8_t hours_gear_rent(uint8_t id) MINE_BANKED
{
    return id>=PITS && id<TITLES && active_crane(id,HRS.gear[id]) ? 2u : 0;
}

static uint8_t check_gear(uint8_t id,uint8_t gear)
{
    if (id>=TITLES || gear>=HG_COUNT) return BAD_SITE;
    if (!R.site[id].owned) return NEED_TITLES;
    if (HRS.gear[id]==gear) return ALREADY;
    if (!R.ready || R.travelling || R.route || R.ending) return CLOSED;
    return campaign_enough(fittings[gear].fee) ? OKAY : SHORT_CASH;
}

uint8_t hours_gear(uint8_t arg) MINE_BANKED
{
    uint8_t id=HOURS_FIT_SITE(arg), gear=HOURS_FIT_CHOICE(arg);
    uint8_t result=check_gear(id,gear);
    if (result!=OKAY) return result;
    uint8_t fee=fittings[gear].fee;
    campaign_pay(fee);
    R.site[id].spent=campaign_total(R.site[id].spent,fee);
    HRS.gear[id]=gear;
    R.act_value=gear;
    R.act_cost=fee;
    return OKAY;
}

void hours_gear_page(uint8_t id) MINE_BANKED
{
    if (id>=TITLES) return;
    for (uint8_t gear=0;gear<HG_COUNT;++gear) {
        uint8_t y=3u+3u*gear;
        option(y,PG_MANUAL,HI_GEAR_BASE+gear,"[i] "); add(y,fittings[gear].name);
        ++y;
        if (HRS.gear[id]==gear) hint(y,"In use");
        else {
            review(y,ACT_BUREAU,HOURS_FIT_ARG(id,gear),gear ? "Quote fitting " : "Quote removal ");
            money(y,fittings[gear].fee);
        }
    }
    hint(15,"One fitting at a time.");
    hint(16,"A crane needs Cargo Tally.");
}

void hours_gear_review(uint8_t arg) MINE_BANKED
{
    uint8_t id=HOURS_FIT_SITE(arg), gear=HOURS_FIT_CHOICE(arg);
    if (id>=TITLES || gear>=HG_COUNT || HRS.gear[id]>=HG_COUNT) return;
    uint8_t old=HRS.gear[id], result=check_gear(id,gear);
    row(4,site(id));
    gold(5,fittings[gear].name);
    row(6,"Replaces "); add(6,fittings[old].name);
    row(7,"House pays "); money(7,fittings[gear].fee); add(7,"  Odds /64");
    if (result==ALREADY || result==NEED_TITLES) {
        gold(12,result==ALREADY ? "This fitting is in use." : "Lease this holding first.");
        return;
    }
    hours_fit_forecast(id,HRS.security[id],gear);
    if (gear==HG_CRANE) {
        gold(12,id<PITS ? "Cargo Tally adds up to 1 ore." : "With Cargo Tally, +$2 rent.");
        if (id<PITS) hint(13,"Away shifts only.");
        if (id==RELAY) hint(13,"Skilled Port service saves $4.");
    } else if (old==HG_CRANE) hint(12,"Crane's operating bonus ends.");
    if (result==SHORT_CASH) gold(13,"House cash is too low.");
    else if (result==CLOSED) gold(13,"The order desk is closed.");
}

void hours_gear_receipt(uint8_t arg) MINE_BANKED
{
    uint8_t id=HOURS_FIT_SITE(arg), gear=HOURS_FIT_CHOICE(arg);
    if (id>=TITLES || gear>=HG_COUNT) return;
    row(4,site(id));
    gold(6,fittings[gear].name);
    row(8,gear ? "Fitting in service." : "Gear removed.");
    row(9,"Paid by the House "); money(9,R.act_cost);
}
