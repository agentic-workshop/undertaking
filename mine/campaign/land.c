#include "type.h"

#include "country.h"

static void charter(uint8_t y,uint8_t p)
{
    if (p<DISTRICT) {
        const Holding *h=&R.site[p];
        row(y,p<PITS ? wares[R.mineral[p]] : p==DEPOT_YARD ? "Freight" : "Telegraph");
        if (h->owned) { add(y,"    "); add(y,faults[h->known.fault]); }
        else { add(y,"    Lease "); money(y,campaign_price(p)); }
    } else if (p==CITY) row(y,"Market, workshops & council");
    else if (p==CHAPEL) row(y,"A refuge for broken oaths");
    else if (p==PEAK) row(y,R.crisis ? "It can hear you." : "The old road is barred.");
    else country_label(y,U.page==PG_RIDE ? U.ref : R.focus);
}

static void atlas(void)
{
    uint8_t p=campaign_at(R.focus);
    art(I_MAP,14,place(p));
    charter(15,p);
    if (R.home==R.focus) gold(16,"Here");
    else {
        uint8_t t=campaign_turns(R.home,R.focus);
        gold(16,"Trip   "); num(16,t); add(16,t==1u ? " shift" : " shifts");
    }
    add(16,"    "); money(16,R.cash);
    if (R.crisis) { add(16,"   T"); num(16,R.clock); }
    footer("A Visit    B Back    Sel House");
}

static void ride(void)
{
    uint8_t p=campaign_at(U.ref),time=campaign_turns(R.home,U.ref);
    art(I_EXPRESS,5,place(p));
    status_line(6);
    charter(8,p);
    uint8_t distance=campaign_distance(R.home,U.ref);
    caption(9,"Distance   ",distance); add(9,distance==1u ? " hex" : " hexes");
    caption(10,"Travel   ",time); add(10,time>1u ? " shifts" : " shift");
    caption(11,"Arrival   Shift ",R.turn+time);
    if (R.crisis && R.clock<=time) gold(12,"You will not survive.");
    else hint(12,"Every holding keeps working.");
    order(14,ACT_TRAVEL,U.ref,"Set out");
    option(15,OP_BACK,0,"Stay here");
    footer("A Confirm     B Cancel");
}

static void mine(void)
{
    uint8_t id=R.where;
    const Holding *h=&R.site[id];
    art(I_PIT,5,site(id));
    status_line(6);
    row(7,"Pit   "); money(7,mine_sim.cash); add(7,"    "); add(7,wares[h->product]);
    add(7,"   "); num(7,h->known.stock);
    gold(8,faults[h->fault]); add(8,"    "); add(8,person(h->officer));
    option(9,PG_WORKS,id,"Mine works");
    order(10,ACT_WAIT,1,"Run one shift");
    option(11,OP_ENTER,0,"Take command");
    option(12,PG_UPKEEP,id,"Service & patrols");
    option(13,PG_POST,id,"Appoint a steward");
    option(14,PG_REPORT,id,"Pit statement");
    option(15,PG_WORLD,0,"Regional map");
    option(16,OP_DESK,0,"House desk");
    footer("B Mine    Sel House    Start Save");
}

static void works(void)
{
    uint8_t id=R.where;
    art(I_RAIL,5,"MINE WORKS");
    status_line(6);
    row(7,"Pit   "); money(7,mine_sim.cash);
    add(7,"   Arrears   "); money(7,mine_sim.debt);
    hint(8,"The crew keep at least $24.");
    order(10,ACT_WITHDRAW,id,"Draw surplus    "); money(10,sim_investment_cash());
    order(11,ACT_DEPOSIT,id,"Send to pit    $24");
    if (campaign_east_drill()) hint(12,"East drill installed");
    else review(12,ACT_LOCAL_BUILD,id,"East gallery    $23");
    option(13,PG_UPKEEP,id,"Service & patrols");
    if (!id) option(14,PG_NOTE,0,"Opening agreement");
    option(15,PG_SHIFT,0,"Run the works");
    option(16,OP_ENTER,0,"Take command");
}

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
    gold(7,loans[house.loan]); add(7,"    Due   ");
    if (house.loan==TITHES) { num(7,l->balance); add(7,l->balance==1 ? " load" : " loads"); }
    else money(7,l->balance);
    row(8,"Taken to date    "); money(8,l->note);
    row(10,!house.loan ? "Paid from the pit till." : house.loan==TITHES ? "The first three shipments." :
           house.loan==CLUB_NOTE ? "One half of every sale." : "One quarter of every sale.");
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
        order(13,ACT_RETIRE,0,"Settle now   "); money(13,l->balance);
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
