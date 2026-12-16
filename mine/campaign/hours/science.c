#include "type.h"
#include "research.h"
#include "engineering.h"
#include "field.h"

static const char *const study_names[HX_TOTAL]={
    "Haulage","Extraction","Armour","Gunnery",
    "Survey","Drainage","Boilers","Ventilation",
    "Logistics","Metallurgy","Chemistry","Binding",
    "Accounting","Banking","Brokerage","Franchise",
    "Recruiting","Mentoring","Discipline","Diplomacy",
    "Watch","Patronage","Archives","Warding"
};
static const char *const branches[HOURS_SCHOOLS]={
    "ENGINEERING","WORKINGS","INDUSTRY","CAPITAL","SERVICE","STATE"
};
static const char *const tabs[HOURS_SCHOOLS]={"Eng","Wks","Ind","Cap","Svc","State"};
static const char *const ranks[]={"0","I","II","III","IV","V"};
static const char *const fittings[]={
    "Fast cart unlocked","Heavy drill unlocked",
    "Armoured lift unlocked","Arc turret unlocked"
};

void hours_research_name(uint8_t tech,char *name) MINE_BANKED
{
    strcpy(name,tech<HX_TOTAL ? study_names[tech] : "Patent");
}

void hours_science_caption(uint8_t y) MINE_BANKED
{
    row(y,"");
    for (uint8_t i=0;i<HOURS_SCHOOLS;++i) {
        if (i) add(y," ");
        if (i==U.tab) add(y,"[");
        add(y,tabs[i]);
        if (i==U.tab) add(y,"]");
    }
}

static void change(uint8_t y,const char *label,const char *sign,uint16_t amount,
                   const char *unit)
{
    row(y,label);
    add(y,sign);
    num(y,amount);
    add(y,unit);
}

static void effect(uint8_t y,uint8_t tech,uint8_t rank)
{
    switch (tech) {
    case HX_HAULAGE:
        change(y,"Pit cart speed ","+",rank*10u,"%");
        break;
    case HX_EXTRACTION:
        change(y,"Drill ticks saved ","",rank,"");
        break;
    case HX_ARMOUR:
        change(y,"Enemy strike gap ","+",rank*2u," ticks");
        break;
    case HX_GUNNERY:
        change(y,"Turret damage ","+",rank,"");
        break;
    case HX_SURVEY:
        change(y,"Plan shaft and tunnel ","-$",rank,"");
        change(y+1u,"Plan budget ","+$",rank*2u,"");
        break;
    case HX_DRAINAGE:
        row(y,rank ? "Wet cuts permitted" : "Wet cuts barred");
        if (rank>1u) change(y+1u,"Plan wet tunnel ","-$",rank-1u,"");
        break;
    case HX_BOILERS:
        change(y,"Coal burn ","",32u+rank*8u," ticks");
        break;
    case HX_VENTILATION:
        change(y,"Darkness pressure ","-",rank*2u,"");
        break;
    case HX_LOGISTICS:
        change(y,"Port freight receipts ","+$",rank*2u,"");
        change(y+1u,"Direct Orra links ","-$",rank,"");
        break;
    case HX_METALLURGY:
        change(y,"Glass and Coil premium ","+$",rank,"");
        row(y+1u,rank ? "Owned mills. Coil unlocked." : "Coil recipe locked");
        break;
    case HX_CHEMISTRY:
        change(y,"Tonic offering grants ","",5u+rank," shifts");
        break;
    case HX_BINDING:
        change(y,"Summit resolve ","+",rank,"");
        row(y+1u,rank ? "Seal recipe unlocked" : "Seal recipe locked");
        break;
    case HX_ACCOUNTING:
        change(y,"Repair bill ","-$",rank,"");
        row(y+1u,"Minimum $1. Redrill fee fixed.");
        break;
    case HX_BANKING:
        change(y,"Surety per idle pit ","-$",rank,"");
        change(y+1u,"Backed renewal ","+$",rank,"");
        break;
    case HX_BROKERAGE:
        change(y,"Bid rises up to ","$",rank," per unit");
        row(y+1u,"Always below the asking price.");
        break;
    case HX_FRANCHISE:
        change(y,"City lot ","-$",rank,"");
        row(y+1u,"Minimum price $1");
        break;
    case HX_RECRUITING:
        change(y,"Hire fee ","-$",rank,"");
        change(y+1u,"Intake XP and loyalty ","+",rank*3u," each");
        break;
    case HX_MENTORING:
        change(y,"Service XP ","+",rank,"");
        break;
    case HX_DISCIPLINE:
        change(y,"1 damage every ","",HOURS_CREW_STRIKE_TICKS(rank)," ticks");
        change(y+1u,"Corruption pressure ","-",rank,"");
        break;
    case HX_DIPLOMACY:
        change(y,"Politics pressure ","-",rank*2u,"");
        if (rank>=2u) change(y+1u,"Ward guard ","+",rank/2u,"");
        break;
    case HX_WATCH:
        change(y,"Crime pressure ","-",rank*2u,"");
        break;
    case HX_PATRONAGE:
        change(y,"Sponsor and audience ","+",rank," standing");
        break;
    case HX_ARCHIVES:
        change(y,"Eligible case fees ","-$",rank,"");
        row(y+1u,rank==HOURS_LEVELS ? "Also linked files. Min $1." : "Minimum fee $1");
        break;
    case HX_WARDING:
        if (!rank) row(y,"Normal rite harm");
        else {
            if (rank==1u) row(y,"First rite saves up to 1 harm");
            else change(y,"First ","",rank>3u ? 3u : rank," rites save up to 1 harm");
            if (rank==4u) row(y+1u,"Rite 1 can save 1 more");
            if (rank==5u) row(y+1u,"Rites 1 and 2 can save 1 more");
        }
        break;
    }
    if (tech<4u && rank) row(y+1u,fittings[tech]);
}

static void requirement(uint8_t y,uint8_t tech)
{
    uint8_t gate=hours_research_prereq(tech);
    if (gate==NONE) {
        row(y,"No study required");
        return;
    }
    row(y,"Needs ");
    add(y,study_names[gate]);
    add(y," ");
    add(y,ranks[hours_research_minimum(tech)]);
}

/* Show terms that depend on a second investment before the owner signs.
 * A wet route can contain several individually capped cuts. */
static void context(uint8_t y,uint8_t tech,uint8_t rank)
{
    if (tech==HX_GUNNERY && rank)
        change(y,"Patrol vs Wilds ","+",rank," guard");
    else if (tech==HX_DRAINAGE || tech==HX_SURVEY)
        hint(y,"Cuts cost at least $1 each.");
    else if (tech==HX_HAULAGE && rank)
        change(y,"Fast cart ","",200u+rank*20u,"% of base");
    else if (tech==HX_DISCIPLINE && rank>=3u)
        row(y,"Idle officers recover");
}

static const char *research_state(uint8_t check)
{
    if (check==NEED_TECH) return "Study required";
    if (check==SHORT_CASH) return "Short of cash";
    if (check==FULL) return "Patent complete";
    if (check==CLOSED) return "Patent book closed";
    return "Terms available";
}

static void science(void)
{
    uint8_t tab=U.tab<HOURS_SCHOOLS ? U.tab : 0;
    headline(1,branches[tab]);
    status_line(2);
    for (uint8_t i=0;i<4u;++i) {
        uint8_t y=4u+i*3u;
        uint8_t tech=tab*4u+i, rank=hours_level(tech);
        option(y,PG_TECHNIQUE,tech,study_names[tech]);
        add(y,"    ");
        add(y,ranks[rank]);
        uint8_t price=hours_research_cost(tech);
        if (price) {
            row(y+1u,"Next ");
            money(y+1u,price);
            add(y+1u,"   ");
            uint8_t check=hours_research_check(tech);
            add(y+1u,research_state(check));
            if (check==NEED_TECH) requirement(y+2u,tech);
        } else row(y+1u,"Patent complete");
    }
}

static void technique(uint8_t tech)
{
    if (tech>=HX_TOTAL) {
        headline(1,"PATENT UNAVAILABLE");
        return;
    }
    uint8_t rank=hours_level(tech);
    uint8_t check=hours_research_check(tech);
    headline(1,study_names[tech]);
    status_line(2);
    gold(4,"Held ");
    add(4,ranks[rank]);
    effect(5,tech,rank);
    if (tech==HX_DISCIPLINE) row(7,"Drill stops until hand returns.");
    if (rank==HOURS_LEVELS) {
        gold(8,"Patent complete");
    } else {
        gold(8,"Next ");
        add(8,ranks[rank+1u]);
        effect(9,tech,rank+1u);
        requirement(11,tech);
        row(12,"Price ");
        money(12,hours_research_cost(tech));
        add(12,"   ");
        add(12,research_state(check));
    }
    context(13,tech,rank==HOURS_LEVELS ? rank : rank+1u);
    option(14,PG_MANUAL,HI_TECH_BASE+tech,"[i] Study notes");
    if (U.flags && !U.depth) {
        uint8_t fit=hours_field_installation(tech);
        if (fit) {
            row(15,"Pit fit "); money(15,fit);
            if (!rank) {
                add(15,"   Fit + rank ");
                money(15,(uint16_t)fit+hours_research_cost(tech));
            }
        }
    }
    if (check==OKAY) review(16,ACT_RESEARCH,tech,"Review purchase");
    else if (check==NEED_TECH) {
        uint8_t gate=hours_research_prereq(tech);
        option(16,PG_TECHNIQUE,gate,"Study ");
        add(16,study_names[gate]);
    }
}

void hours_page_science(void) MINE_BANKED
{
    if (U.page==PG_SCIENCE) science();
    else technique(U.ref);
}

void hours_research_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code!=ACT_RESEARCH || arg>=HX_TOTAL) return;
    uint8_t rank=hours_level(arg), check=hours_research_check(arg);
    gold(4,study_names[arg]);
    if (rank==HOURS_LEVELS) {
        row(5,"Patent complete");
        return;
    }

    row(5,"Held ");
    add(5,ranks[rank]);
    add(5,"    Next ");
    add(5,ranks[rank+1u]);
    effect(6,arg,rank+1u);
    requirement(8,arg);
    context(9,arg,rank+1u);
    uint8_t price=hours_research_cost(arg);
    row(10,"House pays ");
    money(10,price);
    if (check==OKAY) {
        row(11,"House after fee ");
        money(11,R.cash-price);
        if (arg==HX_DISCIPLINE) row(12,"Drill stops until hand returns.");
        row(13,"One rank for the whole House.");
    } else gold(11,research_state(check));
}
