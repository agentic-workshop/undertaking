/* Quoted orders and posted results share one shape across the House. */
#include "type.h"
#include "cases.h"
#include "appeals.h"
#include "articles.h"
#include "talents.h"
#include "loyalty.h"
#include "security.h"
#include "relics.h"
#include "research.h"
#include "workers.h"
#include "fuel.h"
#include "standing.h"
#include "orders.h"
#include "leaders.h"
#include "regional.h"
#include "risk.h"
#include "socket.h"

static void duration(uint8_t code,uint8_t arg)
{
    uint8_t amount=hours_time(code,arg);
    if (code==ACT_PORT) amount=4;
    if (!amount) hint(14,"No time passes.");
    else {
        row(14,"Time  ");
        if (amount==4u) add(14,"1 shift");
        else { num(14,amount); add(14,"/4"); }
        if (R.crisis && R.clock<=1u && HRS.quarter+amount>=4u &&
            code!=ACT_WARD && !(code==ACT_RELIC && arg==HR_STILL_CLOCK))
            gold(15,"The last shift will end.");
        else {
            add(14,"    Used  "); num(14,HRS.quarter); add(14,"/4");
            if (HRS.quarter+amount>=4u) hint(15,"Closes this shift.");
        }
    }
}

/* The founding edition moved these goods immediately. A quarter can
 * now post wages and bills. Let the owner see the terms before paying. */
static void service(uint8_t code,uint8_t arg)
{
    uint16_t amount;
    switch (code) {
    case ACT_REPAIR: case ACT_RELIEVE:
        gold(4,site(arg));
        row(6,faults[R.site[arg].fault]);
        amount=arg<PITS && R.site[arg].fault==STRIKE ? mine_sim.debt : campaign_bill(arg);
        row(8,"Restore service    "); money(8,amount);
        if (code==ACT_RELIEVE) {
            row(9,"Add $24 to the pit till.");
            gold(11,"House pays    "); money(11,amount+24u);
            hint(12,"Check fuel before leaving.");
        } else if (arg<PITS && R.site[arg].fault==STRIKE) {
            row(10,"Pit till after    "); money(10,mine_sim.cash);
            gold(11,"Payroll can halt it again.");
            hint(12,"Settle and fund adds $24.");
        } else hint(10,"The House pays the bill.");
        break;
    case ACT_WITHDRAW:
        gold(4,site(arg)); amount=sim_investment_cash();
        row(6,"Move to House    "); money(6,amount);
        row(7,"Left in pit    "); money(7,mine_sim.cash-amount);
        if (!amount) gold(9,"No surplus to draw.");
        else hint(9,"Allow for wages and coal.");
        break;
    case ACT_DEPOSIT:
        gold(4,site(arg));
        row(6,"From House to pit    $24");
        row(8,"Pit till now    "); money(8,mine_sim.cash);
        if (mine_sim.debt) {
            row(9,"Arrears    "); money(9,mine_sim.debt);
            hint(11,"Restore service separately.");
        }
        break;
    case ACT_RETIRE: case ACT_SETTLE:
        gold(4,code==ACT_RETIRE ? "Founding agreement" : "Settle city debt");
        row(6,"Pay in full    "); money(6,code==ACT_RETIRE ? house.balance : R.debt);
        hint(8,"Paid from the House purse.");
        break;
    case ACT_WARD:
        gold(4,"An offering at Ash Chapel");
        caption(6,"Yield   ",trial_ward_price()); add(6," " WARE_TONIC);
        caption(7,"Held    ",R.inventory[TONIC]);
        caption(9,"Gain   ",5u+hours_level(HX_CHEMISTRY)); add(9," shifts");
        caption(10,"Time left now    ",R.clock);
        if (R.clock>28u) gold(12,"Offer at 28 or less.");
        break;
    case ACT_MERCY:
        gold(4,wards[arg]);
        row(6,"Call in 1 favour.");
        caption(7,"Leverage held    ",R.leverage);
        caption(9,"Support    ",R.votes[arg]); add(9,"   >   ");
        num(9,R.votes[arg]>2u ? 5u : R.votes[arg]+2u);
        if (R.site[DISTRICT+arg].fault) hint(11,"Repair to count this vote.");
        break;
    case ACT_MAKE: case ACT_AUTOMATE: {
        uint8_t good=GLASS+arg;
        const Holding *h=&R.site[DISTRICT+arg];
        gold(4,wards[arg]);
        if (code==ACT_AUTOMATE && h->autonomous) {
            row(6,"Stop the standing order.");
            row(8,"No fee to suspend.");
            break;
        }
        row(5,code==ACT_MAKE ? "One batch" : "One batch each shift");
        for (uint8_t i=0;i<2u;++i) {
            uint8_t ware=campaign_supplies(good,i);
            row(7u+i,"1 "); add(7u+i,wares[ware]);
            add(7u+i,"    Held "); num(7u+i,R.inventory[ware]);
        }
        caption(10,"Yield    ",socket_output(arg)); add(10," "); add(10,wares[good]);
        row(11,"Per batch    ");
        money(11,h->owned ? (code==ACT_AUTOMATE && !socket_quiet(arg)) : 4u);
        if (code==ACT_AUTOMATE)
            hint(12,h->officer ? "Arrives with the next post." : "Appoint a steward first.");
        break;
    }
    }
}

void hours_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    headline(0,"UNDER YOUR HAND");
    status_line(1);
    uint8_t check=OKAY;
    switch (code) {
    case ACT_REPAIR: case ACT_RELIEVE: case ACT_WITHDRAW: case ACT_DEPOSIT: case ACT_RETIRE:
    case ACT_MAKE: case ACT_MERCY: case ACT_AUTOMATE: case ACT_SETTLE:
    case ACT_WARD: service(code,arg); break;
    case ACT_GUARD: hours_guard_review(arg); break;
    case ACT_UPGRADE: hours_upgrade_review(arg); break;
    case ACT_OFFICE:
        if (arg>=HOURS_ARTICLE_ORDER) check=hours_article_review(arg);
        else hours_leader_review(code,arg);
        break;
    case ACT_ASSIGN: case ACT_RECRUIT: case ACT_RANK:
        hours_leader_review(code,arg); break;
    case ACT_RETIRE_STAFF:
        hours_leader_review(code,arg);
        check=hours_retirement_check(arg); break;
    case ACT_FAVOUR: hours_favour_review(code,arg); break;
    case ACT_PLAN: case ACT_LOCAL_BUILD: hours_plan_review(code,arg); break;
    case ACT_CREW:
        hours_crew_review(code,arg);
        check=hours_crew_quote(arg); break;
    case ACT_FUEL: check=hours_fuel_review(code,arg); break;
    case ACT_PLEDGE: check=hours_bid_review(arg); break;
    case ACT_CURATE: check=hours_appeal_review(arg); break;
    case ACT_CASE:
        hours_case_review(code,arg);
        check=hours_case_check(arg); break;
    case ACT_TRAIN: hours_training_review(code,arg); break;
    case ACT_SECURE: case ACT_BUREAU: hours_secure_review(code,arg); break;
    case ACT_RESEARCH:
        hours_research_review(code,arg);
        check=hours_research_check(arg); break;
    case ACT_POLICY:
        hours_talent_review(code,arg);
        check=hours_equip_quote(arg); break;
    case ACT_PORT: hours_region_review(code,arg); break;
    case ACT_RELIC: hours_relic_review(code,arg); break;
    default: U.invalid=252; return;
    }
    if (check==OKAY) {
        duration(code,arg);
        option(16,OP_ACCEPT,0,"Sign");
        footer(U.choices>1u ? "A Choose    B Cancel" : "A Sign    B Cancel");
    } else if (check==SHORT_CASH) {
        option(15,OP_BACK,0,"Return to the book");
        option(16,PG_SHIFT,0,R.where==CITY ? "Find work   $9 a shift" : "Find work   $6 a shift");
        footer("A Choose    B Back");
    } else {
        option(16,OP_BACK,0,"Return to the book");
        footer(U.choices>1u ? "A Choose    B Back" : "A or B    Back");
    }
}

static void wages(uint8_t arg)
{
    uint8_t pit=arg>>6;
    gold(4,site(pit));
    caption(6,"Hands retained    ",HRS.crew[pit].hands);
    caption(7,"Assigned    ",hours_crew_posted(pit));
    row(8,"Shift wages    "); money(8,hours_crew_pay(pit));
    row(9,"Hiring fee    "); money(9,R.act_cost);
    option(12,PG_SHEET,SHEET_CREW+pit,"Crew sheet");
}

void hours_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    char name[16];
    headline(0,"HOUSE RECORD");
    status_line(1);
    switch (code) {
    case ACT_GUARD: case ACT_UPGRADE:
        gold(4,site(arg));
        row(6,"House paid    "); money(6,R.act_cost);
        caption(7,"Grade    ",R.site[arg].rank);
        caption(8,"Patrols left    ",R.site[arg].patrol);
        option(12,PG_RISK,arg,"Read the new forecast"); break;
    case ACT_ASSIGN:
        gold(4,site(arg>>4));
        row(6,"Steward    "); add(6,person(arg&15u));
        if ((arg>>4)<TITLES) option(12,PG_RISK,arg>>4,"View the forecast");
        break;
    case ACT_RECRUIT: {
        uint8_t seat=R.act_value;
        hours_candidate_name(arg,name);
        gold(4,name);
        row(6,"Retainer    "); money(6,R.act_cost);
        row(8,"A post puts a skill to use.");
        if (seat) option(12,PG_OFFICER,seat-1u,"Choose an appointment");
        break;
    }
    case ACT_OFFICE:
        if (arg>=HOURS_ARTICLE_ORDER) {
            hours_article_receipt(arg);
            break;
        }
        gold(4,(arg&15u) ? "Office granted" : "Office relinquished");
        row(6,person(arg&15u));
        option(12,PG_SHEET,SHEET_HOUSE,"House sheet"); break;
    case ACT_RETIRE_STAFF:
        hours_candidate_name(R.act_value,name);
        gold(4,name);
        row(6,"Retired from the House.");
        row(8,"A seat is open.");
        option(12,PG_CANDIDATES,0,"Interview a successor"); break;
    case ACT_RANK:
        gold(4,person(arg+1u));
        caption(6,"Rank earned    ",R.act_value);
        row(7,"Fee    "); money(7,R.act_cost);
        option(12,PG_HOURS_DISPATCH,arg,"Review learned skills"); break;
    case ACT_FAVOUR: hours_favour_receipt(arg); break;
    case ACT_PLAN: case ACT_LOCAL_BUILD: {
        uint8_t pit=code==ACT_PLAN ? arg>>4 : arg;
        gold(4,site(pit));
        if (code==ACT_LOCAL_BUILD) {
            row(6,"House paid    "); money(6,R.act_cost);
        } else row(6,(arg&15u) ? "Instructions signed." : "Instructions withdrawn.");
        option(12,PG_ORDERS,pit,"Read the work order");
        break;
    }
    case ACT_CREW: wages(arg); break;
    case ACT_FUEL: hours_fuel_receipt(code,arg); break;
    case ACT_PLEDGE: hours_bid_receipt(arg); break;
    case ACT_RELIEVE:
        gold(4,site(arg));
        row(6,"Settled arrears    "); money(6,R.act_cost-24u);
        row(7,"Sent $24 to the pit.");
        row(9,"Pit till now    "); money(9,mine_sim.cash);
        option(11,PG_SUPPLY,arg,"Check bunker and orders"); break;
    case ACT_CASE: hours_case_receipt(arg); break;
    case ACT_CURATE: hours_appeal_receipt(arg); break;
    case ACT_TRAIN: hours_training_receipt(code,arg); break;
    case ACT_SECURE: case ACT_BUREAU: hours_secure_receipt(code,arg); break;
    case ACT_RESEARCH:
        hours_research_name(arg,name);
        gold(4,name);
        caption(6,"New rank    ",R.act_value);
        row(7,"House paid    "); money(7,R.act_cost);
        row(9,"Applies to all your leases.");
        option(12,PG_MANUAL,HI_TECH_BASE+arg,"[i] Read the patent"); break;
    case ACT_POLICY:
        gold(4,person((arg>>4)+1u));
        row(6,R.act_value ? "Skill equipped." : "Skill removed.");
        if (R.act_value) option(12,PG_MANUAL,HI_SKILL_BASE+R.act_value,"[i] Read the skill");
        break;
    case ACT_PORT: hours_region_receipt(arg); break;
    case ACT_RELIC: hours_relic_receipt(arg); break;
    default: U.invalid=251; return;
    }
    option(16,OP_BACK,0,"Close record");
    footer("A Choose    B Back");
}
