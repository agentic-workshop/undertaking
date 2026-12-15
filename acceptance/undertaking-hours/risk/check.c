#include "album.h"
#include "hours/leaders.h"
#include "hours/risk.h"
#include "hours/security.h"
#include "hours/talents.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Realm realm;
Album album;
House house;
HouseVideo house_video;
Claim claims[PITS];
SimState mine_sim;
uint8_t world_terrain_cells[WORLD_H][WORLD_W];

#define v house_video
#define HOUSE_LETTERPRESS_MARKS
#include "face.h"
#include "letterpress.h"

/* Hold the economic environment constant and replay exact bounded draws.
 * The risk, works, gear, shift incident, and mail code are linked as shipped. */
static uint8_t draws[3], fed, read_count, delay, latest_event, latest_fee;

static void script(uint8_t a,uint8_t b,uint8_t c,uint8_t count)
{
    draws[0]=a; draws[1]=b; draws[2]=c;
    fed=count;
    read_count=0;
}

uint8_t campaign_random(uint8_t bound)
{
    assert(read_count<fed && draws[read_count]<bound);
    return draws[read_count++];
}

uint8_t campaign_distance(uint8_t a,uint8_t b) { return a>b ? a-b : b-a; }
uint8_t campaign_delay(uint8_t site) { (void)site; return delay; }
uint8_t campaign_cost(uint8_t id) { return 12u+8u*R.site[id].rank; }
uint8_t campaign_enough(uint16_t cost) { return R.cash>=cost; }
void campaign_pay(uint16_t cost) { assert(R.cash>=cost); R.cash-=cost; R.expenses+=cost; }
void campaign_gain(uint16_t value) { R.cash+=value; }
uint16_t campaign_total(uint16_t a,uint16_t b) { return b>UINT16_MAX-a ? UINT16_MAX : a+b; }
void campaign_record(uint8_t event,uint8_t site,uint8_t value)
{
    assert(site<TITLES);
    latest_event=event; latest_fee=value;
}

uint8_t campaign_ability(uint8_t slot,uint8_t site)
{
    return hours_leader_filed(slot,site)*(R.officer[slot].dead==ALIVE);
}

uint8_t campaign_grade(uint8_t id)
{
    uint8_t steward=R.site[id].officer;
    return steward ? campaign_ability(steward-1u,id) : 0;
}

uint8_t hours_level(uint8_t tech) { assert(tech<HX_TOTAL); return HRS.science[tech]; }
uint8_t hours_standing(uint8_t faction) { assert(faction<HOURS_FACTIONS); return HRS.standing[faction]; }
/* This isolated risk matrix has no office sponsors. The joint-article
 * fixture runs the same forecast with both active and suspended terms. */
uint8_t hours_active_article(uint8_t filed) { (void)filed; assert(!HRS.article); return 0; }
int8_t hours_article_terms(uint8_t article,uint8_t hazard)
{ (void)hazard; assert(!article); return 0; }
uint8_t hours_leader_filed(uint8_t slot,uint8_t site)
{
    (void)site;
    assert(slot<STAFF);
    return R.officer[slot].dead==DEAD ? 0 : R.officer[slot].grade;
}

uint8_t hours_leader_vocation(uint8_t slot) { return R.officer[slot].trade; }
uint8_t hours_expected_talent(uint8_t slot,uint8_t site,uint8_t skill)
{
    (void)site;
    return R.officer[slot].dead!=DEAD && HRS.kit[slot]==skill ? 1 : 0;
}

uint8_t hours_post_talent(uint8_t site,uint8_t skill)
{
    uint8_t slot=R.site[site].officer;
    return slot && !R.officer[slot-1u].dead ? hours_expected_talent(slot-1u,site,skill) : 0;
}

uint8_t hours_office_filed(uint8_t office)
{
    uint8_t slot=HRS.office[office];
    return slot && R.officer[slot-1u].dead!=DEAD ? slot : 0;
}

uint8_t hours_office(uint8_t office)
{
    uint8_t slot=hours_office_filed(office);
    return slot && !R.officer[slot-1u].dead ? slot : 0;
}

uint8_t hours_staffed(uint8_t pit,uint8_t index)
{ return (HRS.crew[pit].assigned[0]>>index)&1u; }
uint8_t hours_crew_pay(uint8_t pit)
{ return HRS.crew[pit].hands ? HRS.crew[pit].hands+1u : 0; }
uint8_t hours_coal(uint16_t seed,uint8_t x,uint8_t y)
{ (void)seed; (void)x; (void)y; return 0; }
uint8_t hours_is_shaw(uint8_t officer) { return officer==1u; }
void hours_leader_lost(uint8_t slot) { assert(R.officer[slot].dead==DEAD); }
void hours_leader_service(uint8_t slot,uint8_t site,uint8_t amount)
{ (void)slot; (void)site; (void)amount; }

static void reset(void)
{
    memset(&R,0,sizeof R);
    memset(&U,0,sizeof U);
    memset(&mine_sim,0,sizeof mine_sim);
    memset(&house,0,sizeof house);
    memset(K,0,sizeof K);
    memset(HRS.standing,50,sizeof HRS.standing);
    for (uint8_t id=0;id<TITLES;++id) R.site[id].owned=1;
    R.where=R.active=HOME_PIT;
    R.posts[CITY]=3;
    mine_sim.lift.hp=mine_sim.lift.max_hp=20;
    delay=latest_event=latest_fee=0;
    R.cash=32;
}

static void sweep(uint8_t id,const char *label)
{
    uint8_t expected[HZ_COUNT], counts[HZ_COUNT+1]={0};
    for (uint8_t h=0;h<HZ_COUNT;++h) expected[h]=hours_risk(id,h);
    uint8_t patrol=R.site[id].patrol;
    for (uint8_t die=0;die<HOURS_CHANCES;++die) {
        R.site[id].patrol=patrol;
        hours_clear_risk(id);
        script(die,0,0,2);
        uint8_t severity=hours_incident(id,0), hazard=hours_hazard(id,0);
        assert(R.site[id].patrol==patrol-(patrol!=0));
        if (severity==HOURS_QUIET) {
            ++counts[HZ_COUNT];
            assert(hazard==NONE && read_count==1);
        } else {
            assert(hazard<HZ_COUNT && severity<=6 && read_count==2);
            ++counts[hazard];
        }
    }
    for (uint8_t h=0;h<HZ_COUNT;++h) assert(counts[h]==expected[h]);
    printf("%-21s %2u %2u %2u %2u   quiet %2u\n",label,
        counts[HZ_DARK],counts[HZ_WILDS],counts[HZ_POLITICS],counts[HZ_CRIME],counts[HZ_COUNT]);
}

static void distribution(void)
{
    static const uint8_t boundaries[]={0,1,8,9,23,24,63,64};
    static const uint8_t ratings[]={0,1,1,2,2,3,3,4};
    static const char *const band_names[]={"Unheard of","Rare","Occasional","Frequent","Constant"};
    for (uint8_t n=0;n<sizeof boundaries;++n) {
        char label[11];
        assert(hours_risk_band(boundaries[n])==ratings[n]);
        hours_risk_text(boundaries[n],label);
        assert(!strcmp(label,band_names[ratings[n]]));
    }

    reset();
    puts("                        D  W  P  C");
    sweep(HOME_PIT,"First pit, bare");
    assert(hours_risk(HOME_PIT,HZ_CRIME)==5); /* Relay guards three tickets. */
    sweep(DEPOT_YARD,"Depot, bare");
    sweep(DISTRICT,"Glassworks, bare");
    assert(!hours_risk(DISTRICT,HZ_WILDS));

    uint8_t dark=hours_risk(HOME_PIT,HZ_DARK), wild=hours_risk(HOME_PIT,HZ_WILDS);
    HRS.gear[HOME_PIT]=HG_LAMPS;
    assert(hours_risk(HOME_PIT,HZ_DARK)==dark-8 && hours_risk(HOME_PIT,HZ_WILDS)==wild+4);
    sweep(HOME_PIT,"Pit, hooded lamps");
    HRS.gear[HOME_PIT]=HG_PLAIN;
    R.site[HOME_PIT].patrol=2;
    sweep(HOME_PIT,"Pit, patrol");
    R.site[HOME_PIT].patrol=2;
    script(63,0,0,1);
    assert(hours_incident(HOME_PIT,0)==HOURS_QUIET && R.site[HOME_PIT].patrol==1);
    HRS.security[HOME_PIT]=1u<<HZ_DARK;
    assert(!hours_risk(HOME_PIT,HZ_DARK));
    sweep(HOME_PIT,"Pit, lasting lamp rail");

    reset();
    R.agitation=100;
    R.crisis=1;
    R.heat=24;
    R.strikes=3;
    sweep(DEEP_PIT,"Deep crisis, crowded");

    reset();
    R.site[RELAY].owned=0;
    R.heat=16;
    HRS.science[HX_WATCH]=5;
    HRS.standing[HF_SEAL]=0;
    uint8_t ward=DISTRICT+3u;
    HRS.security[ward]=(1u<<HZ_DARK)|(1u<<HZ_CRIME);
    assert(hours_risk(ward,HZ_POLITICS)==HOURS_CHANCES);
    sweep(ward,"Seal Court, constant");

    reset();
    HRS.science[HX_VENTILATION]=2;
    HRS.science[HX_WATCH]=1;
    HRS.science[HX_DIPLOMACY]=1;
    assert(hours_risk(HOME_PIT,HZ_DARK)==5);
    assert(hours_risk(HOME_PIT,HZ_CRIME)==3);
    assert(hours_risk(HOME_PIT,HZ_POLITICS)==2);
    HRS.office[HO_LANTERN]=1;
    assert(hours_risk(HOME_PIT,HZ_DARK)==3);
    HRS.office[HO_LANTERN]=0;
    R.site[HOME_PIT].patrol=2;
    HRS.science[HX_GUNNERY]=1;
    assert(hours_risk(RED_PIT,HZ_WILDS)==13); /* Gunnery needs a patrol at that holding. */

    reset();
    HRS.science[HX_VENTILATION]=1;
    assert(hours_risk(HOME_PIT,HZ_DARK)==7 && hours_risk(HOME_PIT,HZ_WILDS)==7);
    sweep(HOME_PIT,"Equal Dark/Wilds");
}

static void severity(void)
{
    for (uint8_t guard=0;guard<2;++guard) {
        reset();
        Holding *h=&R.site[HOME_PIT];
        h->officer=1;
        R.officer[0].hired=1;
        R.officer[0].grade=2;
        R.officer[0].trade=HV_MINE;
        HRS.kit[0]=guard ? HS_HIRED_GUARD : 0;
        mine_sim.cash=30;
        mine_sim.machine_count=3;
        HRS.crew[0].hands=2;
        HRS.crew[0].assigned[0]=3;
        HRS.crew[0].bunker=1;
        mine_sim.machines[2].kind=B_BOILER;
        mine_sim.machines[2].hp=10;
        mine_sim.machines[0].kind=B_TURRET;
        mine_sim.machines[1].kind=B_ARC;
        mine_sim.machines[0].hp=mine_sim.machines[1].hp=10;
        assert(hours_risk(HOME_PIT,HZ_WILDS)>0);
        script(0,hours_risk(HOME_PIT,HZ_DARK),2,3);
        campaign_incident(HOME_PIT);
        assert(!h->fault && hours_hazard(HOME_PIT,0)==HZ_WILDS);
        if (guard) assert(h->last==EV_GUARD && !h->charge && mine_sim.cash==30);
        else assert(h->last==EV_FIX && h->charge==5 && mine_sim.cash==25);
    }
    puts("Two staffed towers plus Hired Guard: same encounter, $5 repair becomes guarded");
    for (uint8_t test=0;test<7;++test) {
        reset();
        mine_sim.cash=test==3 ? 1 : 30;
        mine_sim.debt=test==4;
        mine_sim.machine_count=2;
        mine_sim.machines[0].kind=B_TURRET;
        mine_sim.machines[0].hp=10;
        mine_sim.machines[1].kind=B_BOILER;
        mine_sim.machines[1].hp=test!=5;
        mine_sim.machines[1].timer=test==1;
        HRS.crew[0].hands=1;
        HRS.crew[0].assigned[0]=test!=6;
        HRS.crew[0].bunker=test!=1 && test!=2;
        script(0,hours_risk(HOME_PIT,HZ_DARK),0,3);
        campaign_incident(HOME_PIT);
        assert(R.site[0].last==(test<2 ? EV_GUARD : EV_ESCALATE));
    }
    puts("The watch guards with stock or residual heat. Cold, unpaid, broken and vacant each lose cover.");
}

static void reports(void)
{
    reset();
    Holding *h=&R.site[HOME_PIT];
    R.where=CITY;
    delay=2;
    R.turn=10;
    R.agitation=28;
    R.officer[0].grade=5;
    R.officer[0].hired=1;
    h->officer=1;
    mine_sim.cash=19;
    mine_sim.machine_count=1;
    mine_sim.machines[0].kind=B_BOILER;
    mine_sim.machines[0].hp=10;

    script(0,0,4,3);
    campaign_incident(HOME_PIT);
    assert(read_count==3 && !h->fault && h->last==EV_FIX && h->charge==13);
    assert(mine_sim.cash==6 && mine_sim.spent==13 && h->cost==13);
    assert(hours_hazard(HOME_PIT,0)==HZ_DARK && hours_hazard(HOME_PIT,1)==NONE);
    campaign_report(HOME_PIT,0);
    assert(h->due==2 && h->letter.tick==10 && !h->known.tick);
    assert(!latest_event && hours_hazard(HOME_PIT,1)==NONE);
    R.turn=12; h->due=1;
    campaign_deliver(HOME_PIT);
    assert(h->known.tick==10 && h->known.incident==EV_FIX && latest_event==EV_FIX && latest_fee==13);
    assert(hours_hazard(HOME_PIT,1)==HZ_DARK);

    R.turn=13; h->timer=0;
    mine_sim.cash=18;
    assert(hours_risk(HOME_PIT,HZ_WILDS)>0);
    script(0,hours_risk(HOME_PIT,HZ_DARK),4,3);
    campaign_incident(HOME_PIT);
    assert(h->fault==RAID && h->last==EV_ESCALATE && h->charge==13);
    assert(mine_sim.cash==18 && !mine_sim.machines[0].hp);
    assert(hours_hazard(HOME_PIT,0)==HZ_WILDS && hours_hazard(HOME_PIT,1)==HZ_DARK);
    campaign_report(HOME_PIT,0);
    assert(h->letter.tick==13 && h->known.tick==10 && hours_hazard(HOME_PIT,1)==HZ_DARK);
    R.turn=15; h->due=1;
    campaign_deliver(HOME_PIT);
    assert(latest_event==EV_ESCALATE && h->known.tick==13 && hours_hazard(HOME_PIT,1)==HZ_WILDS);

    HoursCover cover;
    uint8_t filed[HZ_COUNT], pending[HZ_COUNT];
    HRS.kit[0]=HS_LAMP_ROUND;
    h->patrol=2;
    hours_cover(HOME_PIT,1,&cover);
    assert(!cover.patrol);
    hours_forecast(HOME_PIT,&cover,filed);
    for (uint8_t shift=0;shift<5;++shift) { ++R.turn; campaign_incident(HOME_PIT); }
    assert(h->last==EV_KILLED && R.officer[0].dead==UNREPORTED);
    h->patrol=1; /* A private result must not change the remote quote. */
    hours_cover(HOME_PIT,1,&cover);
    hours_forecast(HOME_PIT,&cover,pending);
    assert(!memcmp(filed,pending,sizeof filed));
    campaign_report(HOME_PIT,0);
    assert(h->known.officer==1 && hours_hazard(HOME_PIT,1)==HZ_WILDS);
    R.turn=22; h->due=1;
    campaign_deliver(HOME_PIT);
    assert(!h->officer && !h->known.officer && latest_event==EV_KILLED);
    assert(R.officer[0].dead==DEAD && hours_hazard(HOME_PIT,1)==NONE);
    puts("Dated mail: paid $13, declined at $1 under reserve, death disclosed on receipt");
}

static void layout(void)
{
    reset();
    for (uint8_t site=0;site<TITLES;++site) {
        for (uint8_t h=0;h<=HZ_COUNT;++h) {
            memset(&U,0,sizeof U);
            U.ref=site;
            U.tab=h!=HZ_COUNT;
            U.leaf=h;
            R.where=site<DISTRICT ? site : CITY;
            R.site[site].timer=255;
            R.site[site].known.tick=65535;
            HRS.threat[site]=(HZ_POLITICS+1u)*25u;
            hours_page_risk();
            assert(!U.invalid && U.choices<=sizeof U.row);
            for (uint8_t row=0;row<18;++row) {
                uint8_t width=measure(U.line[row]);
                uint8_t cap=U.style[row]==4 ? 138 : 150;
                if (width>cap) fprintf(stderr,"site %u tab %u leaf %u row %u: %u > %u '%s'\n",
                    site,U.tab,U.leaf,row,width,cap,U.line[row]);
                assert(width<=cap);
            }
        }
    }
    puts("Native font widths: 45 forecast and defence compositions");
}

int main(void)
{
    distribution();
    severity();
    reports();
    layout();
    return 0;
}
