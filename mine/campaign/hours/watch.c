#include "type.h"
#include "leaders.h"
#include "risk.h"

static const char *const names[]={"Darkness","Wilds","Politics","Crime"};
static const char *const sources[]={"Depth, tremors, awakening", "Country roads, awakening",
                                  "Heat and local standing", "Freight, heat and theft"};

static uint8_t onsite(uint8_t site_id)
{
    return !R.travelling && R.where==(site_id<DISTRICT ? site_id : CITY);
}

static void ratio(uint8_t y,uint8_t chances)
{
    num(y,chances);
    add(y," in 64");
}

static void difference(uint8_t y,uint8_t before,uint8_t after)
{
    num(y,before);
    add(y," to ");
    num(y,after);
}

static void next_check(uint8_t y,const Holding *h)
{
    if (h->fault) hint(y,"Check after service resumes.");
    else {
        caption(y,"Next check in ",h->timer ? h->timer : 1u);
        add(y,h->timer>1u ? " office shifts" : " office shift");
    }
}

static void opening(uint8_t id,const HoursCover *cover,const uint8_t *chances)
{
    const Holding *h=&R.site[id];
    char word[11];
    if (cover->filed) {
        hint(2,"Remote odds omit patrols.");
        hint(3,"Visit this holding to hire.");
    } else {
        if (cover->patrol) caption(2,"Patrol checks left ",cover->patrol);
        else next_check(2,h);
        row(3,"Quiet "); ratio(3,hours_quiet(chances));
    }

    for (uint8_t hazard=0;hazard<HZ_COUNT;++hazard) {
        uint8_t y=4u+2u*hazard;
        option(y,PG_MANUAL,HI_DARK+hazard,"[i] ");
        add(y,names[hazard]);
        add(y,"   ");
        hours_risk_text(chances[hazard],word);
        add(y,word);
        row(y+1u,"     ");
        ratio(y+1u,chances[hazard]);
    }
    option(12,PG_MANUAL,HI_BILL,"[i] How repairs are priced");
    option(13,PG_MANUAL,HI_HAZARD,"[i] How service checks work");
    if (cover->patrol) next_check(14,h);
    else if (!cover->filed) review(14,ACT_GUARD,id,"Hire patrol $12");
    option(16,PG_SECURITY,id,"Permanent works and gear");
    hours_hazard_name(id,1,word);
    if (*word) {
        row(15,"Filed   ");
        add(15,word);
        add(15,"   Shift ");
        num(15,h->known.tick);
    }
}

static void comparison(uint8_t id,uint8_t hazard,HoursCover cover,const uint8_t *current)
{
    static const uint8_t opposing[]={HZ_WILDS,HZ_DARK,HZ_CRIME,HZ_POLITICS};
    uint8_t odds[HZ_COUNT];
    uint8_t steward=cover.steward, patrol=cover.patrol, works=cover.works;
    uint8_t bit=1u<<hazard;
    char band[11];

    if (cover.filed) hint(2,"Visit this holding to hire.");
    else if (patrol) caption(2,"Patrol checks left ",patrol);
    else gold(2,names[hazard]);
    option(3,PG_MANUAL,HI_DARK+hazard,"[i] ");
    if (cover.filed || patrol) { add(3,names[hazard]); add(3,"  "); }
    add(3,"Base odds /64   ");
    num(3,hours_pressure(id,hazard));
    if (id<PITS && hazard==HZ_WILDS) {
        /* The local list already has twelve choices. The shared reader
         * links "Drill hands" to Discipline when it lays out the text. */
        row(4,"Drill hands may cut severity ");
        uint8_t max_severity=1u+hours_level(HX_DISCIPLINE);
        add(4,max_severity>1u ? "1-" : "");
        num(4,max_severity);
        add(4," by 1.");
    } else hint(4,sources[hazard]);
    option(5,PG_MANUAL,HI_HAZARD,"[i] ");
    hours_risk_text(current[hazard],band);
    add(5,band); add(5,"   "); ratio(5,current[hazard]);
    hint(6,"Chances before and after cover");

    cover.steward=0;
    hours_forecast(id,&cover,odds);
    option(7,PG_MANUAL,HI_STEWARD,"[i] With steward   ");
    difference(7,odds[hazard],current[hazard]);
    cover.steward=steward;

    cover.patrol=!patrol;
    hours_forecast(id,&cover,odds);
    option(8,PG_MANUAL,HI_PATROL,"[i] With patrol   ");
    difference(8,patrol ? odds[hazard] : current[hazard],patrol ? current[hazard] : odds[hazard]);
    cover.patrol=patrol;

    if (works&(1u<<opposing[hazard])) {
        option(9,PG_MANUAL,HI_PROTECTION,"[i] Work chosen for ");
        add(9,names[opposing[hazard]]);
    }
    else {
        cover.works=works^bit;
        hours_forecast(id,&cover,odds);
        option(9,PG_MANUAL,HI_PROTECTION,"[i] Permanent work   ");
        difference(9,works&bit ? odds[hazard] : current[hazard],works&bit ? current[hazard] : odds[hazard]);
    }
    cover.works=works;

    cover.gear=0;
    hours_forecast(id,&cover,odds);
    option(10,PG_MANUAL,HI_GEAR,"[i] Fitted gear   ");
    difference(10,odds[hazard],current[hazard]);

    cover.gear=HRS.gear[id];
    if (cover.grade<3u) ++cover.grade;
    hours_forecast(id,&cover,odds);
    if (R.site[id].rank<3u) {
        option(11,PG_MANUAL,HI_GRADE,"[i] Raise grade   ");
        difference(11,current[hazard],odds[hazard]);
    } else option(11,PG_MANUAL,HI_GRADE,"[i] Highest grade");

    if (!cover.filed && !patrol) review(12,ACT_GUARD,id,"Hire patrol $12");
    option(13,PG_POST,id,"Choose a steward");
    option(14,PG_SECURITY,id,"Permanent works and gear");
    option(15,PG_MANUAL,HI_AUTHORITY,"[i] Repair authority   ");
    num(15,steward ? hours_leader_filed(steward-1u,id) : 0);
    option(16,PG_MANUAL,HI_REPAIR,"[i] Pay for repairs");
}

void hours_page_risk(void) MINE_BANKED
{
    uint8_t id=U.ref;
    if (id>=TITLES || !R.site[id].owned) {
        headline(1,"SERVICE FORECAST");
        hint(3,"Take a lease to post a forecast.");
        return;
    }
    HoursCover cover;
    uint8_t chances[HZ_COUNT];
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,chances);
    headline(1,site(id));
    if (U.tab && U.leaf<HZ_COUNT) comparison(id,U.leaf,cover,chances);
    else opening(id,&cover,chances);
}

void hours_risk_post_review(uint8_t id,uint8_t steward) MINE_BANKED
{
    if (id>=TITLES || steward>STAFF) return;
    HoursCover cover;
    uint8_t before[HZ_COUNT], after[HZ_COUNT];
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,before);
    cover.steward=steward;
    cover.filed=1;
    hours_forecast(id,&cover,after);

    for (uint8_t h=0;h<HZ_COUNT;++h) {
        row(8u+h,names[h]); add(8u+h,"   ");
        difference(8u+h,before[h],after[h]); add(8u+h," in 64");
    }
    caption(12,"Repair authority   ",steward ? hours_leader_filed(steward-1u,id) : 0);
    if (onsite(id)) {
        row(13,"$0   Quiet ");
        difference(13,hours_quiet(before),hours_quiet(after)); add(13," in 64");
    } else hint(13,"$0. Remote patrol use can vary.");
}

static uint8_t cover_quote(uint8_t id,uint8_t patrol)
{
    if (id>=TITLES) return BAD_SITE;
    if (!R.site[id].owned) return NEED_TITLES;
    uint8_t result=onsite(id) ? campaign_estate_check(patrol ? ACT_GUARD : ACT_UPGRADE,id) : BAD_SITE;
    HoursCover cover;
    uint8_t before[HZ_COUNT], after[HZ_COUNT], price;
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,before);
    if (patrol) {
        price=12;
        cover.patrol=2;
    } else {
        price=campaign_cost(id);
        if (cover.grade<3u) ++cover.grade;
    }
    hours_forecast(id,&cover,after);

    gold(4,site(id));
    row(5,patrol ? "Patrol for two checks   " : "Next grade   ");
    money(5,price);
    hint(6,"Chances per check out of 64");
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        row(7u+h,names[h]); add(7u+h,"   ");
        difference(7u+h,before[h],after[h]);
    }
    if (onsite(id)) {
        row(11,"Quiet    ");
        difference(11,hours_quiet(before),hours_quiet(after)); add(11," in 64");
    } else hint(11,"Remote patrol use can vary.");
    if (patrol) hint(12,"Covers quiet checks too.");
    if (result==BAD_SITE) gold(13,"Visit to place the order.");
    else if (result==ALREADY) caption(13,"Patrol checks left ",R.site[id].patrol);
    else if (result==FULL) gold(13,"Highest grade already held.");
    else if (result==SHORT_CASH) gold(13,"Insufficient House cash.");
    return result;
}

uint8_t hours_guard_review(uint8_t id) MINE_BANKED
{
    return cover_quote(id,1);
}

uint8_t hours_upgrade_review(uint8_t id) MINE_BANKED
{
    return cover_quote(id,0);
}
