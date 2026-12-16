#include "type.h"
#include "orders.h"
#include "leaders.h"
#include "workers.h"

static const char *const methods[HP_COUNT]={
    "Owner's instructions", "Thrift", "Yield", "Safer mining", "Fuel"
};

static const char *const reports[]={
    [HPO_NONE]="No order on file",
    [HPO_PROGRESS]="Work due at the next bell",
    [HPO_SIGNED]="Signed. Survey at next bell.",
    [HPO_DONE]="Project complete",
    [HPO_REVOKED]="Order withdrawn",
    [HPO_OFFICER]="Appointment ended",
    [HPO_DEBT]="Mine bills unpaid",
    [HPO_PLANT]="Plant needs repair",
    [HPO_CREW]="Paused. No hand free.",
    [HPO_FUEL]="Paused. Boiler out of coal.",
    [HPO_CASH]="Paused. House cash too low.",
    [HPO_BUDGET]="Project exceeds money left",
    [HPO_LIMIT]="Machine register full",
    [HPO_EMPTY]="No new seam found",
    [HPO_TECH]="Patent needed",
    [HPO_WATER]="Water needs drainage",
    [HPO_STONE]="Hard seam blocks cut",
    [HPO_ROUTE]="No sound route to the face",
    [HPO_RISK]="Pit too exposed",
    [HPO_RESERVE]="Mine short of wages",
    [HPO_RUNNING]="Working. No hand free.",
    [HPO_STAFFED]="Equipment staffed",
    [HPO_EXHAUSTED]="Lifetime limit used"
};

static const char *const work_names[]={
    "Survey", "Fit drill", "Lay rails", "Fit boiler", "Fit watch tower",
    "Fit crane", "Fit heavy drill", "Fit arc tower", "Fit fast cart",
    "Fit armoured lift", "Sink shaft", "Cut gallery", "Hang lamp",
    "Repair plant", "Cut coal by hand", "Post a hand"
};

static const char *report(uint8_t result)
{
    return result<sizeof reports/sizeof *reports ? reports[result] : reports[HPO_NONE];
}

static void officer(uint8_t y,uint8_t post)
{
    char name[HOURS_NAME_LENGTH];
    if (post && post<=STAFF) {
        hours_name(post-1u,name);
        row(y,name);
    } else if (post&HOURS_ARCHIVED_NAME) {
        hours_candidate_name(post&127u,name);
        row(y,name);
    } else row(y,"No steward appointed");
}

static uint8_t posted(uint8_t id)
{
    uint8_t seat=R.site[id].officer;
    return seat && seat<=STAFF && R.officer[seat-1u].hired &&
        R.officer[seat-1u].dead!=DEAD;
}

static uint8_t signing_open(void)
{
    return R.ready && !R.looking && !R.travelling && !R.route && !R.ending;
}

static uint8_t on_path(uint8_t page,uint8_t ref)
{
    if (U.page==page && U.ref==ref) return 1;
    for (uint8_t i=U.depth;i;--i) {
        const Bookmark *b=U.back+i-1u;
        if (b->page==PG_DESK || b->page==PG_GUIDE) break;
        if (b->page==page && b->ref==ref) return 1;
    }
    return 0;
}

static void position(uint8_t y,const char *label,uint8_t x,uint8_t depth)
{
    row(y,label);
    add(y,"column "); num(y,x);
    add(y," depth "); num(y,depth);
}

static void amount(uint8_t y,const char *label,uint16_t cost)
{
    row(y,label);
    money(y,cost);
}

static void priority(uint8_t y,uint8_t mode)
{
    gold(y,mode&HP_STANDING ? "Standing  /  " : "One project  /  ");
    add(y,methods[HP_BASE(mode)]);
}

static void next_job(uint8_t y,const HoursPlanQuote *q)
{
    row(y,q->result==HPO_PROGRESS ? "Next  " : "Proposed ");
    add(y,work_names[q->work]);
    add(y,"  "); money(y,q->cost);
    position(y+1u,"At ",q->x,q->y);
}

static void last_job(uint8_t y,const HoursPlanData *p,uint8_t standing)
{
    if (!p->work || p->work>HOURS_PLAN_POST) {
        row(y,"No job completed yet.");
        return;
    }
    row(y,"Done  ");
    add(y,work_names[p->work]);
    if (p->target_y)
        position(y+1u,standing ? "At " : "Project at ",p->target_x,p->target_y);
}

static void spend(uint8_t y,const HoursPlanData *p)
{
    amount(y,"House spent ",p->spent);
    if (p->budget) {
        add(y," of ");
        money(y,p->budget);
    }
}

static void drainage(uint8_t y,uint8_t saving)
{
    uint8_t topic=HI_TECH_BASE+HX_DRAINAGE;
    if (hours_level(HX_DRAINAGE)>=HOURS_LEVELS)
        option(y,PG_MANUAL,topic,"[i] Drainage rank V in force");
    else {
        option(y,PG_MANUAL,topic,"[i] Next Drainage rank saves ");
        money(y,saving);
    }
}

static void coal_bid(uint8_t y,uint8_t id)
{
    if (signing_open() && !on_path(PG_SUPPLY,id))
        option(y,PG_SUPPLY,HOURS_BID_REF(id),
               HRS.crew[id].rule ? "Review standing coal bid" : "Set a standing coal bid");
}

static void remedy(uint8_t y,uint8_t id,uint8_t result)
{
    switch (result) {
    case HPO_OFFICER:
        if (!posted(id) && !on_path(PG_POST,id))
            option(y,PG_POST,id,"Appoint an officer as steward");
        else row(y,"Sign with the current steward.");
        break;
    case HPO_CREW: case HPO_RUNNING:
        if (signing_open() && !on_path(PG_CREWS,id))
            option(y,PG_CREWS,id,"Hire or free a hand");
        else if (result==HPO_RUNNING) row(y,"Checks for a hand each shift.");
        else row(y,"Free a hand in the crew book.");
        break;
    case HPO_FUEL:
        if (signing_open() && !on_path(PG_SUPPLY,id))
            option(y,PG_SUPPLY,id,"Open the coal bunker");
        else row(y,"Supply coal from the bunker.");
        break;
    case HPO_DEBT: case HPO_PLANT:
        if (id==R.where && id==R.active && !on_path(PG_UPKEEP,id))
            option(y,PG_UPKEEP,id,result==HPO_DEBT ? "Review mine arrears" : "Review repairs");
        else row(y,"Visit to review mine service.");
        break;
    case HPO_RESERVE:
        if (id==R.where && id==R.active && !on_path(PG_WORKS,id))
            option(y,PG_WORKS,id,"Fund wages from the House");
        else row(y,"Visit to fund the mine.");
        break;
    case HPO_CASH:
        if (!on_path(PG_SHIFT,0)) option(y,PG_SHIFT,0,"Earn more House cash");
        else row(y,"Raise cash above the reserve.");
        break;
    case HPO_BUDGET:
        row(y,"Wait for cheaper work.");
        break;
    case HPO_EXHAUSTED:
        row(y,"Sign again for a new limit.");
        break;
    case HPO_LIMIT:
        row(y,"Retire a spent drill on site.");
        break;
    case HPO_EMPTY: case HPO_STONE: case HPO_ROUTE:
        row(y,"Survey another face on site.");
        break;
    case HPO_TECH:
        if (!on_path(PG_SCIENCE,0)) option(y,PG_SCIENCE,0,"Review patents");
        break;
    case HPO_WATER:
        if (!on_path(PG_TECHNIQUE,HX_DRAINAGE))
            option(y,PG_TECHNIQUE,HX_DRAINAGE,"Review the Drainage patent");
        break;
    case HPO_RISK:
        if (!on_path(PG_RISK,id)) option(y,PG_RISK,id,"Review the risk forecast");
        break;
    case HPO_STAFFED:
        row(y,"Surveys again next shift.");
        break;
    }
}

static uint8_t current(uint8_t id,HoursPlanQuote *q)
{
    const HoursPlanData *p=&HRS.plan[id];
    q->work=0;
    if (id!=R.where || id!=R.active || !hours_plan_pending(id)) return p->result;
    hours_plan_quote(id,p->mode,p->budget-p->spent,q);
    if (q->result!=HPO_PROGRESS) return q->result;
    return p->result==HPO_SIGNED || p->result==HPO_STAFFED ? p->result : HPO_PROGRESS;
}

static void filed(uint8_t id)
{
    const HoursPlanData *p=&HRS.plan[id];
    uint8_t pending=hours_plan_pending(id);
    HoursPlanQuote q;
    uint8_t result=current(id,&q);
    headline(1,site(id));
    gold(2,p->work && !p->officer ? "Owner's job complete" : report(result));
    if (HP_BASE(p->mode)) priority(4,p->mode);
    if (p->officer) officer(5,p->officer);
    if (p->work && !p->officer) amount(6,"House paid ",p->spent);
    else if (p->budget) spend(6,p);
    if (p->mode || p->work || p->result==HPO_REVOKED)
        last_job(7,p,p->mode&HP_STANDING);
    if (q.work) {
        next_job(9,&q);
        if (q.x!=q.target_x || q.y!=q.target_y)
            position(11,"Project at ",q.target_x,q.target_y);
    }
    else if (pending && id!=R.where && result==HPO_PROGRESS)
        row(9,"Next job surveyed at the mine.");
    remedy(12,id,result);
    if (pending && signing_open())
        review(13,ACT_PLAN,HOURS_PLAN_ARG(id,HP_NONE),"Withdraw work order");
    if (!on_path(PG_PLANS,id)) option(14,PG_PLANS,id,"Plans and budget");
    option(15,PG_MANUAL,HI_PLAN,"[i] How work orders work");
}

void hours_page_plans(void) MINE_BANKED
{
    uint8_t id=U.ref;
    if (id>=PITS || !R.site[id].owned) {
        headline(1,"No claim to survey");
        option(13,PG_TITLES,0,"All holdings");
        return;
    }
    if (U.page==PG_ORDERS) {
        filed(id);
        return;
    }
    uint8_t mode=U.tab ? HP_STANDING : 0u;
    headline(1,"Steward plans");
    gold(2,site(id));
    if (!posted(id) && signing_open())
        option(5,PG_POST,id,"Appoint an officer as steward");
    review(6,ACT_PLAN,HOURS_PLAN_ARG(id,mode|HP_THRIFT),"Thrift  /  least cost");
    review(7,ACT_PLAN,HOURS_PLAN_ARG(id,mode|HP_YIELD),"Yield  /  best return");
    review(8,ACT_PLAN,HOURS_PLAN_ARG(id,mode|HP_SAFETY),methods[HP_SAFETY]);
    review(9,ACT_PLAN,HOURS_PLAN_ARG(id,mode|HP_FUEL),"Fuel  /  find coal");
    if (!U.tab && id==R.where && id==R.active && !hours_plan_pending(id))
        review(10,ACT_LOCAL_BUILD,id,"Order one job yourself");
    if (!on_path(PG_ORDERS,id)) option(11,PG_ORDERS,id,"Read work order");
    if (U.tab) coal_bid(12,id);
    option(13,PG_MANUAL,HI_PLAN,"[i] How work orders work");
    if (signing_open() && !on_path(PG_CREWS,id))
        option(14,PG_CREWS,id,"Crew, wages and stations");
}

static void review_terms(uint8_t id,uint8_t standing,uint8_t cap,const HoursPlanQuote *q)
{
    amount(7,standing ? "Lifetime House limit " : "Project House limit ",cap);
    row(8,"The House keeps $12 in cash.");
    row(9,"Up to one job per shift.");
    if (standing) {
        row(10,"Repairs and digging share");
        row(11,"one limit. It never renews.");
    } else row(10,"Stops after one project.");
    row(12,"You hire any extra hands.");
    amount(13,"Mine pays per away shift ",hours_crew_pay(id));
    row(14,"Coal costs extra.");
    row(15,"Only you can take a loan.");
    if (q->drainage&HPD_WET_PLAN) drainage(16,q->drainage&HPD_SAVING_MASK);
}

uint8_t hours_plan_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t local=code==ACT_LOCAL_BUILD;
    uint8_t id=local ? arg : arg>>4;
    uint8_t mode=local ? HP_THRIFT : arg&15u;
    uint8_t standing=mode&HP_STANDING;
    if (id>=PITS || !R.site[id].owned || HP_BASE(mode)>=HP_COUNT || (standing && !HP_BASE(mode))) {
        row(4,"No claim at this address.");
        return BAD_SITE;
    }
    gold(4,site(id));
    if (!signing_open()) {
        row(5,"Orders are closed here.");
        return NOT_READY;
    }
    if (!mode) {
        if (!hours_plan_pending(id)) return ALREADY;
        gold(5,"Withdraw the work order");
        spend(6,&HRS.plan[id]);
        row(7,"Completed work stays.");
        row(8,"Further jobs stop at once.");
        row(9,"No charge to withdraw.");
        row(10,"Wages and coal bids continue.");
        return OKAY;
    }
    if (local) gold(5,"Order one job yourself");
    else priority(5,mode);
    if (hours_plan_pending(id)) {
        row(6,"A work order is still active.");
        row(7,"Withdraw it before signing.");
        if (!on_path(PG_ORDERS,id)) option(12,PG_ORDERS,id,"Read or withdraw the order");
        return ALREADY;
    }
    if (!local) {
        officer(6,R.site[id].officer);
        if (!posted(id)) {
            remedy(10,id,HPO_OFFICER);
            return NO_OFFICER;
        }
    } else if (id!=R.where || id!=R.active) return BAD_SITE;

    uint8_t cap=hours_plan_cap(mode);
    uint8_t present=id==R.where && id==R.active;
    HoursPlanQuote q={0};
    if (present) hours_plan_quote(id,mode,cap,&q);
    if (U.tab && !local) {
        review_terms(id,standing,cap,&q);
        return OKAY;
    }

    if (!local) {
        amount(7,standing ? "Lifetime " : "Limit ",cap);
        add(7,". House keeps $12.");
        row(8,"Up to 1 job each shift.");
        row(9,standing ? "Covers repairs and new work." : "Ends when the project is done.");
    } else row(8,"Paid by House. Keep $12.");
    uint8_t y=local ? 9u : 10u;
    if (!present) row(y++,"Survey at the next shift bell.");
    else if (q.work) {
        if (local) {
            row(y,work_names[q.work]); add(y,"  "); money(y,q.cost);
            position(y+1u,"At ",q.x,q.y);
        } else next_job(y,&q);
        y+=2u;
        if (!local && (q.x!=q.target_x || q.y!=q.target_y))
            position(y++,"Project at ",q.target_x,q.target_y);
        if (q.result==HPO_PROGRESS && !local)
            amount(y++,"Project estimate ",q.total);
    }
    if (present && q.result!=HPO_PROGRESS) {
        gold(y++,report(q.result));
        if (y<14u) remedy(y++,id,q.result);
    }
    if (local) {
        if (q.result==HPO_PROGRESS && (q.drainage&HPD_WET_JOB))
            drainage(13,!!(q.drainage&HPD_JOB_SAVES));
        return q.result==HPO_PROGRESS ? OKAY : NOT_READY;
    }
    if (y<14u) row(y,"Hiring, wages and coal extra.");
    if (standing) coal_bid(3,id);
    return OKAY;
}

void hours_plan_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t local=code==ACT_LOCAL_BUILD;
    uint8_t id=local ? arg : arg>>4;
    if (id>=PITS || !R.site[id].owned) return;
    uint8_t mode=arg&15u;
    const HoursPlanData *p=&HRS.plan[id];
    gold(4,site(id));
    if (local) {
        gold(5,"Owner's job complete");
        amount(6,"House paid ",R.act_cost);
        last_job(7,p,0);
    } else if (!mode) {
        gold(5,"Work order withdrawn");
        spend(6,p);
        row(8,"Further work stopped.");
        row(9,"Completed work stays.");
        row(10,"Wages and coal bids continue.");
    } else {
        HoursPlanQuote q;
        uint8_t result=current(id,&q);
        priority(5,mode);
        gold(6,report(result));
        spend(7,p);
        last_job(8,p,mode&HP_STANDING);
        if (q.work) {
            next_job(10,&q);
            if (q.x!=q.target_x || q.y!=q.target_y)
                position(12,"Project at ",q.target_x,q.target_y);
        }
        remedy(13,id,result);
    }
    if (!on_path(PG_ORDERS,id)) option(14,PG_ORDERS,id,"Read the work order");
}
