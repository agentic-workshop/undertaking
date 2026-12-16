#include "type.h"
#include "orders.h"
#include "leaders.h"

static const char *const methods[HP_COUNT]={
    "Owner's instructions", "Thrift", "Yield", "Protection", "Fuel"
};

static const char *const reports[]={
    "No order on file", "Work in hand", "Survey due next shift",
    "Instruction completed", "Instruction revoked", "Appointment ended",
    "Service arrears", "Plant needs repair", "No hand free",
    "Bunker empty", "House reserve holds", "Mandate cap reached",
    "Machine register full", "No new seam found", "Patent needed",
    "Water needs drainage", "Hard seam blocks cut", "No sound route",
    "Pit too exposed", "Mine cannot pay its crew"
};

static const char *const work_names[]={
    "Survey", "Fit drill", "Lay rails", "Fit boiler", "Fit watch tower",
    "Fit crane", "Fit heavy drill", "Fit arc tower", "Fit fast cart",
    "Fit armoured lift", "Sink shaft", "Cut gallery", "Hang lamp",
    "Repair plant"
};

static const char *report(uint8_t result)
{
    return result<sizeof reports/sizeof *reports ? reports[result] : reports[HPO_NONE];
}

static void officer(uint8_t y,uint8_t post)
{
    char name[24];
    if (post && post<=STAFF) {
        hours_name(post-1u,name);
        row(y,name);
    } else if (post&HOURS_ARCHIVED_NAME) {
        hours_candidate_name(post&127u,name);
        row(y,name);
    } else row(y,"No steward appointed");
}

static void position(uint8_t y,uint8_t x,uint8_t depth)
{
    caption(y,"Column ",x);
    add(y,"  Depth ");
    num(y,depth);
}

static void amount(uint8_t y,const char *label,uint8_t cost)
{
    row(y,label);
    money(y,cost);
}

static void drainage_quote(uint8_t y,uint8_t drainage,uint8_t local)
{
    static const char *const ranks[]={"I","II","III","IV","V"};
    uint8_t rank=hours_level(HX_DRAINAGE);
    uint8_t topic=HI_TECH_BASE+HX_DRAINAGE;
    if (rank>=HOURS_LEVELS) {
        option(y,PG_MANUAL,topic,"[i] Drainage V in force  $0 more");
        return;
    }
    option(y,PG_MANUAL,topic,"[i] Next Drainage ");
    add(y,ranks[rank]);
    add(y," saves ");
    money(y,local ? !!(drainage&HPD_JOB_SAVES) : drainage&HPD_SAVING_MASK);
}

static void filed(uint8_t id)
{
    const HoursPlanData *p=&HRS.plan[id];
    headline(1,"WORK ORDERS");
    gold(2,site(id));
    gold(4,methods[p->mode]);
    row(5,report(p->result));
    if (p->officer) officer(6,p->officer);
    if (p->work && p->work<=HOURS_PLAN_REPAIR) {
        row(7,"Last  ");
        add(7,work_names[p->work]);
    }
    if (p->target_y) position(8,p->target_x,p->target_y);
    if (p->budget) {
        amount(9,"House spent  ",p->spent);
        add(9," of ");
        money(9,p->budget);
    }
    if (hours_plan_pending(id))
        review(11,ACT_PLAN,HOURS_PLAN_ARG(id,HP_NONE),"Revoke instruction");
    option(12,PG_PLANS,id,"Survey and instruct");
    option(13,PG_MANUAL,HI_PLAN,"[i] Work orders");
    option(14,PG_MANUAL,HI_PURSE,"[i] House reserve");
}

void hours_page_plans(void) MINE_BANKED
{
    uint8_t id=U.ref;
    if (id>=PITS || !R.site[id].owned) {
        headline(1,"NO CLAIM TO SURVEY");
        option(13,PG_TITLES,0,"All holdings");
        return;
    }
    if (U.page==PG_ORDERS) {
        filed(id);
        return;
    }
    headline(1,"MINE PLANS");
    gold(2,site(id));
    officer(4,R.site[id].officer);
    row(5,report(HRS.plan[id].result));
    if (!hours_plan_pending(id)) {
        review(7,ACT_PLAN,HOURS_PLAN_ARG(id,HP_THRIFT),"Thrift  /  least cost");
        review(8,ACT_PLAN,HOURS_PLAN_ARG(id,HP_YIELD),"Yield  /  best return");
        review(9,ACT_PLAN,HOURS_PLAN_ARG(id,HP_SAFETY),"Protection  /  safer work");
        review(10,ACT_PLAN,HOURS_PLAN_ARG(id,HP_FUEL),"Fuel  /  find coal");
        if (id==R.where && id==R.active)
            review(11,ACT_LOCAL_BUILD,id,"Order one job yourself");
    }
    option(12,PG_ORDERS,id,"Read work order");
    option(13,PG_CREWS,id,"Crew register");
    option(14,PG_SUPPLY,id,"Coal bunker");
    option(15,PG_MANUAL,HI_PLAN,"[i] Survey and plans");
}

void hours_plan_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t local=code==ACT_LOCAL_BUILD;
    uint8_t id=local ? arg : arg>>4;
    uint8_t mode=local ? HP_THRIFT : arg&15u;
    if (id>=PITS || !R.site[id].owned || mode>=HP_COUNT) {
        row(4,"No claim at this address.");
        return;
    }
    gold(4,site(id));
    if (!mode) {
        row(5,"Stop all further work.");
        amount(6,"Already spent  ",HRS.plan[id].spent);
        row(7,"Completed work stays in use.");
        row(9,"Charge today  $0");
        return;
    }
    uint8_t cap=hours_plan_cap(mode);
    gold(5,local ? "One job using the survey" : methods[mode]);
    if (local) row(6,"Owner commissions the work.");
    else officer(6,R.site[id].officer);
    uint8_t y=8;
    if (!local) {
        amount(7,"Cap  ",cap);
        add(7,"  /  Up to 1 job a shift");
    }
    if (id==R.where && id==R.active) {
        HoursPlanQuote q;
        hours_plan_quote(id,mode,cap,&q);
        if (q.work<=HOURS_PLAN_REPAIR && q.work) {
            row(y++,work_names[q.work]);
            position(y++,q.x,q.y);
            amount(y++,local ? "House charge  " : "First job  ",q.cost);
        }
        if (q.result!=HPO_PROGRESS) row(y++,report(q.result));
        else if (!local) {
            row(y,"Whole survey  ");
            money(y++,q.total);
        }
        if (q.drainage&(local ? HPD_WET_JOB : HPD_WET_PLAN))
            drainage_quote(y,q.drainage,local);
    } else row(y++,"Survey at the next shift.");
    row(13,"House keeps $12. Mine pays crew.");
}
