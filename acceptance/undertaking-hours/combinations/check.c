#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "hours/cases.h"
#include "hours/engineering.h"
#include "hours/fuel.h"
#include "hours/leaders.h"
#include "hours/loyalty.h"
#include "hours/market.h"
#include "hours/orders.h"
#include "hours/regional.h"
#include "hours/research.h"
#include "hours/risk.h"
#include "hours/security.h"
#include "hours/standing.h"
#include "hours/talents.h"
#include "hours/workers.h"
#include "rail.h"
#include "streets.h"

Album album;

enum { DEED=0x51a7 };

static void sign_order(uint8_t code, uint8_t arg)
{
    uint8_t result=campaign_act(code,arg);
    if (result!=OKAY)
        fprintf(stderr,"Action %u, argument %u refused with %u (shift %u, quarter %u)\n",
                code,arg,result,R.turn,HRS.quarter);
    assert(result==OKAY);
}

static void refusal(uint8_t code, uint8_t arg, uint8_t result)
{
    Realm before=R;
    assert(campaign_act(code,arg)==result);
    assert(!memcmp(&before,&R,sizeof R));
}

static void at(uint8_t place)
{
    R.where=place;
    R.home=R.focus=R.posts[place];
}

static void opening(void)
{
    memset(&house,0,sizeof house);
    sim_init(DEED);
    campaign_start(DEED);
    campaign_ready();
    house.condition=WORKING;
    R.looking=0;
    R.cash=3000;
    R.site[HOME_PIT].timer=245;
    HRS.crew[HOME_PIT].hands=0;
    memset(HRS.crew[HOME_PIT].assigned,0,sizeof HRS.crew[HOME_PIT].assigned);
    hours_crew_fetch(HOME_PIT);
}

static void study(uint8_t tech, uint8_t rank)
{
    while (hours_level(tech)<rank) {
        uint8_t gate=hours_research_prereq(tech);
        if (gate!=NONE) study(gate,hours_research_minimum(tech));
        uint8_t before=hours_level(tech), fee=hours_research_cost(tech);
        uint16_t expenses=R.expenses;
        sign_order(ACT_RESEARCH,tech);
        assert(hours_level(tech)==before+1u);
        assert(R.act_cost==fee && R.expenses==expenses+fee);
    }
}

static uint8_t officer(uint8_t identity, uint8_t rank)
{
    sign_order(ACT_RECRUIT,identity);
    uint8_t slot=hours_candidate_seat(identity);
    assert(slot<STAFF);
    /* Mature-company fixture. Recruit, promotion and posting still use
     * the signed action path. Earned service itself is tested below. */
    HRS.leader[slot].xp=48;
    for (uint8_t n=0;n<rank;++n) sign_order(ACT_RANK,slot);
    return slot;
}

static void post(uint8_t slot, uint8_t holding)
{
    sign_order(ACT_ASSIGN,HOURS_ASSIGN(holding,slot+1u));
}

static void office(uint8_t slot, uint8_t role)
{
    sign_order(ACT_OFFICE,(role<<4)|(slot+1u));
}

static void equip(uint8_t slot, uint8_t skill)
{
    uint16_t turn=R.turn;
    uint8_t quarter=HRS.quarter;
    uint8_t other_slot=skill<HS_OPEN_BOOKS;
    uint8_t kept=hours_skill_selected(slot,other_slot);
    sign_order(ACT_POLICY,HOURS_KIT_ARG(slot,skill));
    assert(R.turn==turn+(quarter==3u) && HRS.quarter==(quarter+1u)%4u);
    assert(hours_skill_selected(slot,other_slot)==kept);
    refusal(ACT_POLICY,HOURS_KIT_ARG(slot,skill),ALREADY);
}

static void lease(uint8_t holding)
{
    at(holding>=DISTRICT ? CITY : holding);
    sign_order(ACT_BUY,holding);
    R.site[holding].timer=220;
}

static unsigned draws(uint8_t site, uint8_t hazard)
{
    Realm before=R;
    uint16_t seeds[HOURS_CHANCES]={0};
    unsigned filled=0, count=0;
    for (uint16_t seed=1;filled<HOURS_CHANCES;++seed) {
        assert(seed);
        R.rng=seed;
        uint8_t ticket=campaign_random(HOURS_CHANCES);
        if (!seeds[ticket]) {
            seeds[ticket]=seed;
            ++filled;
        }
    }
    for (uint8_t ticket=0;ticket<HOURS_CHANCES;++ticket) {
        R=before;
        R.rng=seeds[ticket];
        hours_clear_risk(site);
        uint8_t force=hours_incident(site,0);
        if (force!=HOURS_QUIET && hours_hazard(site,0)==hazard) ++count;
    }
    R=before;
    assert(count==hours_risk(site,hazard));
    return count;
}

static uint8_t first_cut(uint8_t extraction)
{
    opening();
    study(HX_EXTRACTION,extraction);
    HRS.quarter=0;
    sign_order(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,HOURS_CREW_HIRE));
    sign_order(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,2));
    assert(!mine_sim.extracted && hours_staffed(HOME_PIT,2));
    R.looking=1;
    for (uint8_t elapsed=1;elapsed<40u;++elapsed) {
        sim_tick_with_services(1,1,1);
        if (mine_sim.extracted) return elapsed;
    }
    assert(!"A staffed starter drill never cut");
    return 0;
}

static void engineering(void)
{
    const uint8_t no_patent=first_cut(0), extraction=first_cut(2);
    assert(no_patent==extraction+2u);
    opening();
    uint8_t apprentice=officer(0,2);
    refusal(ACT_POLICY,HOURS_KIT_ARG(apprentice,HS_DRILL_ROSTER),NEED_TECH);
    unsigned ore[3], dark[3];
    for (uint8_t choice=0;choice<3u;++choice) {
        opening();
        study(HX_EXTRACTION,2);
        study(HX_VENTILATION,1);
        uint8_t slot=officer(0,2);
        post(slot,HOME_PIT);
        HRS.quarter=0;
        sign_order(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,HOURS_CREW_HIRE));
        sign_order(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,2));
        HRS.quarter=0;
        if (choice) {
            equip(slot,HS_DRILL_ROSTER);
            if (choice==2u) equip(slot,HS_LAMP_ROUND);
        }
        assert(hours_skill_selected(slot,0)==(choice==2u ? HS_LAMP_ROUND :
                    choice==1u ? HS_DRILL_ROSTER : HS_EMPTY));
        at(CITY);
        R.agitation=64u;
        SimMachine *drill=&mine_sim.machines[2];
        assert(hours_staffed(HOME_PIT,2));
        uint8_t seam=world_ore_remaining(drill->x,drill->y);
        assert(seam>=5u && !hours_coal(R.seed,drill->x,drill->y));
        dark[choice]=draws(HOME_PIT,HZ_DARK);
        unsigned wages=mine_sim.wages_paid;
        sign_order(ACT_WAIT,1);
        ore[choice]=R.site[HOME_PIT].units;
        assert(world_ore_remaining(drill->x,drill->y)+ore[choice]==seam);
        assert(mine_sim.wages_paid==wages+2u && HRS.crew[HOME_PIT].wages==2u);
    }
    assert(ore[1]==ore[0]+1u && ore[2]==ore[0]);
    assert(dark[2]+6u==dark[0] && dark[1]==dark[0]);
    printf("Engineering | first cut %u -> %u ticks; no Order/Roster/Lamp: ore %u/%u/%u, Darkness %u/%u/%u of 64\n",
           no_patent,extraction,ore[0],ore[1],ore[2],dark[0],dark[1],dark[2]);
}

static void workings(void)
{
    unsigned costs[3], force[3], caps[3];
    uint16_t incident_seed=0;
    for (uint8_t choice=0;choice<3u;++choice) {
        opening();
        study(HX_SURVEY,choice ? 2u : 0u);
        study(HX_GUNNERY,2);
        uint8_t slot=officer(0,2);
        post(slot,HOME_PIT);
        sign_order(ACT_CREW,HOURS_CREW_ARG(HOME_PIT,HOURS_CREW_HIRE));
        /* The available hand is reserved for the new rig. */
        HRS.quarter=0;
        equip(slot,HS_HIRED_GUARD);
        if (choice==2u) equip(slot,HS_SECOND_SURVEY);
        R.agitation=56u;
        for (uint16_t seed=incident_seed ? incident_seed : 1u;;++seed) {
            Realm before=R;
            R.rng=seed;
            uint8_t attack=hours_incident(HOME_PIT,0);
            R=before;
            if (attack!=HOURS_QUIET && attack) {
                assert(!incident_seed || seed==incident_seed);
                incident_seed=seed;
                force[choice]=attack;
                break;
            }
            assert(!incident_seed && seed<1024u);
        }
        caps[choice]=hours_plan_cap(HP_FUEL);
        HoursPlanQuote quote;
        hours_plan_quote(HOME_PIT,HP_FUEL,caps[choice],&quote);
        assert(quote.result==HPO_PROGRESS && quote.work==B_SINK);
        HRS.quarter=0;
        sign_order(ACT_PLAN,HOURS_PLAN_ARG(HOME_PIT,HP_FUEL));
        uint16_t expenses=R.expenses;
        sign_order(ACT_WAIT,1);
        assert(HRS.plan[HOME_PIT].spent==quote.cost && R.expenses==expenses+quote.cost);
        costs[choice]=quote.cost;
    }
    assert(costs[0]==costs[1]+2u && costs[1]==costs[2]+2u);
    assert(caps[0]+4u==caps[1] && caps[1]==caps[2]);
    assert(force[0]==force[1] && force[1]+1u==force[2]);
    printf("Workings | Survey 0+Guard/II+Guard/II+Second Survey: shaft $%u/$%u/$%u, force %u/%u/%u; cap $%u -> $%u\n",
           costs[0],costs[1],costs[2],force[0],force[1],force[2],caps[0],caps[1]);
}

static void industry(void)
{
    opening();
    lease(RELAY);
    at(CITY);
    uint8_t slot=officer(1,2);
    post(slot,RELAY);
    study(HX_LOGISTICS,2);
    study(HX_GUNNERY,2);
    R.inventory[GLASS]=2u;
    R.turn=18u;
    HoursPortQuote q;
    hours_region_quote(0,1,&q);
    sign_order(ACT_CONNECT,rail_pair(CITY,RELAY));
    sign_order(ACT_CONNECT,rail_pair(RELAY,q.station));
    sign_order(ACT_CONNECT,rail_pair(CITY,q.station));
    /* Hold the market book still between the fitting and its matched
     * alternative. Both rent and freight signatures run the real clock. */
    HRS.quarter=0;
    sign_order(ACT_BUREAU,HOURS_FIT_ARG(RELAY,HG_CRANE));
    hours_region_quote(0,1,&q);
    assert(q.result==OKAY && q.logistics==4u && q.fee==7u);
    Realm shared=R;
    unsigned fee[2], net[2], rent[2], force[2];
    uint16_t incident_seed=0;
    for (uint8_t choice=0;choice<2u;++choice) {
        R=shared;
        equip(slot,choice ? HS_CARGO_TALLY : HS_HIRED_GUARD);
        hours_region_quote(0,1,&q);
        assert(q.result==OKAY && q.logistics==4u);
        HoursPortQuote express;
        hours_region_quote(0,0,&express);
        assert(express.result==OKAY);
        net[choice]=q.gross-q.fee;
        fee[choice]=q.fee;
        R.heat=10u;
        Realm before=R;
        for (uint16_t seed=incident_seed ? incident_seed : 1u;;++seed) {
            R=before;
            R.rng=seed;
            uint8_t attack=hours_incident(RELAY,0);
            if (attack!=HOURS_QUIET && attack) {
                assert(!incident_seed || seed==incident_seed);
                incident_seed=seed;
                force[choice]=attack;
                break;
            }
            assert(!incident_seed && seed<1024u);
        }
        R=before;
        unsigned goods=R.inventory[q.good];
        assert(net[choice]+(choice ? 3u : 7u)==express.gross-express.fee);
        sign_order(ACT_PORT,HOURS_PORT_ARG(0,1,q.station));
        assert(R.act_good==q.good && R.act_cost==q.fee && R.act_value==q.gross);
        assert(R.inventory[q.good]+HOURS_PORT_LOT==goods);
        rent[choice]=R.site[RELAY].gross;
    }
    assert(fee[0]==7u && fee[1]==3u && net[1]==net[0]+4u);
    assert(rent[1]==rent[0]+2u && force[0]+1u==force[1]);
    printf("Industry | Hired Guard/Cargo Tally: transfer $%u/$%u, net $%u/$%u, shift rent $%u/$%u, force %u/%u\n",
           fee[0],fee[1],net[0],net[1],rent[0],rent[1],force[0],force[1]);
}

static void capital(void)
{
    unsigned repair[3], corruption[3];
    for (uint8_t choice=0;choice<3u;++choice) {
        opening();
        lease(RELAY);
        lease(DISTRICT);
        uint8_t slot=officer(3,2);
        post(slot,RELAY);
        office(slot,HO_PURSE);
        study(HX_ACCOUNTING,choice ? 2u : 1u);
        HRS.quarter=0;
        equip(slot,HS_OPEN_BOOKS);
        if (choice==2u) equip(slot,HS_WAGE_BOOK);
        HRS.leader[slot].corruption=30u;
        R.site[DISTRICT].fault=RUIN;
        R.site[DISTRICT].strength=4u;
        R.site[RELAY].fault=STRIKE;
        R.crisis=1;
        R.clock=20u;
        R.debt=10u;
        R.deadline=0;
        repair[choice]=campaign_bill(DISTRICT);
        HRS.quarter=3;
        uint16_t before=R.expenses, turn=R.turn;
        sign_order(ACT_REPAIR,DISTRICT);
        assert(R.act_cost==repair[choice] && R.expenses==before+repair[choice]);
        assert(R.turn==turn+1u && !HRS.quarter);
        assert(!R.site[DISTRICT].fault);
        corruption[choice]=HRS.leader[slot].corruption;
    }
    assert(repair[0]==10u && repair[1]==9u && repair[2]==8u);
    assert(corruption[1]<corruption[2]);
    printf("Capital | I+Open Books/II+Open Books/II+Wage Book: bill $%u/$%u/$%u, corruption %u/%u/%u\n",
           repair[0],repair[1],repair[2],corruption[0],corruption[1],corruption[2]);
}

static void service(void)
{
    unsigned xp[3], loyalty[3], corruption[3];
    for (uint8_t choice=0;choice<3u;++choice) {
        opening();
        lease(RED_PIT);
        lease(DEEP_PIT);
        lease(DEPOT_YARD);
        at(CITY);
        uint8_t slot=officer(3,1);
        post(slot,DEPOT_YARD);
        study(HX_ACCOUNTING,1);
        study(HX_MENTORING,choice ? 2u : 1u);
        study(HX_DISCIPLINE,2);
        HRS.quarter=0;
        equip(slot,HS_OPEN_BOOKS);
        if (choice==2u) equip(slot,HS_SHARED_TABLE);
        HRS.leader[slot].xp=48u;
        HRS.leader[slot].loyalty=74u;
        HRS.leader[slot].corruption=32u;
        R.site[DEPOT_YARD].rank=2u;
        R.crisis=1;
        R.clock=20u;
        R.debt=10u;
        R.deadline=0;
        sign_order(ACT_WAIT,1);
        assert(R.site[DEPOT_YARD].gross==6u);
        xp[choice]=HRS.leader[slot].xp;
        loyalty[choice]=HRS.leader[slot].loyalty;
        corruption[choice]=HRS.leader[slot].corruption;
    }
    assert(xp[0]==50u && xp[1]==51u && xp[2]==51u);
    assert(loyalty[1]==73u && loyalty[2]==75u);
    assert(corruption[1]==33u && corruption[2]==35u);
    printf("Service | Mentoring I+Open Books/II+Open Books/II+Shared Table: XP %u/%u/%u, loyalty %u/%u/%u, corruption %u/%u/%u\n",
           xp[0],xp[1],xp[2],loyalty[0],loyalty[1],loyalty[2],corruption[0],corruption[1],corruption[2]);
}

static void state(void)
{
    unsigned crime[3], gain[3], observed[3];
    uint16_t incident_seed=0;
    for (uint8_t choice=0;choice<3u;++choice) {
        opening();
        lease(DISTRICT);
        uint8_t slot=officer(3,2);
        post(slot,DISTRICT);
        office(slot,HO_VOICE);
        study(HX_WATCH,choice ? 2u : 1u);
        study(HX_PATRONAGE,2);
        HRS.quarter=0;
        equip(slot,HS_NIGHT_WATCH);
        if (choice==2u) equip(slot,HS_PETITION_DOCKET);
        R.heat=8u;
        HRS.standing[HF_UNION]=48u;
        HRS.quarter=3;
        R.site[DISTRICT].timer=1u;
        crime[choice]=draws(DISTRICT,HZ_CRIME);
        HoursFavour quote;
        hours_favour_quote(HF_UNION,&quote);
        assert(quote.result==OKAY && quote.cash==8u);
        uint8_t before=hours_standing(HF_UNION);
        uint8_t leverage=R.leverage;
        if (!choice) {
            uint8_t first=0;
            for (uint8_t h=0;h<HZ_CRIME;++h) first+=hours_risk(DISTRICT,h);
            for (uint16_t seed=1;!incident_seed;++seed) {
                assert(seed);
                R.rng=seed;
                campaign_random(7u); /* Reset incident timer. */
                if (campaign_random(HOURS_CHANCES)==first+7u) incident_seed=seed;
            }
        }
        hours_clear_risk(DISTRICT);
        R.rng=incident_seed;
        uint16_t turn=R.turn;
        sign_order(ACT_FAVOUR,HF_UNION);
        gain[choice]=hours_standing(HF_UNION)-before;
        observed[choice]=hours_hazard(DISTRICT,0)==HZ_CRIME;
        assert(R.act_value==gain[choice] && R.act_cost==8u && !HRS.quarter);
        assert(R.turn==turn+1u);
        assert(hours_standing(HF_UNION)==quote.after);
        assert((hours_standing(HF_UNION)>=HF_ALLIED_AT)==(choice==2u));
        assert(R.leverage==leverage+(choice==2u));
        refusal(ACT_FAVOUR,HF_UNION,NOT_READY);
    }
    assert(crime[0]==crime[1]+2u && crime[2]==crime[1]+3u);
    assert(gain[0]==16u && gain[1]==16u && gain[2]==17u);
    assert(observed[0] && !observed[1] && observed[2]);
    printf("State | Watch I+Night Watch/II+Night Watch/II+Petition Docket: Crime %u/%u/%u of 64, matched Crime occurred %u/%u/%u, Union standing +%u/+%u/+%u\n",
           crime[0],crime[1],crime[2],observed[0],observed[1],observed[2],gain[0],gain[1],gain[2]);
}

#include "ranks.inc"

int main(void)
{
    engineering();
    workings();
    industry();
    capital();
    service();
    state();
    rank_consumers();
    return 0;
}
