#include "type.h"
#include "clock.h"
#include "leaders.h"
#include "loyalty.h"
#include "risk.h"
#include "sheets.h"
#include "talents.h"

static const char *const vocations[]={"Mine","Rail","Ward"};
static const char *const office_names[]={
    "Master of Works","Keeper of the Purse","House Envoy","Keeper of Lanterns"
};
static const char *const ranks[]={"Retained","Lieutenant","Captain","Principal"};
static const char *const quirks[]={"Practical","Trackwise","Tactful","Methodical","Stubborn","Restless"};
static const char *const specialties[]={"Mine craft","Rail craft","Ward practice","Civic service"};
static const char *const outcome[]={
    "In progress","The Warden","The Usurper","The Ascendant","The Empty Chair"
};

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

static void person_link(uint8_t y,uint8_t seat)
{
    char name[HOURS_NAME_LENGTH];
    if (seat && seat<=STAFF && R.officer[seat-1u].hired && R.officer[seat-1u].dead!=DEAD) {
        hours_name(seat-1u,name);
        option(y,PG_SHEET,SHEET_PERSON+seat-1u,name);
    } else hint(y,"Vacant");
}

static void staff_state(uint8_t slot)
{
    uint8_t post=hours_appointment(slot);
    uint8_t vocation=hours_leader_vocation(slot);
    option(4,PG_MANUAL,HI_CLASS_BASE+vocation,"[i] Trade ");
    add(4,vocations[vocation]);
    if (post<TITLES) option(6,PG_SHEET,SHEET_SITE+post,site(post));
    else row(6,post==CITY_COUNCIL ? "City Regent" : "No working post");
    option(8,PG_MANUAL,HI_OFFICE,"[i] ");
    uint8_t office=0;
    while (office<HOURS_POSTS && HRS.office[office]!=slot+1u) ++office;
    add(8,office<HOURS_POSTS ? office_names[office] : "No House office");
    if (post<=CITY_COUNCIL)
        reading(10,HI_AUTHORITY,"[i] Authority at post ",hours_leader_filed(slot,post));
    option(13,PG_SHEET,SHEET_HOUSE,"House sheet");
}

static void staff_skills(uint8_t slot)
{
    char label[HOURS_SKILL_LINE];
    gold(4,"Equipped skills");
    for (uint8_t drill=0;drill<2u;++drill) {
        uint8_t y=6u+3u*drill, skill=hours_skill_selected(slot,drill);
        if (!skill) {
            hint(y,drill ? "Drill slot empty" : "Order slot empty");
            continue;
        }
        hours_skill_text(skill,HS_NAME,label);
        option(y,PG_MANUAL,HI_SKILL_BASE+skill,"[i] ");
        add(y,label);
        uint8_t effect=hours_filed_talent(slot,skill);
        if (effect) {
            hours_skill_text(skill,HS_EFFECT,label);
            row(y+1u,label);
        } else hint(y+1u,"Inactive at current post.");
    }
    option(13,PG_HOURS_DISPATCH,slot,"Review tactical kit");
}

static void staff_work(uint8_t slot)
{
    static const char *const dispositions[HDV_COUNT]={
        "","Pitwise","Shaft hardened","Yard marshal","Wire keeper","Ward broker","Chamber hand"
    };
    static const char *const workplaces[]={"Mine","Rail","Ward","Regency"};
    const HoursLeader *leader=&HRS.leader[slot];
    if (U.leaf) {
        staff_skills(slot);
        return;
    }
    option(4,PG_MANUAL,HI_RANK,"[i] Rank ");
    add(4,ranks[leader->rank]);
    reading(5,HI_LEVEL,"[i] Level ",hours_level_earned(slot));
    reading(6,HI_XP,"[i] Experience ",leader->xp);
    uint8_t quirk=hours_quirk(slot);
    option(7,PG_MANUAL,HI_QUIRK_0+quirk,"[i] ");
    add(7,quirks[quirk]);
    add(7,hours_level_earned(slot)>=2u ? "   Active" : "   At level 2");
    uint8_t specialty=leader->talent&HOURS_SPECIALTY_MASK;
    uint8_t disposition=leader->talent>>HOURS_DISPOSITION_SHIFT;
    if (specialty>=4u && specialty<8u) {
        option(8,PG_MANUAL,HI_TALENT,"[i] ");
        add(8,specialties[specialty-4u]);
    }
    if (disposition && disposition<HDV_COUNT) {
        uint8_t gain,loss;
        hours_disposition_work(disposition,&gain,&loss);
        row(9,"Veteran ");
        add(9,dispositions[disposition]);
        row(10,"+1 ");
        add(10,workplaces[gain]);
        add(10,"  -1 ");
        add(10,workplaces[loss]);
    } else gold(10,"Authority by workplace");
    reading(11,HI_AUTHORITY,"[i] Mine ",hours_leader_filed(slot,HOME_PIT));
    reading(12,HI_AUTHORITY,"[i] Rail ",hours_leader_filed(slot,RELAY));
    reading(13,HI_AUTHORITY,"[i] Ward ",hours_leader_filed(slot,DISTRICT));
    reading(14,HI_AUTHORITY,"[i] Regency ",hours_leader_filed(slot,CITY_COUNCIL));
    if (hours_office_filed(HO_WORKS)) row(15,"Includes Works +1 Mine and Rail.");
}

static void staff_risk(uint8_t slot)
{
    const HoursLeader *leader=&HRS.leader[slot];
    reading(4,HI_LOYALTY,"[i] Loyalty ",leader->loyalty);
    reading(5,HI_CORRUPTION,"[i] Corruption ",leader->corruption);
    uint8_t lessons=(leader->training&1u)+((leader->training>>1)&1u)+((leader->training>>2)&1u);
    reading(6,HI_TRAINING,"[i] Lessons taken ",lessons);
    int8_t effect=hours_loyalty_estimate(slot);
    option(8,PG_MANUAL,HI_AUTHORITY,"[i] Conduct adds ");
    add(8,effect<0 ? "-" : "+");
    num(8,effect<0 ? -effect : effect);
    uint8_t post=hours_appointment(slot);
    if (post<TITLES && R.site[post].owned) option(10,PG_RISK,post,"Forecast at assigned post");
    option(12,PG_TRAINING,slot,"Training and conduct");
}

static void staff_orders(uint8_t slot)
{
    const HoursLeader *leader=&HRS.leader[slot];
    option(4,PG_WATCH,slot,"Choose a working post");
    option(5,PG_OFFICE,slot,"Choose a House office");
    option(6,PG_HOURS_DISPATCH,slot,"Review tactical kit");
    option(7,PG_TRAINING,slot,"Training and conduct");
    if (leader->rank<3u) {
        reading(9,HI_RANK,"[i] Promotion needs XP ",hours_rank_need(slot));
        amount(10,HI_RANK,"[i] Promotion fee ",hours_rank_cost(slot));
        review(12,ACT_RANK,slot,"Review promotion");
    } else gold(10,"Highest rank held");
    option(14,PG_OFFICER,slot,"Open personnel record");
}

static void staff_sheet(uint8_t slot)
{
    char name[HOURS_NAME_LENGTH];
    hours_name(slot,name);
    headline(1,name);
    gold(2,"Personnel sheet");
    if (!R.officer[slot].hired) {
        hint(4,"This staff seat is open.");
        option(8,PG_CANDIDATES,0,"Visit the hiring hall");
        return;
    }
    if (R.officer[slot].dead==DEAD) {
        char history[HOURS_PROFILE_LENGTH];
        gold(4,"Lost in service");
        hours_candidate_text(HRS.leader[slot].identity,HL_HISTORY,history);
        row(6,history);
        option(9,PG_OFFICER,slot,"Open personnel record");
        option(10,PG_OFFICERS,0,"Read the roster");
        return;
    }
    switch (U.tab) {
    case HST_STATE: staff_state(slot); break;
    case HST_WORK: staff_work(slot); break;
    case HST_RISK: staff_risk(slot); break;
    case HST_ORDERS: staff_orders(slot); break;
    }
}

static void house_state(void)
{
    if (U.leaf==1u) {
        gold(4,"Mines and support posts");
        for (uint8_t i=0;i<DISTRICT;++i) {
            uint8_t y=6u+i;
            option(y,PG_SHEET,SHEET_SITE+i,site(i));
            add(y,R.site[i].owned ? "  Held" : "  Offered");
        }
        return;
    }
    if (U.leaf==2u) {
        gold(4,"The city wards");
        for (uint8_t w=0;w<WARDS;++w)
            option(6u+w,PG_SHEET,SHEET_WARD+w,wards[w]);
        return;
    }
    amount(4,HI_CASH,"[i] House cash ",R.cash);
    reading(5,HI_TITLES,"[i] Holdings ",campaign_count(N_SITES));
    reading(6,HI_POST,"[i] Officers ",campaign_count(N_HIRES));
    reading(7,HI_VOTES,"[i] Filed council votes ",campaign_count(N_KNOWN_VOTES));
    reading(8,HI_MAIL,"[i] Reports of trouble ",campaign_count(N_REPORTS));
    option(11,PG_SHEET,SHEET_OWNER,"Owner's record");
    option(12,PG_BOOK,0,"House accounts");
}

static void house_work(void)
{
    if (U.leaf) {
        gold(4,"House accounts");
        amount(5,HI_CASH,"[i] Treasury cash ",R.cash);
        amount(6,HI_DEBT,"[i] City debt ",R.debt);
        amount(7,HI_SALES,"[i] Lifetime receipts ",R.receipts);
        amount(8,HI_EXPENSES,"[i] Lifetime outlay ",R.expenses);
        option(11,PG_LOANS,0,"Debts and advances");
        return;
    }
    for (uint8_t office=0;office<HOURS_POSTS;++office) {
        uint8_t y=4u+2u*office;
        option(y,PG_MANUAL,HI_OFFICE,"[i] "); add(y,office_names[office]);
        person_link(y+1u,HRS.office[office]);
    }
    option(13,PG_OFFICERS,0,"Read the roster");
    option(14,PG_OFFICE,NONE,"Articles of the House");
}

static void house_risk(void)
{
    static const char *const names[]={"[i] Darkness ","[i] Wilds ","[i] Politics ","[i] Crime "};
    uint8_t highest[HZ_COUNT]={0}, location[HZ_COUNT]={NONE,NONE,NONE,NONE};
    for (uint8_t id=0;id<TITLES;++id) {
        if (!R.site[id].owned) continue;
        HoursCover cover;
        uint8_t chances[HZ_COUNT];
        hours_cover(id,1,&cover);
        hours_forecast(id,&cover,chances);
        for (uint8_t h=0;h<HZ_COUNT;++h) {
            if (chances[h]<=highest[h]) continue;
            highest[h]=chances[h];
            location[h]=id;
        }
    }
    gold(3,"Highest risk for each cause");
    uint8_t next=12;
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        char band[11];
        uint8_t y=4u+2u*h;
        hours_risk_text(highest[h],band);
        option(y,PG_MANUAL,HI_DARK+h,names[h]);
        add(y,band);
        uint8_t id=location[h];
        if (id==NONE) {
            hint(y+1u,"No holding at risk");
            continue;
        }
        /* Keep every cause and location in the reading. Offer the actual
         * protection decision only once per affected holding. */
        row(y+1u,site(id));
        add(y+1u,"    "); num(y+1u,highest[h]); add(y+1u," in 64");
        uint8_t first=0;
        while (first<h && location[first]!=id) ++first;
        if (first==h) {
            option(next,PG_RISK,id,site(id));
            add(next++," risks");
        }
    }
    option(16,PG_TITLES,0,"Compare filed statements");
}

static void house_sheet(void)
{
    headline(1,"House of Hours");
    gold(2,"Estate register");
    switch (U.tab) {
    case HST_STATE: house_state(); break;
    case HST_WORK: house_work(); break;
    case HST_RISK: house_risk(); break;
    case HST_ORDERS:
        option(4,PG_CABINET,0,"House cabinet");
        option(5,PG_BOOK,0,"House accounts");
        option(6,PG_OFFICERS,0,"Roster and appointments");
        option(7,PG_FACTIONS,0,"Guilds and patrons");
        option(8,PG_SCIENCE,0,"Research and patents");
        option(9,PG_TITLES,0,"Compare holdings");
        option(10,PG_CASES,0,"Casebook");
        option(11,PG_TREASURY,0,"Heirloom treasury");
        option(12,PG_OFFICE,NONE,"Articles of the House");
        option(13,PG_SHEET,SHEET_OWNER,"Owner's record");
        option(14,PG_APPEAL,NONE,"Court of Appeal");
        break;
    }
}

static void owner_sheet(void)
{
    headline(1,"Owner's record");
    gold(2,R.victory ? "Lord Provost" : "Proprietor");
    switch (U.tab) {
    case HST_STATE:
        option(4,PG_MANUAL,HI_OWNER,"[i] Deed ");
        seed_text(4);
        reading(5,HI_TIME,"[i] Completed shifts ",R.turn);
        reading(6,HI_CYCLE,"[i] Quarter ",HRS.quarter);
        add(6,"/"); num(6,HOURS_QUARTERS_PER_SHIFT);
        option(8,PG_MANUAL,HI_SCORE,"[i] Outcome ");
        add(8,outcome[R.ending]);
        option(10,PG_SHEET,SHEET_HOUSE,"House sheet");
        for (uint8_t w=0;w<WARDS;++w)
            option(12u+w,PG_SHEET,SHEET_WARD+w,wards[w]);
        break;
    case HST_WORK: {
        uint8_t resolved=0,relics=0;
        for (uint8_t i=0;i<HOURS_CASES;++i) {
            resolved+=HRS.cases[i]>=4u;
            relics+=hours_relic(i)!=0;
        }
        reading(4,HI_TITLES,"[i] Holdings ",campaign_count(N_SITES));
        reading(5,HI_SOLD,"[i] Ore sold ",R.extracted);
        reading(6,HI_PRODUCTION,"[i] Goods made ",R.crafted);
        reading(7,HI_CASES,"[i] Cases resolved ",resolved);
        reading(8,HI_RELIC,"[i] Heirlooms ",relics);
        option(11,PG_CASES,0,"Casebook and heirlooms");
        break;
    }
    case HST_RISK:
        reading(4,HI_HEAT,"[i] Heat ",R.heat);
        reading(5,HI_LEVERAGE,"[i] Leverage ",R.leverage);
        if (R.crisis && !R.ending) {
            reading(7,HI_CRISIS,"[i] Crisis shifts left ",R.clock);
            if (R.route) reading(8,HI_CRISIS,"[i] Resolve ",R.strength);
            option(11,PG_PATHS,0,"Review the three paths");
        } else if (!R.ending) {
            reading(7,HI_TREMORS,"[i] Tremors ",R.agitation);
            hint(8,"Summit trial lies ahead.");
        } else option(11,PG_SCORE,0,"Closing account");
        option(13,PG_FACTIONS,0,"Guilds and patrons");
        break;
    case HST_ORDERS:
        if (R.ending) option(4,PG_SCORE,0,"Closing account");
        else {
            option(4,PG_GOAL,0,"Read the next objective");
            option(6,PG_CASES,0,"Find a case to pursue");
            option(7,PG_PATHS,0,"Review the three paths");
            option(8,PG_CABINET,0,"House cabinet");
        }
        option(11,PG_SHEET,SHEET_HOUSE,"House sheet");
        break;
    }
}

void hours_profile_sheet(uint8_t ref) MINE_BANKED
{
    if (ref<SHEET_PERSON+STAFF) staff_sheet(ref-SHEET_PERSON);
    else if (ref==SHEET_HOUSE) house_sheet();
    else if (ref==SHEET_OWNER) owner_sheet();
    else {
        headline(1,"No such sheet");
        option(5,PG_SHEET,SHEET_HOUSE,"House sheet");
    }
}
