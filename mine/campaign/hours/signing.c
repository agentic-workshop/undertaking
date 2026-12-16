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
#include "clock.h"
#include "menu/cash.h"

static void duration(uint8_t code,uint8_t arg)
{
    uint8_t amount=hours_time(code,arg);
    if (code==ACT_PORT) amount=4;
    if (!amount) hint(14,"No time passes.");
    else {
        row(14,"Time  ");
        if (amount==4u) add(14,"1 shift");
        else { num(14,amount); add(14,"/4 shift"); }
        if (R.crisis && R.clock<=1u && HRS.quarter+amount>=4u &&
            code!=ACT_WARD && !(code==ACT_RELIC && arg==HR_STILL_CLOCK))
            gold(15,"The last shift will end.");
        else {
            if (HRS.quarter+amount>=4u) hint(15,"Signing ends this shift.");
        }
    }
}

static uint8_t crew_payroll_risk(uint8_t pit)
{
    uint8_t remote=pit!=R.active;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,0) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint16_t cash=sim->cash;
    uint8_t debt=sim->debt;
    if (remote) campaign_bank(old,0);
    /* The House pays the fee. The new hand raises the mine's expense line. */
    uint16_t expense=debt+(HRS.crew[pit].hands+1u)*HOURS_CREW_RATE;
    if (cash>=expense) return 0;
    if (remote || pit!=R.where || R.travelling) {
        row(8,"Last reported till "); money(8,R.site[pit].known.till);
        gold(12,"Unpaid crews can stop work.");
    } else {
        row(8,"Mine after hire "); money(8,cash);
        row(9,"Bills incl. payroll "); money(9,expense);
        gold(12,"Short "); money(12,expense-cash); add(12,". Work may stop.");
    }
    return 1;
}

/* The founding edition moved these goods immediately. A quarter can
 * now post wages and bills. Let the owner see the terms before paying. */
static uint8_t service(uint8_t code,uint8_t arg)
{
    uint16_t amount;
    switch (code) {
    case ACT_REPAIR: case ACT_RELIEVE: {
        uint8_t result=campaign_estate_check(code,arg);
        if (result==BAD_SITE || result==NEED_TITLES) {
            gold(6,result==BAD_SITE ? "Visit the holding first." : "Lease this holding first.");
            return result;
        }
        gold(4,site(arg));
        row(6,faults[R.site[arg].fault]);
        if (result==ALREADY || result==NOT_READY || result==NO_DRILL) {
            gold(8,result==ALREADY ? "Service is already running." :
                result==NO_DRILL ? "Open a new working face." : "No strike arrears to settle.");
            return result;
        }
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
        if (result==SHORT_CASH) gold(13,"House cash is too low.");
        else if (result==FULL) gold(13,"No room in the pit till.");
        return result;
    }
    case ACT_WITHDRAW: {
        uint8_t all=arg&PIT_ALL;
        arg&=127u;
        if (arg>=PITS || arg!=R.where || arg!=R.active) return BAD_SITE;
        gold(4,site(arg));
        amount=pit_transfer(all);
        row(5,"Mine now     "); money(5,mine_sim.cash);
        row(6,"To House     "); money(6,amount);
        row(7,"Mine after   "); money(7,mine_sim.cash-amount);
        row(8,"Next payroll "); money(8,hours_field_pay);
        if (!amount) {
            gold(10,mine_sim.debt ? "Pay the unpaid bills first." :
                     !mine_sim.cash ? "The mine has no cash." : "No spare cash yet.");
            if (mine_sim.debt) option(12,PG_UPKEEP,arg,"Service and arrears");
            else option(12,PG_MANUAL,HI_WITHDRAW,"[i] Sending money");
            return NO_TRANSFER;
        }
        if (amount>65535u-R.cash) {
            gold(10,"The House cannot hold it all.");
            return FULL;
        }
        if (all && hours_field_pay) {
            gold(9,"The mine will be short by "); money(9,hours_field_pay);
            row(10,"It may need credit for wages.");
            row(11,"Unpaid crews can stop work.");
            row(12,"Send all the money anyway?");
        } else if (!all) {
            row(10,"The mine keeps one payroll");
            row(11,"plus $6. You can still spend");
            row(12,"that money in the mine.");
        } else row(10,"The mine has no crew to pay.");
        break;
    }
    case ACT_DEPOSIT:
        gold(4,site(arg));
        row(6,"From House to pit    $24");
        row(8,"Pit till now    "); money(8,mine_sim.cash);
        if (mine_sim.debt) {
            row(9,"Arrears    "); money(9,mine_sim.debt);
            hint(11,"Restore service separately.");
        }
        if (!campaign_enough(24u)) {
            gold(12,"House cash is too low.");
            return SHORT_CASH;
        }
        if (mine_sim.cash>65511u-mine_sim.debt) {
            gold(12,"No room in the pit till.");
            return FULL;
        }
        /* The deposit settles before this shift's sale. An active pit
         * may send the new building funds straight back to the House. */
        if (HRS.quarter==HOURS_QUARTERS_PER_SHIFT-1u) {
            gold(10,"Check the till after the bell.");
            hint(12,"If ore sells, cash above "); money(12,pit_keep(HRS.crew[arg].hands));
            hint(13,"goes to the House by post.");
        }
        break;
    case ACT_RETIRE: case ACT_SETTLE: {
        uint8_t result=code==ACT_RETIRE ? campaign_estate_check(code,arg) : campaign_city_note_check();
        gold(4,code==ACT_RETIRE ? "Founding agreement" : "Settle city debt");
        row(6,"Pay in full    "); money(6,code==ACT_RETIRE ? house.balance : R.debt);
        hint(8,"Paid from the House purse.");
        if (result==SHORT_CASH) gold(10,"House cash is too low.");
        else if (result==BAD_SITE)
            gold(10,code==ACT_RETIRE ? "Visit Nine Bells first." : "Visit Saint Orra first.");
        else if (result==ALREADY) gold(10,"No city debt remains.");
        else if (result==CLOSED)
            gold(10,house.loan==TITHES ? "Tithes run with the deed." : "No founding debt remains.");
        return result;
    }
    case ACT_WARD: {
        uint8_t cost=trial_ward_price();
        gold(4,"An offering at Ash Chapel");
        caption(6,"Yield   ",cost); add(6," " WARE_TONIC);
        caption(7,"Held    ",R.inventory[TONIC]);
        caption(9,"Gain   ",5u+hours_level(HX_CHEMISTRY)); add(9," shifts");
        caption(10,"Crisis    ",R.clock); add(10," left");
        if (!R.crisis || R.where!=CHAPEL || R.clock>28u) {
            gold(12,"Offer at 28 or less.");
            return NOT_READY;
        }
        if (R.inventory[TONIC]<cost) {
            caption(12,"Short    ",cost-R.inventory[TONIC]); add(12," " WARE_TONIC);
            option(13,PG_BAG,0,"See warehouse");
            return NEED_GOODS;
        }
        break;
    }
    case ACT_MERCY:
        gold(4,wards[arg]);
        row(6,"Call in 1 favour.");
        caption(7,"Leverage held    ",R.leverage);
        if (!R.leverage || R.votes[arg]>=5u) {
            gold(9,R.leverage ? "Support is already at its limit." : "Needs 1 leverage.");
            return R.leverage ? FULL : NEED_BOOKS;
        }
        caption(9,"Support    ",R.votes[arg]); add(9,"   >   ");
        num(9,R.votes[arg]>2u ? 5u : R.votes[arg]+2u);
        if (R.site[DISTRICT+arg].fault) hint(11,"Repair to count this vote.");
        break;
    case ACT_MAKE: case ACT_AUTOMATE: {
        uint8_t result=campaign_workshop_check(code,arg);
        if (result==BAD_SITE) {
            gold(6,"Visit Saint Orra first.");
            return result;
        }
        uint8_t good=GLASS+arg;
        const Holding *h=&R.site[DISTRICT+arg];
        gold(4,wards[arg]);
        if (code==ACT_AUTOMATE && h->autonomous) {
            row(6,"Stop the standing order.");
            row(8,"No fee to suspend.");
            return result;
        }
        row(5,code==ACT_MAKE ? "One batch" : "One batch each shift");
        for (uint8_t i=0;i<2u;++i) {
            uint8_t ware=campaign_supplies(good,i);
            row(7u+i,"1 "); add(7u+i,wares[ware]);
            add(7u+i,"    Held "); num(7u+i,R.inventory[ware]);
        }
        caption(10,"Yield    ",code==ACT_MAKE && R.inventory[good]==98u ? 1u : socket_output(arg));
        add(10," "); add(10,wares[good]);
        row(11,"Per batch    ");
        money(11,h->owned ? (code==ACT_AUTOMATE && !socket_quiet(arg)) : 4u);
        if (result==NEED_TECH) {
            option(13,PG_TECHNIQUE,good==SEAL ? HX_BINDING : HX_METALLURGY,
                good==SEAL ? "Need Binding I" : "Need Metallurgy I");
        } else if (result==CLOSED) option(13,PG_UPKEEP,DISTRICT+arg,"Restore service");
        else if (result==NEED_GOODS) {
            gold(12,"Recipe inputs are missing.");
            option(13,PG_MARKET,0,"Buy inputs");
        } else if (result==FULL) {
            gold(12,"No room for this batch.");
            option(13,PG_MARKET,0,"Go to the Exchange");
        } else if (result==SHORT_CASH) gold(12,"House cash is too low.");
        else if (result==NO_OFFICER) option(13,PG_POST,DISTRICT+arg,"Appoint a steward first");
        else if (result==NEED_TITLES) option(13,PG_WARD,arg,"Lease this ward first");
        else if (code==ACT_AUTOMATE) hint(12,"Arrives with the next post.");
        return result;
    }
    }
    return OKAY;
}

void hours_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    headline(0,"Review order");
    status_line(1);
    uint8_t check=OKAY;
    if (code==ACT_WAIT || code==ACT_WORK) {
        uint8_t shifts=code==ACT_WORK ? 1u : arg;
        gold(4,code==ACT_WAIT ? "Run the holdings" :
            R.where==CITY ? "Work at the quay" : "Work for a local crew");
        if (code==ACT_WORK) {
            row(6,"Your job pays "); money(6,R.where==CITY ? 9u : 6u);
            row(7,"to the House.");
        } else row(6,"Your crews work without you.");
        row(9,"Each shift, mines pay wages.");
        row(10,"Sales, bills and deliveries");
        row(11,"can change your final balance.");
        gold(13,"Time    "); num(13,shifts);
        add(13,shifts==1u ? " shift" : " shifts");
        if (R.crisis && R.clock<=shifts) gold(14,"This reaches the deadline.");
        option(16,OP_ACCEPT,0,code==ACT_WORK ? "Take the job" : "Run the shift");
        if (shifts>1u) row(16,"Run three shifts");
        return;
    }
    switch (code) {
    case ACT_REPAIR: case ACT_RELIEVE: case ACT_WITHDRAW: case ACT_DEPOSIT: case ACT_RETIRE:
    case ACT_MAKE: case ACT_MERCY: case ACT_AUTOMATE: case ACT_SETTLE:
    case ACT_WARD: check=service(code,arg); break;
    case ACT_CANVASS: check=hours_canvass_review(arg); break;
    case ACT_GUARD: check=hours_guard_review(arg); break;
    case ACT_UPGRADE: check=hours_upgrade_review(arg); break;
    case ACT_OFFICE:
        if (arg>=HOURS_ARTICLE_ORDER) check=hours_article_review(arg);
        else check=hours_leader_review(code,arg);
        break;
    case ACT_ASSIGN: case ACT_RECRUIT: case ACT_RANK:
        check=hours_leader_review(code,arg); break;
    case ACT_RETIRE_STAFF:
        hours_leader_review(code,arg);
        check=hours_retirement_check(arg); break;
    case ACT_FAVOUR: check=hours_favour_review(code,arg); break;
    case ACT_PLAN: case ACT_LOCAL_BUILD:
        check=hours_plan_review(code,arg);
        if (code==ACT_PLAN && U.tab) return;
        break;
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
    case ACT_SECURE: case ACT_BUREAU: check=hours_secure_review(code,arg); break;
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
        if (code==ACT_CREW && (arg&63u)==HOURS_CREW_HIRE && crew_payroll_risk(arg>>6)) {
            duration(code,arg);
            option(13,OP_BACK,0,"Cancel hire");
            option(16,OP_ACCEPT,0,"Hire anyway");
            footer("A Choose    B Cancel");
            return;
        }
        if (code==ACT_WITHDRAW && (arg&PIT_ALL)) {
            duration(code,arg);
            U.line[13][0]=0;
            option(13,OP_BACK,0,"Cancel transfer");
            option(16,OP_ACCEPT,0,"Send all to House");
            footer("A Choose    B Cancel");
            return;
        }
        if (code!=ACT_CANVASS) duration(code,arg);
        const char *accept="Sign";
        if (code==ACT_PLAN)
            accept=!(arg&15u) ? "Withdraw order" :
                (arg&HP_STANDING) ? "Sign standing order" : "Sign project order";
        else if (code==ACT_LOCAL_BUILD) accept="Order the job";
        option(16,OP_ACCEPT,0,accept);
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
    row(8,"Away payroll    "); money(8,hours_crew_pay(pit));
    if ((arg&63u)==HOURS_CREW_HIRE) { row(9,"Hiring fee    "); money(9,R.act_cost); }
    const Ledger *file=&R.site[pit].known;
    if (!HRS.quarter && file->tick==R.turn) {
        caption(10,"Bell sold ",file->units); add(10," ore for "); money(10,file->gross);
        row(11,"Bell costs "); money(11,file->cost);
        if (file->units) { add(11," incl. wages "); money(11,HRS.crew[pit].wages); }
        hint(13,"Filed pit till    "); money(13,file->till);
    } else if (!HRS.quarter) hint(10,"Shift accounts travel by post.");
    option(12,PG_SHEET,SHEET_CREW+pit,"Crew sheet");
}

void hours_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    char name[16];
    headline(0,"HOUSE RECORD");
    status_line(1);
    switch (code) {
    case ACT_GUARD: case ACT_UPGRADE: {
        /* A charge at quarter four can coincide with multiple payments
         * and receipts. Separate the signed amount from that settlement. */
        uint16_t left=U.open_cash-R.act_cost;
        gold(4,site(arg));
        row(5,"House before   "); money(5,U.open_cash);
        row(6,"House paid    "); money(6,R.act_cost);
        row(7,"After payment   "); money(7,left);
        if (R.cash!=left) {
            row(8,R.cash>left ? "Other shift cash  +" : "Other shift cash  -");
            money(8,R.cash>left ? R.cash-left : left-R.cash);
        }
        gold(9,"House now    "); money(9,R.cash);
        caption(10,"Grade    ",R.site[arg].rank);
        caption(11,"Patrols left    ",R.site[arg].patrol);
        option(12,PG_RISK,arg,"Read the new forecast"); break;
    }
    case ACT_ASSIGN:
        gold(4,site(arg>>4));
        row(6,"Steward    "); add(6,person(arg&15u));
        if ((arg>>4)<TITLES) option(12,PG_RISK,arg>>4,"View the forecast");
        break;
    case ACT_RECRUIT: hours_retainer(arg,R.act_value); break;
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
    case ACT_PLAN: case ACT_LOCAL_BUILD: hours_plan_receipt(code,arg); break;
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
