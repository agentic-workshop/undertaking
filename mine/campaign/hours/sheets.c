#include "type.h"
#include "sheets.h"
#include "leaders.h"
#include "risk.h"
#include "security.h"
#include "talents.h"
#include "workers.h"
#include "condition.h"
#include "geology.h"

static const char *const tab_names[]={"State","Work","Risk","Orders"};
static const char *const hazards[]={"[i] Darkness ","[i] Wilds ","[i] Politics ","[i] Crime "};
static const char *const fittings[]={"Plain fitting","Loading crane","Hooded lamps","Lock boxes"};

static uint8_t nearby(uint8_t id)
{
    return !R.travelling && R.where==(id<DISTRICT ? id : CITY);
}

static void reading(uint8_t y,uint8_t topic,const char *label,uint16_t value)
{
    option(y,PG_MANUAL,topic,label);
    num(y,value);
}

static void amount(uint8_t y,uint8_t topic,const char *label,uint16_t value)
{
    option(y,PG_MANUAL,topic,label);
    money(y,value);
}

static void age(uint8_t y,uint8_t id)
{
    uint16_t tick=R.site[id].known.tick;
    reading(y,HI_MAIL,"[i] Report age ",R.turn>=tick ? R.turn-tick : 0u);
    add(y," shifts");
}

static void person_link(uint8_t y,uint8_t seat,const char *caption)
{
    char name[HOURS_NAME_LENGTH];
    if (seat && seat<=STAFF && R.officer[seat-1u].hired && R.officer[seat-1u].dead!=DEAD) {
        hours_name(seat-1u,name);
        option(y,PG_SHEET,SHEET_PERSON+seat-1u,caption);
        add(y,name);
    } else {
        row(y,caption);
        add(y,"Vacant");
    }
}

static uint8_t steward(uint8_t id)
{
    return nearby(id) ? R.site[id].officer : R.site[id].known.officer;
}

static uint8_t condition(uint8_t id)
{
    return nearby(id) ? R.site[id].fault : R.site[id].known.fault;
}

static void site_link(uint8_t y,uint8_t id,const char *name)
{
    option(y,PG_SHEET,SHEET_SITE+id,name);
}

static void site_state(uint8_t id)
{
    const Holding *h=&R.site[id];
    if (!h->owned) {
        gold(4,"Lease available");
        amount(6,HI_LEASE,"[i] Lease price ",campaign_price(id));
        option(10,OP_ATLAS,id<DISTRICT ? id : CITY,"Find on the map");
        return;
    }
    uint8_t fault=condition(id);
    uint8_t station=NONE;
    uint8_t state=id<PITS && nearby(id) ? hours_rig_check(id,&station) : fault;
    gold(4,nearby(id) ? "At the site" : "From the last report");
    option(5,PG_MANUAL,HI_REPAIR,"[i] Condition ");
    add(5,rig_caption(state));
    if (state>=HP_NO_RIG && station!=NONE) {
        const SimMachine *m=&mine_sim.machines[station];
        uint8_t coal=hours_coal(mine_sim.seed,m->x,m->y);
        uint8_t n=world_terrain_cells[m->y+1u][m->x];
        option(6,PG_MANUAL,coal ? HI_COAL : HI_ORE,coal ? "[i] Coal below " : "[i] Ore below ");
        num(6,n<WORLD_CELL_FLOOR ? n : 0);
        add(6,"  at "); num(6,m->x); add(6,","); num(6,m->y);
    }
    age(7,id);
    if (fault && fault!=DRY)
        reading(8,HI_HAZARD,"[i] Severity ",nearby(id) ? h->strength : h->known.strength);
    else if (state==HP_BROKEN) option(8,OP_ENTER,station+1u,"Go to broken machine");
    else if (state==HP_CUT) option(8,OP_ENTER,station+1u,"Restore the route");
    else if (state==HP_VACANT) option(8,PG_CREWS,id,"Post a hand to a rig");
    else if (state==HP_COLD) option(8,PG_SUPPLY,id,"Replenish the bunker");
    else if (state>=HP_NO_RIG) option(8,PG_WORKS,id,"Find a new ore face");
    else if (state==DRY) hint(8,"Visit to inspect the rigs.");
    person_link(10,steward(id),nearby(id) ? "Steward " : "Filed steward ");
    if (steward(id)!=h->officer)
        person_link(11,h->officer,"Ordered ");
    if (id>=DISTRICT) option(13,PG_SHEET,SHEET_WARD+id-DISTRICT,"Ward council sheet");
    else if (id<PITS) option(13,PG_SHEET,SHEET_CREW+id,"Crew sheet");
    option(14,PG_SHEET,SHEET_HOUSE,"House sheet");
}

static void working_plant(uint8_t id)
{
    const Holding *h=&R.site[id];
    uint8_t seat=steward(id), gear=HRS.gear[id];
    uint8_t grade=seat ? hours_leader_filed(seat-1u,id) : 0;
    gold(4,"Working plant");
    reading(5,HI_GRADE,"[i] Holding grade ",h->rank);
    reading(6,HI_AUTHORITY,"[i] Steward authority ",grade);
    if (gear<HG_COUNT) {
        option(7,PG_MANUAL,HI_GEAR_BASE+gear,"[i] ");
        add(7,fittings[gear]);
        if (gear==HG_CRANE) {
            if (nearby(id)) {
                uint8_t boost=id<PITS ? hours_gear_output(id) : hours_gear_rent(id);
                if (id<PITS) reading(8,HI_GEAR_BASE+gear,"[i] Ore bonus ",boost);
                else amount(8,HI_GEAR_BASE+gear,"[i] Rent bonus ",boost);
            } else hint(8,"Confirm output on arrival.");
        }
    }
    if (h->product<GOODS && (id<PITS || id>=DISTRICT)) {
        option(10,PG_MANUAL,HI_GOOD_BASE+h->product,"[i] Product ");
        add(10,wares[h->product]);
        reading(11,HI_GOOD_BASE+h->product,"[i] House stock ",R.inventory[h->product]);
    } else if (id==DEPOT_YARD) hint(10,"Shortens long journeys.");
    else if (id==RELAY) hint(10,"Accelerates the post.");
    option(13,PG_SECURITY,id,"Review fittings");
}

static void site_work(uint8_t id)
{
    if (U.leaf) {
        working_plant(id);
        return;
    }
    const Ledger *l=&R.site[id].known;
    gold(4,"Last statement");
    age(5,id);
    if (id<PITS) {
        amount(6,HI_TILL,"[i] Mine till ",l->till);
        reading(7,HI_ORE,"[i] Ore under drills ",l->stock);
    } else {
        amount(6,HI_SALES,"[i] Total income ",l->till);
        amount(7,HI_EXPENSES,"[i] Total costs ",l->stock);
    }
    reading(9,HI_OUTPUT,"[i] Reported units ",l->units);
    amount(10,HI_SALES,id<PITS ? "[i] Reported sales " : "[i] Reported income ",l->gross);
    amount(11,HI_EXPENSES,"[i] Reported costs ",l->cost);
    amount(12,HI_PROFITS,l->gross>=l->cost ? "[i] Net gain " : "[i] Net loss ",
           l->gross>=l->cost ? l->gross-l->cost : l->cost-l->gross);
}

static void hazard_rows(uint8_t id)
{
    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    char text[11];
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,chances);
    gold(4,"Incident forecast");
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        uint8_t y=5u+h;
        hours_risk_text(chances[h],text);
        option(y,PG_MANUAL,HI_DARK+h,hazards[h]);
        add(y,text);
    }
    if (!cover.filed) {
        caption(9,"Quiet ",hours_quiet(chances)); add(9," in 64");
    }
    hours_hazard_name(id,1,text);
    if (*text) {
        option(10,PG_MANUAL,HI_HAZARD,"[i] Last cause ");
        add(10,text);
    }
    if (!nearby(id)) hint(11,"Remote patrol use can vary.");
    option(13,PG_RISK,id,"Forecast and patrols");
}

static void defences(uint8_t id)
{
    HoursCover cover;
    hours_cover(id,1,&cover);
    gold(4,"Permanent protection");
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        uint8_t y=5u+h;
        option(y,PG_MANUAL,HI_DARK+h,hazards[h]);
        add(y,"guard "); num(y,hours_security_guard(id,h,cover.works));
    }
    if (nearby(id)) reading(10,HI_PATROL,"[i] Patrols left ",cover.patrol);
    else hint(10,"Patrol use confirmed on site.");
    option(12,PG_SECURITY,id,"Quote protective works");
    option(13,PG_RISK,id,"Forecast and patrols");
}

static void site_orders(uint8_t id)
{
    uint8_t p=id<DISTRICT ? id : CITY;
    if (!nearby(id)) option(4,OP_ATLAS,p,"Find on the map");
    else if (id>=DISTRICT) option(4,PG_WARD,id-DISTRICT,"Visit in person");
    else option(4,OP_HERE,0,"Visit in person");
    if (!R.site[id].owned) {
        amount(6,HI_LEASE,"[i] Lease price ",campaign_price(id));
        if (nearby(id)) review(8,ACT_BUY,id,"Review the lease");
        option(10,PG_SHEET,SHEET_HOUSE,"House sheet");
        return;
    }
    if (nearby(id) && (id>=PITS || id==R.active)) {
        uint8_t fault=condition(id);
        if (fault && fault!=DRY)
            amount(6,HI_BILL,"[i] Service bill ",id<PITS && fault==STRIKE ? mine_sim.debt : campaign_bill(id));
        else
            reading(6,HI_PATROL,"[i] Patrol checks left ",R.site[id].patrol);
        option(7,PG_UPKEEP,id,"Service and patrols");
    }
    option(8,PG_POST,id,"Appoint a steward");
    option(9,PG_SECURITY,id,"Protective works and fittings");
    if (id<PITS) {
        option(10,PG_PLANS,id,"Survey and order work");
        option(11,PG_CREWS,id,"Crew orders");
    } else if (id>=DISTRICT && nearby(id)) {
        option(10,PG_MILL,id-DISTRICT,"Workshop orders");
    }
    option(13,PG_REPORT,id,"Read the dated ledger");
}

static void holding(uint8_t id)
{
    headline(1,site(id));
    gold(2,id<PITS ? "Mine lease" : id<DISTRICT ? "Support post" : "Workshop lease");
    if (U.tab==HST_ORDERS) site_orders(id);
    else if (U.tab==HST_STATE) site_state(id);
    else if (!R.site[id].owned) {
        if (U.tab==HST_WORK) {
            hint(4,"Statements begin after leasing.");
            option(7,PG_MANUAL,HI_STATEMENT,"[i] Read a statement");
        } else {
            hint(4,"The lease opens a forecast.");
            option(7,PG_MANUAL,HI_HAZARD,"[i] How danger is assessed");
        }
    }
    else if (U.tab==HST_WORK) site_work(id);
    else if (U.leaf) defences(id);
    else hazard_rows(id);
}

static void ward_sheet(uint8_t w)
{
    uint8_t id=DISTRICT+w;
    const Holding *h=&R.site[id];
    uint8_t support=nearby(id) ? R.votes[w] : h->known.sway;
    headline(1,wards[w]);
    gold(2,"Ward council");
    switch (U.tab) {
    case HST_STATE:
        row(4,"Rival family "); add(4,families[R.dynasty[w]]);
        if (h->owned) {
            age(5,id);
            reading(7,HI_SUPPORT,"[i] Support ",support);
            add(7,"/5");
            option(8,PG_MANUAL,HI_SUPPORT,"[i] Eligible vote ");
            add(8,support>=3u && !condition(id) ? "Yes" : "No");
            person_link(10,steward(id),"Steward ");
        } else gold(7,"Workshop lease available");
        site_link(12,id,"Workshop sheet");
        option(13,PG_SHEET,SHEET_HOUSE,"House sheet");
        break;
    case HST_WORK:
        reading(4,HI_WARD,"[i] Our frontages ",R.city_data[w]);
        option(5,PG_MANUAL,HI_WORK,"[i] Civic service ");
        add(5,R.city_data[WARDS+w] ? "Commissioned" : "Vacant");
        if (h->owned) {
            age(7,id);
            amount(8,HI_SALES,"[i] Reported income ",h->known.gross);
            amount(9,HI_EXPENSES,"[i] Reported costs ",h->known.cost);
        }
        if (nearby(id)) option(12,PG_PRECINCT,w,"Read the precinct plan");
        site_link(13,id,"Workshop sheet");
        break;
    case HST_RISK:
        reading(3,HI_STANDING,"[i] Guild standing ",hours_standing(w));
        if (!h->owned) hint(5,"Risk assessed at held works.");
        else if (U.leaf) defences(id);
        else hazard_rows(id);
        break;
    case HST_ORDERS:
        if (nearby(id)) {
            option(5,PG_WARD,w,h->owned ? "Conduct ward business" : "View workshop terms");
            option(6,PG_PRECINCT,w,"Review frontage and service");
        } else option(5,OP_ATLAS,CITY,"Find Saint Orra");
        option(8,PG_FACTION,w,"Request an audience");
        if (h->owned) option(9,PG_SECURITY,id,"Quote protective works");
        site_link(12,id,"Workshop sheet");
        break;
    }
}

static void crew_sheet(uint8_t pit)
{
    const HoursCrew *crew=&HRS.crew[pit];
    uint8_t posted=hours_crew_posted(pit);
    headline(1,site(pit));
    gold(2,"Working crew");
    if (!R.site[pit].owned) {
        hint(4,"No crew until the lease is held.");
        site_link(8,pit,"Mine sheet");
        return;
    }
    switch (U.tab) {
    case HST_STATE:
        reading(4,HI_HANDS,"[i] Hands engaged ",crew->hands);
        if (nearby(pit)) {
            reading(5,HI_STAFFED,"[i] Hands posted ",posted);
            reading(6,HI_HANDS,"[i] Hands idle ",crew->hands>=posted ? crew->hands-posted : 0u);
        } else hint(6,"Check posts at the mine.");
        person_link(8,steward(pit),"Steward ");
        site_link(12,pit,"Mine sheet");
        break;
    case HST_WORK:
        amount(4,HI_WAGES,"[i] Away payroll ",hours_crew_pay(pit));
        amount(5,HI_WAGES,"[i] Field payroll ",crew->hands*HOURS_CREW_RATE);
        if (nearby(pit)) reading(7,HI_BUNKER,"[i] Bunker coal ",crew->bunker);
        else hint(7,"Bunker confirmed on site.");
        age(9,pit);
        reading(10,HI_OUTPUT,"[i] Reported units ",R.site[pit].known.units);
        amount(11,HI_EXPENSES,"[i] Reported costs ",R.site[pit].known.cost);
        break;
    case HST_RISK:
        hazard_rows(pit);
        break;
    case HST_ORDERS:
        amount(4,HI_HANDS,"[i] Hiring fee ",HOURS_CREW_FEE);
        if (nearby(pit)) {
            option(7,PG_CREWS,pit,"Post or hire workers");
            option(8,PG_SUPPLY,pit,"Stock the coal locker");
        } else option(7,OP_ATLAS,pit,"Find the mine");
        option(9,PG_PLANS,pit,"Review standing work plan");
        site_link(12,pit,"Mine sheet");
        break;
    }
}

uint8_t hours_sheet_tabs(uint8_t ref) MINE_BANKED
{
    if (ref<SHEET_PERSON+STAFF &&
        (!R.officer[ref-SHEET_PERSON].hired || R.officer[ref-SHEET_PERSON].dead==DEAD)) return 1;
    if (ref>=SHEET_CREW && ref<SHEET_CREW+PITS && !R.site[ref-SHEET_CREW].owned) return 1;
    return HST_COUNT;
}

uint8_t hours_sheet_chunks(uint8_t ref,uint8_t tab) MINE_BANKED
{
    if (ref>=SHEET_SITE && ref<SHEET_SITE+TITLES && R.site[ref-SHEET_SITE].owned)
        return tab==HST_WORK || tab==HST_RISK ? 2u : 1u;
    if (ref>=SHEET_WARD && ref<SHEET_WARD+WARDS && R.site[DISTRICT+ref-SHEET_WARD].owned)
        return tab==HST_RISK ? 2u : 1u;
    if (ref==SHEET_HOUSE) return tab==HST_STATE ? 3u : tab==HST_WORK ? 2u : 1u;
    if (ref<SHEET_PERSON+STAFF && R.officer[ref-SHEET_PERSON].hired &&
        R.officer[ref-SHEET_PERSON].dead!=DEAD) return tab==HST_WORK ? 2u : 1u;
    return 1;
}

void hours_sheet_caption(uint8_t y) MINE_BANKED
{
    for (uint8_t tab=0;tab<HST_COUNT;++tab) {
        if (tab) add(y,"  ");
        if (U.tab==tab) add(y,"[");
        add(y,tab_names[tab]);
        if (U.tab==tab) add(y,"]");
    }
}

void hours_page_sheets(void) MINE_BANKED
{
    uint8_t ref=U.ref;
    if (ref>=SHEET_SITE && ref<SHEET_SITE+TITLES) holding(ref-SHEET_SITE);
    else if (ref>=SHEET_WARD && ref<SHEET_WARD+WARDS) ward_sheet(ref-SHEET_WARD);
    else if (ref>=SHEET_CREW && ref<SHEET_CREW+PITS) crew_sheet(ref-SHEET_CREW);
    else hours_profile_sheet(ref);
}
