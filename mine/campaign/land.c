#include "pit_stock.h"

#include "country.h"
#include "reach.h"
#include "rail.h"
#ifdef MINE_HOURS
#include "hours/leaders.h"
#include "hours/condition.h"
#include "menu/cash.h"
#endif

static void charter(uint8_t y,uint8_t p)
{
    if (p<DISTRICT) {
        const Holding *h=&R.site[p];
        row(y,p<PITS ? wares[R.mineral[p]] : p==DEPOT_YARD ? "Freight" : "Telegraph");
        if (h->owned) { add(y,"    "); add(y,faults[h->known.fault]); }
        else { add(y,"    Lease "); money(y,campaign_price(p)); }
    } else if (p==CITY) row(y,"Market, workshops & council");
    else if (p==CHAPEL) row(y,"A refuge for broken oaths");
#ifdef MINE_HOURS
    else if (p==PEAK) row(y,R.victory ? "Survey House and summit" : "Survey House open. Peak shut.");
#else
    else if (p==PEAK) row(y,R.crisis ? "It can hear you." : "The old road is barred.");
#endif
    else country_label(y,U.page==PG_RIDE ? U.ref : R.focus);
}

static void plot(uint8_t n)
{
    headline(14,"From   ");
    reach_name(14,U.anchor);
    if (n<STATIONS && n!=U.anchor) {
        uint8_t lift=rail_linked(U.anchor,n);
        row(15,"To   "); reach_name(15,n);
        uint8_t cost=rail_price(U.anchor,n);
        gold(16,lift ? "Lift   +" : "Build   ");
        money(16,lift ? cost/3u : cost);
        add(16,"   House "); money(16,R.cash);
        footer("A Review   B Cancel");
    } else {
        row(15,"Select a second station.");
        gold(16,U.overlay ? "A+B   Inspect terrain" : "A+B   See every station");
        footer("D-pad Plot  A Review  B Cancel");
    }
}

static void atlas(void)
{
    uint8_t h=R.focus,n=reach_node(h);
    art(I_MAP,14,"");
    if (U.anchor<STATIONS) { plot(n); return; }
    reach_name(14,n);
    if (h<HEXES) charter(15,n); else reach_sign(15,h);
    if (R.home==h) gold(16,"Here");
    else {
        uint8_t t=campaign_turns(R.home,h);
        uint8_t train=rail_service(reach_node(R.home),n);
        gold(16,train && train==t ? (train==1 ? "Direct  " : train==2 ? "Change  " : "Night  ") : "Road  ");
        num(16,t); add(16,t==1u ? " shift" : " shifts");
    }
    add(16,"    "); money(16,R.cash);
    if (R.crisis) {
#ifdef MINE_HOURS
        add(16,"  "); num(16,R.clock); add(16," left");
#else
        add(16,"   T"); num(16,R.clock);
#endif
    }
#ifdef MINE_HOURS
    footer("A Actions  B Back  A+B Lens");
#else
    footer(n<STATIONS ? "A Visit / rail   B Back   Sel House" : "A Visit    B Back    Sel House");
#endif
}

static void ride(void)
{
    uint8_t h=U.ref,n=reach_node(h),time=campaign_turns(R.home,h);
    uint8_t train=rail_service(reach_node(R.home),n);
    art(train && train==time ? I_EXPRESS : I_ROAD,5,"");
    reach_name(5,n);
    status_line(6);
    if (h<HEXES) charter(7,n); else reach_sign(7,h);
    uint8_t distance=campaign_distance(R.home,h);
    if (!distance) {
        gold(8,"Your present location");
        hint(9,"Choose a calling or plot");
        hint(10,"a line to another station.");
        option(12,OP_HERE,0,"Enter");
    } else {
#ifdef MINE_HOURS
        caption(8,train && train==time ? "Train   " : "Road   ",distance);
        add(8,distance==1u ? " hex   No fare" : " hexes   No fare");
#else
        caption(8,"Distance   ",distance); add(8,distance==1u ? " hex   " : " hexes   ");
        add(8,train && train==time ? "Train" : "Road");
#endif
        caption(9,"Trip   ",time); add(9,time>1u ? " shifts" : " shift");
        add(9,"    Arrive "); num(9,R.turn+time);
        if (R.crisis && R.clock<=time) gold(10,"You will not survive.");
        else if (train && train==time) hint(10,train==1 ? "A through train." : train==2 ? "Change trains once." : "Take the night sleeper.");
#ifdef MINE_HOURS
        else hint(10,"Mines can earn and pay wages.");
#else
        else hint(10,"Every holding keeps working.");
#endif
        order(12,ACT_TRAVEL,h,"Set out");
    }
    if (n<STATIONS) {
        option(13,OP_PLAN,n,"Plot a line from here");
        option(14,PG_LINES,n,"Railway network");
        if (n>=PLACES) option(15,PG_SERVICE,n,"The local charter");
    }
#ifndef MINE_HOURS
    option(16,OP_BACK,0,"Return");
#endif
    footer("A Choose   B Cancel");
}

static void mine(void)
{
    uint8_t id=R.where;
    const Holding *h=&R.site[id];
    art(I_PIT,5,site(id));
    status_line(6);
    pit_stock(7,h);
#ifdef MINE_HOURS
    uint8_t station=NONE;
    gold(8,rig_caption(hours_rig_check(id,&station)));
#else
    gold(8,faults[h->fault]);
#endif
#ifdef MINE_HOURS
    if (h->officer) { add(8,"   Steward "); add(8,person(h->officer)); }
    else add(8,"    No steward");
#else
    add(8,"    "); add(8,person(h->officer));
#endif
    option(9,PG_WORKS,id,"Mine works    Pit till "); money(9,mine_sim.cash);
#ifdef MINE_HOURS
    option(10,PG_SHIFT,0,"Run shifts and paid jobs");
#else
    order(10,ACT_WAIT,1,"Run one shift");
#endif
    option(11,OP_ENTER,0,"Enter live mine");
    option(12,PG_UPKEEP,id,"Service & patrols");
#ifdef MINE_HOURS
    option(13,PG_SUPPLY,id,"Coal orders");
#else
    option(13,PG_POST,id,"Appoint a steward");
#endif
    option(14,PG_REPORT,id,"Pit statement");
    if (U.has_bill && id==R.active) pit_receipt(14,h,1);
    option(15,PG_WORLD,0,"Regional map");
#ifdef MINE_HOURS
    option(16,PG_SHEET,SHEET_SITE+id,"Mine sheet");
#else
    option(16,OP_DESK,0,"House desk");
#endif
#ifdef MINE_HOURS
    footer("B Mine    Sel Core    Start Journal");
#else
    footer("B Mine    Sel House    Start Save");
#endif
}

static void works(void)
{
    uint8_t id=R.where;
    art(I_RAIL,5,"MINE WORKS");
    status_line(6);
#ifdef MINE_HOURS
    gold(6,"House "); money(6,R.cash);
    add(6,"   Mine "); money(6,mine_sim.cash);
    row(7,"Unpaid bills "); money(7,mine_sim.debt);
    option(8,PG_MANUAL,HI_EXPENSE_LINE,"[i] Next bills    "); money(8,pit_expense());
    option(9,PG_PLANS,id,"Survey and work orders");
#else
    row(7,"Pit   "); money(7,mine_sim.cash);
    add(7,"   Arrears   "); money(7,mine_sim.debt);
    hint(8,"The crew keep at least $24.");
#ifdef MINE_TRIAL
    if (TRIAL_ON(T_STEWARD) && id<PITS) {
        uint8_t permit=R.trial_permit[id];
        if (permit==PERMIT_DONE) hint(9,"East permit completed");
        else if (permit && permit<=STAFF) {
            uint8_t gate=trial_local_service();
            if (gate==NO_DRILL) hint(8,"Check the East face.");
            else if (gate==NOT_READY || gate==OVERDRAWN) hint(8,"Permit awaits service.");
            else if (R.cash<35u || gate==NO_TRANSFER) hint(8,"Permit awaits cash.");
            else {
                caption(8,"West ore   ",world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y));
                add(8,"   Build at 12 or less");
            }
            review(9,ACT_WARRANT,id,"Revoke East permit");
        } else if (permit==PERMIT_REVIEW) review(9,ACT_WARRANT,id,"Review blocked East permit");
        else review(9,ACT_WARRANT,id,"Survey East permit   $23");
    }
#endif
#endif
#ifdef MINE_HOURS
    timed_order(10,ACT_WITHDRAW,id,"Send spare cash    "); money(10,pit_transfer(0));
    timed_order(11,ACT_DEPOSIT,id,"House to mine    $24");
    timed_order(12,ACT_WITHDRAW,PIT_ALL|id,"Send all to House    "); money(12,mine_sim.cash);
#else
    timed_order(10,ACT_WITHDRAW,id,"Draw surplus    "); money(10,sim_investment_cash());
    timed_order(11,ACT_DEPOSIT,id,"Send to pit    $24");
    if (campaign_east_drill()) hint(12,"East drill installed");
    else review(12,ACT_LOCAL_BUILD,id,"East gallery    $23");
#endif
    option(13,PG_UPKEEP,id,"Service & patrols");
    if (!id) option(14,PG_NOTE,0,"Opening agreement");
#ifdef MINE_HOURS
    option(15,PG_CREWS,id,"Crew and stations");
    option(16,PG_MANUAL,HI_REMIT,"[i] Automatic transfers");
#else
    option(15,PG_SHIFT,0,"Run the works");
    option(16,OP_ENTER,0,"Enter live mine");
#endif
}

#ifdef MINE_HOURS
static void care(void)
{
    uint8_t id=U.ref;
    const Holding *h=&R.site[id];
    art(id<PITS ? I_CAVE : I_RAIL,5,0);
    headline(6,site(id));
    if (U.tab) {
        option(7,PG_MANUAL,HI_GRADE,"[i] Holding grade "); num(7,h->rank);
        add(7,"/3");
        option(8,PG_MANUAL,HI_PATROL,"[i] Patrol terms");
        option(9,PG_MANUAL,HI_CASH,"[i] House cash "); money(9,R.cash);
        if (h->rank<3u) {
            review(12,ACT_UPGRADE,id,"Raise grade "); money(12,campaign_cost(id));
        } else hint(12,"At full grade.");
        if (R.travelling || R.where!=(id<DISTRICT ? id : CITY))
            hint(14,"Visit this holding to hire.");
        else if (h->patrol) caption(14,"Patrol checks left ",h->patrol);
        else review(14,ACT_GUARD,id,"Hire patrol $12");
        option(15,PG_SECURITY,id,"Permanent works and gear");
        option(16,PG_SHEET,SHEET_SITE+id,"Holding sheet");
        return;
    }
    uint8_t station=NONE;
    uint8_t state=id<PITS ? hours_rig_check(id,&station) : h->fault;
    option(7,PG_MANUAL,HI_REPAIR,"[i] Condition ");
    add(7,rig_caption(state));
    if (h->fault && h->fault!=DRY) {
        option(8,PG_MANUAL,HI_HAZARD,"[i] Severity "); num(8,h->strength);
        option(9,PG_MANUAL,HI_BILL,"[i] Service bill ");
        money(9,id<PITS && h->fault==STRIKE ? mine_sim.debt : campaign_bill(id));
        review(10,ACT_REPAIR,id,"Review repair bill");
        if (id<PITS && h->fault==STRIKE && mine_sim.debt) {
            review(11,ACT_RELIEVE,id,"Settle and add $24");
        }
    } else {
        if (state==HP_BROKEN) option(9,OP_ENTER,station+1u,"Go to broken machine");
        else if (state==HP_CUT) option(9,OP_ENTER,station+1u,"Reconnect the rig");
        else if (state==HP_VACANT) option(9,PG_CREWS,id,"Post a hand to a rig");
        else if (state==HP_COLD) option(9,PG_SUPPLY,id,"Replenish the bunker");
        else if (state>=HP_NO_RIG) option(9,PG_WORKS,id,"Open new ground");
        else hint(9,"No repairs due.");
        option(10,PG_SHEET,SHEET_SITE+id,"Inspect the holding");
    }
    option(12,PG_MANUAL,HI_AUTHORITY,"[i] Authority ");
    num(12,h->officer ? hours_leader_filed(h->officer-1u,id) : 0);
    add(12,"   "); add(12,person(h->officer));
    option(13,PG_POST,id,"Choose a steward");
    option(14,PG_RISK,id,"Forecast and patrols");
    option(15,PG_SHIFT,0,"Run the works");
    option(16,PG_REPORT,id,"Latest ledger");
}
#else
static void care(void)
{
    uint8_t id=U.ref;
    const Holding *h=&R.site[id];
    art(id<PITS ? I_CAVE : I_RAIL,5,site(id));
    status_line(6);
    row(7,faults[h->fault]);
    if (h->fault) { add(7,"   Severity   "); num(7,h->strength); }
    caption(8,"Grade ",h->rank); add(8,"   Patrols left "); num(8,h->patrol);
    caption(9,"Steward authority   ",campaign_grade(id));
    if (h->fault==DRY) {
        gold(10,"Reach fresh ore or relight.");
        option(11,PG_WORKS,id,"Open new ground");
    } else if (h->fault) {
        order(11,ACT_REPAIR,id,"Restore service    ");
        money(11,id<PITS && h->fault==STRIKE ? mine_sim.debt : campaign_bill(id));
    } else {
        if (!h->patrol) gold(10,"Severe trouble can kill.");
        hint(11,h->patrol ? "In service" : "Patrols cut risk by three.");
    }
    if (h->rank<3u) {
        review(12,ACT_UPGRADE,id,"Raise grade    "); money(12,campaign_cost(id));
    } else hint(12,"At full grade");
    if (!h->patrol) review(13,ACT_GUARD,id,"Two patrols    $12");
    option(14,PG_POST,id,"Appoint a steward");
    option(15,PG_SHIFT,0,"Run the works");
    option(16,PG_REPORT,id,"Latest ledger");
}
#endif

static void land(void)
{
    uint8_t p=R.where;
    const Holding *h=&R.site[p];
    art(p<PITS ? I_PIT : p==DEPOT_YARD ? I_DOCK : I_RAIL,5,site(p));
    status_line(6);
    charter(7,p);
    if (p<PITS) {
        row(8,"A working drill, a new face");
        row(9,"and $28 in the pit till.");
    } else if (p==DEPOT_YARD) {
        row(8,"Long rides take less time.");
        row(9,"Away pits save $2 per load.");
    } else {
        row(8,"Mail is a shift faster.");
        row(9,"One shift at grade two.");
    }
    if (!h->owned) {
        review(11,ACT_BUY,p,"Take the lease    "); money(11,campaign_price(p));
        option(12,OP_TOWN,0,"Ride to Saint Orra");
    } else {
        option(11,PG_UPKEEP,p,"Service & patrols");
        option(12,PG_POST,p,"Appoint a steward");
        option(13,PG_REPORT,p,"See statement");
    }
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_WORLD,0,"Regional map");
    option(16,OP_DESK,0,"House desk");
}

static void note(void)
{
    const Ledger *l=&R.site[0].known;
    art(I_PAPER,5,"THE FIRST NOTE");
    row(6,site(0)); add(6,"    Shift "); num(6,l->tick);
    gold(7,loans[house.loan]);
#ifdef MINE_HOURS
    if (house.loan && house.loan!=TITHES) add(7," note");
#endif
    add(7,"    Due   ");
    if (house.loan==TITHES) { num(7,l->balance); add(7,l->balance==1 ? " load" : " loads"); }
    else money(7,l->balance);
    row(8,"Taken to date    "); money(8,l->note);
#ifdef MINE_HOURS
    /* A distant note must agree with the balance in the delivered report.
     * The original lender stays on the deed after the final payment. */
    row(10,!house.loan ? "Paid from the pit till." :
           !l->balance ? "No more sale deductions." :
           house.loan==TITHES ? "Well takes whole loads." :
           house.loan==CLUB_NOTE ? "Club takes 50% per sale." : "Bank takes 25% per sale.");
#else
    row(10,!house.loan ? "Paid from the pit till." : house.loan==TITHES ? "The first three shipments." :
           house.loan==CLUB_NOTE ? "One half of every sale." : "One quarter of every sale.");
#endif
    if (house.loan==GROWTH_NOTE) {
        if (l->audit==AUDIT_CALLED) gold(11,"Misuse found. $40 called.");
        else if (l->audit==AUDIT_CLEAR) gold(11,"Inspection passed.");
        else if (l->audit==AUDIT_SKIPPED) hint(11,"No inspection on sale 2.");
        else if (l->balance) {
            hint(11,"Sale 2 may test expansion.");
            hint(12,"No new drill? $40 called.");
        }
    }
    if (R.where!=HOME_PIT) option(13,OP_ATLAS,HOME_PIT,"Visit first pit");
    else if (l->balance && house.loan!=TITHES) {
        timed_order(13,ACT_RETIRE,0,"Settle now   "); money(13,l->balance);
    } else hint(13,l->balance ? "Payable in kind" : "Paid in full");
    status_line(15);
    option(16,OP_BACK,0,"File this note");
}

void page_land(void) MINE_BANKED
{
    switch (U.page) {
    case PG_WORLD: atlas(); break;
    case PG_RIDE: ride(); break;
    case PG_MINE: mine(); break;
    case PG_WORKS: works(); break;
    case PG_UPKEEP: care(); break;
    case PG_LAND: land(); break;
    case PG_NOTE: note(); break;
    case PG_WILD: country_page(); break;
    }
}
