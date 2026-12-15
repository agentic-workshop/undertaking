#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "face.h"
#include "hours/fuel.h"
#include "hours/leaders.h"
#include "hours/risk.h"
#include "hours/security.h"
#include "hours/loyalty.h"
#include "hours/orders.h"
#include "hours/standing.h"
#include "hours/talents.h"

Realm realm;
Album album;
Claim claims[PITS];
House house;
static unsigned cards,widest,option_width;

uint8_t hours_mix(uint16_t deed,uint8_t key,uint8_t stream)
{
    assert(deed==0x51a7u && (key==44u || key==36u) && stream==45u);
    return key==36u ? HQ_PRACTICAL : HQ_METHODICAL;
}

/* The shift fixture runs one away mine with no route, incident or letter.
 * Match production extraction and payroll, omitting paper delivery. */
uint8_t rail_city(uint8_t id) { assert(id==RED_PIT); return 0; }
void campaign_report(uint8_t id,uint8_t forced) { assert(id==RED_PIT && !forced); }
void campaign_deliver(uint8_t id) { (void)id; assert(!"unexpected delivery"); }
void campaign_dispatch(uint8_t id,uint8_t event,uint8_t charge)
{
    (void)id; (void)event; (void)charge;
    assert(!"unexpected dispatch");
}
void campaign_accounts(uint8_t mode) { (void)mode; assert(!"unexpected personal command"); }
uint8_t campaign_share(uint8_t gross,uint8_t installed)
{
    (void)gross; (void)installed;
    assert(!"unexpected home tithe");
    return 0;
}
uint8_t campaign_bank(uint8_t bank,uint8_t mirror) { (void)bank; (void)mirror; return BOOK_BANK; }

static void setup(void)
{
    memset(&R,0,sizeof R);
    R.seed=0x51a7u;
    R.ready=1;
    R.cash=100u;
    R.where=CITY;
    R.turn=7;
    R.officer[0].hired=1;
    R.officer[0].grade=2;
    HRS.leader[0].identity=44u;
    HRS.leader[0].rank=2u;
    HRS.leader[0].xp=48u;
    HRS.leader[0].loyalty=60u;
    for (uint8_t t=0;t<HX_TOTAL;++t) HRS.science[t]=2;
    for (uint8_t f=0;f<HOURS_FACTIONS;++f) HRS.standing[f]=50;
    for (uint8_t s=0;s<TITLES;++s) R.site[s].owned=1;
}

static void post(uint8_t site)
{
    for (uint8_t s=0;s<TITLES;++s) R.site[s].officer=s==site;
}

static uint8_t equip(uint8_t skill)
{
    return hours_equip(HOURS_KIT_ARG(0,skill));
}

static void immutable(uint8_t arg,uint8_t result)
{
    Realm before=R;
    assert(hours_equip_quote(arg)==result);
    assert(hours_equip(arg)==result);
    assert(memcmp(&R,&before,sizeof R)==0);
}

static void earning(void)
{
    setup();
    R.officer[0].trade=HV_WARD;
    HRS.leader[0].rank=0;
    assert(hours_skill_status(0,HS_LAMP_ROUND)==HS_RANK);
    immutable(HS_LAMP_ROUND,NOT_READY);
    HRS.leader[0].rank=1;
    HRS.leader[0].xp=7;
    assert(hours_skill_status(0,HS_LAMP_ROUND)==HS_LEVEL);
    immutable(HS_LAMP_ROUND,NOT_READY);
    HRS.leader[0].xp=8;
    HRS.science[HX_VENTILATION]=0;
    assert(hours_skill_status(0,HS_LAMP_ROUND)==HS_TECH);
    immutable(HS_LAMP_ROUND,NEED_TECH);
    HRS.science[HX_VENTILATION]=1;
    assert(hours_skill_status(0,HS_SCOUT_LINE)==HS_VOCATION);
    immutable(HS_SCOUT_LINE,NOT_READY);
    /* Methodical permits an alternate vocation path for Lamp Round. */
    assert(equip(HS_LAMP_ROUND)==OKAY && !hours_talent(0,HS_LAMP_ROUND));
    assert(R.cash==100u && R.turn==7u && HRS.leader[0].xp==8u);
    post(HOME_PIT);
    assert(hours_talent(0,HS_LAMP_ROUND)==2);
    assert(hours_expected_talent(0,DISTRICT,HS_LAMP_ROUND)==0);
    assert(hours_expected_talent(0,DEEP_PIT,HS_LAMP_ROUND)==2);
    assert(equip(HS_OPEN_BOOKS)==OKAY);
    assert(HRS.kit[0]==((HS_OPEN_BOOKS<<4)|HS_LAMP_ROUND));
    immutable(HS_LAMP_ROUND,ALREADY);
    assert(equip(HS_WARD_HEARING)==OKAY);
    assert(hours_talent(0,HS_OPEN_BOOKS)==2 && !hours_talent(0,HS_LAMP_ROUND));
    assert(!hours_talent(0,HS_WARD_HEARING));
    post(DISTRICT);
    assert(hours_talent(0,HS_WARD_HEARING)==2);
    R.officer[0].dead=UNREPORTED;
    assert(hours_filed_talent(0,HS_WARD_HEARING)==2 && hours_skill_posted(0,HS_WARD_HEARING));
    assert(!hours_talent(0,HS_WARD_HEARING) && !hours_post_talent(DISTRICT,HS_WARD_HEARING));
    assert(hours_expected_talent(0,DISTRICT,HS_WARD_HEARING)==2);
    R.officer[0].dead=DEAD;
    assert(!hours_filed_talent(0,HS_WARD_HEARING));
    immutable(HS_EMPTY,NO_OFFICER);
    R.officer[0].dead=ALIVE;
    assert(equip(HS_EMPTY)==OKAY && HRS.kit[0]==(HS_OPEN_BOOKS<<4));
    assert(equip(HS_CLEAR_DRILL)==OKAY && HRS.kit[0]==0);
    immutable(HS_CLEAR_DRILL,ALREADY);
    immutable(13u,BAD_SITE);
    immutable(14u,BAD_SITE);
    immutable(HOURS_KIT_ARG(STAFF,HS_WARD_HEARING),NO_OFFICER);
    assert(hours_skill_sane());
    HRS.kit[STAFF-1u]=31u;
    assert(!hours_skill_sane());
    HRS.kit[STAFF-1u]=HS_OPEN_BOOKS;
    assert(!hours_skill_sane());
}

static void decisions(void)
{
    setup();
    R.agitation=78u;
    R.heat=7u;
    R.strikes=3u;
    post(DEEP_PIT);
    uint8_t lamp_off=hours_risk(DEEP_PIT,HZ_DARK);
    assert(equip(HS_LAMP_ROUND)==OKAY);
    uint8_t lamp_on=hours_risk(DEEP_PIT,HZ_DARK);
    assert(lamp_on+6u==lamp_off);
    R.rng=6u;
    uint8_t plain_force=hours_incident(DEEP_PIT,0);
    uint16_t end_rng=R.rng;
    assert(equip(HS_HIRED_GUARD)==OKAY);
    R.rng=6u;
    uint8_t guard_force=hours_incident(DEEP_PIT,0);
    assert(guard_force+1u==plain_force && R.rng==end_rng && hours_risk(DEEP_PIT,HZ_DARK)==lamp_on);
    assert(equip(HS_DRILL_ROSTER)==OKAY);
    assert(hours_post_talent(DEEP_PIT,HS_DRILL_ROSTER)==1);
    assert(hours_risk(DEEP_PIT,HZ_DARK)==lamp_off);
    assert(hours_post_talent(DEEP_PIT,HS_HIRED_GUARD)==1);

    R.officer[0].trade=HV_RAIL;
    R.posts[CITY]=ATLAS_SIZE-1u;
    post(RELAY);
    uint8_t wild_off=hours_risk(RELAY,HZ_WILDS),watch_off=hours_risk(RELAY,HZ_CRIME);
    assert(equip(HS_SCOUT_LINE)==OKAY);
    assert(hours_risk(RELAY,HZ_WILDS)+6u==wild_off);
    assert(equip(HS_NIGHT_WATCH)==OKAY);
    assert(hours_risk(RELAY,HZ_WILDS)==wild_off && hours_risk(RELAY,HZ_CRIME)+3u==watch_off);
    HRS.gear[RELAY]=HG_CRANE;
    assert(!hours_gear_rent(RELAY));
    assert(equip(HS_CARGO_TALLY)==OKAY && hours_gear_rent(RELAY)==2u);
    R.site[RELAY].fault=RAID;
    assert(!hours_gear_rent(RELAY));
    R.site[RELAY].fault=CLEAR;

    uint8_t filed=hours_risk_with(RELAY,HZ_CRIME,0,HRS.gear[RELAY]);
    R.officer[0].dead=UNREPORTED;
    assert(hours_risk_with(RELAY,HZ_CRIME,0,HRS.gear[RELAY])==filed && !hours_gear_rent(RELAY));
    R.officer[0].dead=ALIVE;

    R.officer[0].trade=HV_WARD;
    post(DISTRICT);
    uint8_t hearing_off=hours_risk(DISTRICT,HZ_POLITICS);
    assert(equip(HS_WARD_HEARING)==OKAY);
    assert(hours_risk(DISTRICT,HZ_POLITICS)+6u==hearing_off);
    HRS.office[HO_VOICE]=1;
    HoursFavour quote;
    hours_favour_quote(HF_GLASS,&quote);
    uint8_t old_rise=quote.after;
    assert(equip(HS_PETITION_DOCKET)==OKAY);
    hours_favour_quote(HF_GLASS,&quote);
    assert(quote.after==old_rise+1u);
    HRS.office[HO_VOICE]=0;
    HRS.office[HO_PURSE]=1;
    assert(!hours_talent(0,HS_PETITION_DOCKET));
    R.site[DISTRICT].fault=RUIN;
    R.site[DISTRICT].strength=4;
    uint8_t before_bill=campaign_bill(DISTRICT);
    assert(equip(HS_WAGE_BOOK)==OKAY);
    assert(campaign_bill(DISTRICT)+1u==before_bill);

    assert(equip(HS_OPEN_BOOKS)==OKAY);
    HRS.science[HX_DISCIPLINE]=0;
    HRS.leader[0].corruption=20u;
    Realm conduct=R;
    hours_loyalty_shift();
    uint8_t restrained=HRS.leader[0].corruption,loyalty=HRS.leader[0].loyalty;
    R=conduct;
    assert(equip(HS_SHARED_TABLE)==OKAY);
    hours_loyalty_shift();
    assert(HRS.leader[0].corruption>restrained && HRS.leader[0].loyalty==loyalty+2u);
    post(HOME_PIT);
    assert(equip(HS_SECOND_SURVEY)==OKAY);
    assert(hours_post_talent(HOME_PIT,HS_SECOND_SURVEY)==2u);
    assert(!hours_post_talent(DISTRICT,HS_SECOND_SURVEY));
    printf("Darkness tickets %u to %u. Guard loss %u to %u. Paid audience %u to %u. Repair bill %u to %u.\n",
           lamp_off,lamp_on,plain_force,guard_force,old_rise,old_rise+1u,before_bill,before_bill-1u);
}

static void ore(void)
{
    setup();
    memset(&claims,0,sizeof claims);
    for (uint8_t site=0;site<TITLES;++site) R.site[site].owned=site==RED_PIT;
    post(RED_PIT);
    R.site[RED_PIT].timer=8;
    HRS.leader[0].identity=36u;
    R.officer[0].trade=hours_candidate_vocation(36u);
    HRS.crew[RED_PIT].hands=1;
    HRS.crew[RED_PIT].assigned[0]=1;
    HRS.gear[RED_PIT]=HG_CRANE;
    hours_fuel_init(RED_PIT);
    Claim *pit=&PIT(RED_PIT);
    SimState *sim=&pit->sim;
    sim->seed=R.seed;
    sim->cash=30;
    sim->lift.hp=sim->lift.max_hp=20;
    sim->machine_count=2;
    uint8_t x=8,y=WORLD_FIRST_LEVEL_Y;
    while (hours_coal(sim->seed,x,y)) ++x;
    sim->machines[0]=(SimMachine){.kind=B_DRILL,.hp=8,.x=x,.y=y,.tier=1,.connected=1};
    sim->machines[1]=(SimMachine){.kind=B_BOILER,.hp=8,.timer=FIELD_TICKS};
    pit->terrain[y+1u][x]=12;
    Realm before=R;
    Claim shaft=*pit;

    campaign_industry();
    assert(R.site[RED_PIT].units==3 && pit->terrain[y+1u][x]==9 && HRS.crew[RED_PIT].wages==2);
    R=before; *pit=shaft;
    assert(equip(HS_DRILL_ROSTER)==OKAY);
    campaign_industry();
    assert(R.site[RED_PIT].units==4 && pit->terrain[y+1u][x]==8 && HRS.crew[RED_PIT].wages==2);
    R=before; *pit=shaft;
    assert(equip(HS_DRILL_ROSTER)==OKAY && equip(HS_CARGO_TALLY)==OKAY);
    campaign_industry();
    assert(R.site[RED_PIT].units==5 && pit->terrain[y+1u][x]==7 && HRS.crew[RED_PIT].wages==2);
    puts("Matched away shift: 3 ore, 4 with Drill Roster, 5 with its crane combination. Payroll $2 each.");
}

static void plan(void)
{
    setup();
    post(HOME_PIT);
    R.active=HOME_PIT;
    world_init(R.seed);
    memset(&mine_sim,0,sizeof mine_sim);
    mine_sim.cash=80;
    mine_sim.seed=R.seed;
    mine_sim.tech=TECH_HEAVY_DRILL;
    mine_sim.lift.hp=20;
    mine_sim.machine_count=2;
    mine_sim.machines[0]=(SimMachine){.kind=B_BOILER,.hp=8};
    mine_sim.machines[1]=(SimMachine){.kind=B_CRANE,.hp=8};
    HRS.crew[HOME_PIT].hands=1;
    hours_fuel_init(HOME_PIT);
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_FIRST_LEVEL_Y+2u*WORLD_SINK_STEP;++y)
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x)
            if (world_ore_remaining(x,y)) world_terrain_cells[y+1u][x]=0;
    uint8_t target_x=SHAFT_X+2u,target_y=WORLD_FIRST_LEVEL_Y+WORLD_SINK_STEP;
    assert(!hours_coal(R.seed,target_x,target_y));
    world_terrain_cells[target_y+1u][target_x]=20;

    HoursPlanQuote before,after;
    hours_plan_quote(HOME_PIT,HP_THRIFT,100,&before);
    assert(before.result==HPO_PROGRESS && before.work==B_SINK && before.target_x==target_x);
    assert(equip(HS_SECOND_SURVEY)==OKAY);
    hours_plan_quote(HOME_PIT,HP_THRIFT,100,&after);
    assert(after.result==before.result && after.work==before.work && after.target_x==before.target_x);
    assert(after.target_y==before.target_y && after.cost+2u==before.cost);
    printf("Matched shaft plan quote: $%u before Second Survey, $%u with it.\n",before.cost,after.cost);
}

static unsigned width(const char *s)
{
    unsigned n=0;
    while (*s) {
        if (!strncmp(s,"[i]",3)) { n+=8; s+=3; }
        else {
            assert(*s>=32 && (size_t)(*s-32)<sizeof advance);
            n+=advance[*s++-32];
        }
    }
    return n ? n-1u : 0;
}

static void card(void)
{
    assert(!U.invalid && U.choices<=8);
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]<17u && U.style[U.row[i]]==4);
        assert(!i || U.row[i]>U.row[i-1u]);
    }
    for (uint8_t y=0;y<17;++y) {
        unsigned pixels=width(U.line[y]);
        if (pixels>(U.style[y]==4u ? 138u : 150u))
            fprintf(stderr,"Row %u is %u px: %s\n",y,pixels,U.line[y]);
        assert(pixels<=(U.style[y]==4u ? 138u : 150u));
        if (pixels>widest) widest=pixels;
        if (U.style[y]==4u && pixels>option_width) option_width=pixels;
    }
    ++cards;
}

static void pages(void)
{
    for (uint8_t state=0;state<5u;++state) {
        setup();
        R.officer[0].trade=HV_WARD;
        HRS.leader[0].rank=state==0 ? 0 : 2;
        HRS.leader[0].xp=state==1 ? 0 : 48;
        if (state==2) memset(HRS.science,0,sizeof HRS.science);
        if (state==4) {
            assert(equip(HS_PETITION_DOCKET)==OKAY);
            assert(equip(HS_WAGE_BOOK)==OKAY);
        }
        Realm before=R;
        for (uint8_t tab=0;tab<2u;++tab) {
            for (uint8_t leaf=0;leaf<2u;++leaf) {
                memset(&U,0,sizeof U);
                U.tab=tab; U.leaf=leaf;
                hours_page_tactics();
                uint8_t manuals=0;
                for (uint8_t i=0;i<U.choices;++i)
                    manuals+=U.opcode[i]==PG_MANUAL;
                assert(manuals==(state==4 ? 4u : 3u));
                card();
            }
        }
        for (uint8_t skill=0;skill<=HS_CLEAR_DRILL;++skill) {
            memset(&U,0,sizeof U);
            hours_talent_review(ACT_POLICY,skill);
            card();
            memset(&U,0,sizeof U);
            hours_skill_article(skill);
            card();
        }
        assert(memcmp(&before,&R,sizeof R)==0);
    }
    printf("%u cards, widest %u px, widest option %u px.\n",cards,widest,option_width);
}

int main(void)
{
    earning();
    decisions();
    ore();
    plan();
    pages();
    return 0;
}
