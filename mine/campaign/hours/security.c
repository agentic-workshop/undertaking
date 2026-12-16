#include "type.h"
#include "risk.h"
#include "security.h"

typedef struct {
    const char *name;
    uint8_t cost, guard;
} Work;

static const Work works[][HZ_COUNT]={
    {{"Shaft lamp rail",22,16}, {"Iron shaft grille",24,14},
     {"Wage court",16,10}, {"Pay chest vault",18,12}},
    {{"Stone oratory",20,12}, {"Palisade",24,16},
     {"Public tariff board",18,12}, {"Bonded storehouse",22,14}},
    {{"White lamp gallery",20,11}, {"Iron boundary rail",18,10},
     {"Parish hearing room",24,16}, {"Counting room safe",22,15}}
};

static const char *const dangers[HZ_COUNT]={"Darkness","Wilds","Politics","Crime"};

static const Work *work(uint8_t id,uint8_t hazard)
{
    return &works[id<PITS ? 0 : id<DISTRICT ? 1 : 2][hazard];
}

uint8_t hours_security_guard(uint8_t id,uint8_t hazard,uint8_t installed) MINE_BANKED
{
    if (id>=TITLES || hazard>=HZ_COUNT || !(installed&(1u<<hazard))) return 0;
    return work(id,hazard)->guard;
}

uint8_t hours_security_sane(void) MINE_BANKED
{
    for (uint8_t id=0;id<TITLES;++id) {
        uint8_t installed=HRS.security[id];
        if (installed>15u || (installed&3u)==3u || (installed&12u)==12u) return 0;
        if (installed && !R.site[id].owned) return 0;
    }
    return 1;
}

static uint8_t check_work(uint8_t id,uint8_t hazard)
{
    if (id>=TITLES || hazard>=HZ_COUNT) return BAD_SITE;
    if (!R.site[id].owned) return NEED_TITLES;
    if (HRS.security[id]&(1u<<hazard)) return ALREADY;
    if (HRS.security[id]&(1u<<(hazard^1u))) return FULL;
    if (!R.ready || R.travelling || R.route || R.ending) return CLOSED;
    return campaign_enough(work(id,hazard)->cost) ? OKAY : SHORT_CASH;
}

uint8_t hours_secure(uint8_t arg) MINE_BANKED
{
    uint8_t id=HOURS_FIT_SITE(arg), hazard=HOURS_FIT_CHOICE(arg);
    uint8_t result=check_work(id,hazard);
    if (result!=OKAY) return result;
    uint8_t cost=work(id,hazard)->cost;
    campaign_pay(cost);
    R.site[id].spent=campaign_total(R.site[id].spent,cost);
    HRS.security[id]|=1u<<hazard;
    R.act_value=hazard;
    R.act_cost=cost;
    return OKAY;
}

void hours_page_security(void) MINE_BANKED
{
    uint8_t id=U.ref;
    if (id>=TITLES) {
        headline(1,"Works register");
        hint(3,"Choose a holding first.");
        return;
    }
    headline(1,site(id));
    if (!R.site[id].owned) {
        hint(3,"Lease this holding first.");
        return;
    }
    if (U.tab) { hours_gear_page(id); return; }

    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,chances);
    uint8_t built=HRS.security[id];
    hint(2,(built&3u) && (built&12u) ? "Both works are in place." :
        built ? "Choose one more work." : "Build one from each pair.");
    for (uint8_t hazard=0;hazard<HZ_COUNT;++hazard) {
        uint8_t y=3u+hazard*3u;
        char band[11];
        hours_risk_text(chances[hazard],band);
        option(y,PG_MANUAL,HI_DARK+hazard,"[i] ");
        add(y,dangers[hazard]); add(y,"  "); add(y,band);
        ++y;
        const Work *p=work(id,hazard);
        uint8_t result=check_work(id,hazard);
        if (result==ALREADY || result==FULL) {
            hint(y,p->name);
            add(y,result==ALREADY ? "  Built" : "  Unavailable");
            if (result==FULL) {
                hint(y+1u,"Already built ");
                add(y+1u,work(id,hazard^1u)->name);
            }
        } else {
            review(y,ACT_SECURE,HOURS_FIT_ARG(id,hazard),p->name);
            add(y,"  "); money(y,p->cost);
            hint(y+1u,"Or build ");
            add(y+1u,work(id,hazard^1u)->name);
        }
    }
    if (cover.filed) hint(15,"Remote forecast skips patrols.");
    else {
        caption(15,"Quiet ",hours_quiet(chances)); add(15," in 64");
    }
    hint(16,"Each choice is permanent.");
}

void hours_fit_forecast(uint8_t id,uint8_t proposed,uint8_t gear) MINE_BANKED
{
    HoursCover cover;
    uint8_t before[HZ_COUNT], after[HZ_COUNT];
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,before);
    cover.works=proposed;
    cover.gear=gear;
    hours_forecast(id,&cover,after);
    for (uint8_t hazard=0;hazard<HZ_COUNT;++hazard) {
        uint8_t y=8u+hazard;
        row(y,dangers[hazard]); add(y,"  "); num(y,before[hazard]);
        add(y," > "); num(y,after[hazard]);
    }
    if (cover.filed) add(4,"   Remote forecast");
    else {
        add(4,"   Quiet "); num(4,hours_quiet(before)); add(4," to ");
        num(4,hours_quiet(after)); add(4," /64");
    }
}

uint8_t hours_secure_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code==ACT_BUREAU) { hours_gear_review(arg); return OKAY; }
    if (code!=ACT_SECURE) return BAD_SITE;
    uint8_t id=HOURS_FIT_SITE(arg), hazard=HOURS_FIT_CHOICE(arg);
    if (id>=TITLES || hazard>=HZ_COUNT) return BAD_SITE;
    const Work *p=work(id,hazard);
    row(4,site(id));
    gold(5,p->name);
    row(6,"House pays "); money(6,p->cost);
    uint8_t result=check_work(id,hazard);
    if (result==NEED_TITLES || result==ALREADY || result==FULL) {
        gold(12,result==NEED_TITLES ? "Lease this holding first." :
                result==ALREADY ? "This work is already built." : "The other work is built.");
        return result;
    }
    row(7,"Covers "); add(7,dangers[hazard]); add(7,". Odds in 64");
    hours_fit_forecast(id,HRS.security[id]|(1u<<hazard),HRS.gear[id]);
    hint(12,"If you sign, you cannot build");
    row(13,"the "); add(13,work(id,hazard^1u)->name); add(13," here.");
    if (result==SHORT_CASH) gold(3,"House cash is too low.");
    else if (result==CLOSED) gold(3,"The order desk is closed.");
    return result;
}

void hours_secure_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code==ACT_BUREAU) { hours_gear_receipt(arg); return; }
    if (code!=ACT_SECURE) return;
    uint8_t id=HOURS_FIT_SITE(arg), hazard=HOURS_FIT_CHOICE(arg);
    if (id>=TITLES || hazard>=HZ_COUNT) return;
    row(4,site(id));
    gold(6,work(id,hazard)->name);
    row(8,"Permanently built.");
    row(9,"Paid by the House "); money(9,R.act_cost);
}
