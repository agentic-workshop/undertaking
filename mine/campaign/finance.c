#include "type.h"
#include "primer.h"
#ifdef MINE_HOURS
#include "hours/finance.inc"
#else

static const char *const reason[]={
    "Agreed.","Short of House funds.","Visit the property first.","The shelf is bare.",
    "No room here.","Study at Orra College.","Lease the property first.",
    "Secure three ward votes.","Bring a Seal.","Swear at Ash Chapel.",
    "Earn leverage by lending.","Settle the debt first.","One note at a time.",
    "Own at least two mines.","Already done.","At the limit.",
    "No open drill site.","Hire a living officer.","The hour has not come.",
    "Missing provisions.","Closed for now.","Not enough.",
    "Reserve protects the till.","No sound ledger found.","Could not verify save.",
    "The risk is too great."
};
static const char *const creditors[]={"No city loan","Exchange Bank","Cinder Club","The Marquis"};

static void refusal(void)
{
    uint8_t r=U.ref;
    art(I_PAPER,5,"ORDER RETURNED");
    status_line(6);
    row(8,reason[r]);
    switch (r) {
    case SHORT_CASH: case NO_TRANSFER:
        hint(10,"Work a shift for wages.");
        option(13,PG_SHIFT,0,"Run the works"); break;
    case NO_OFFICER:
        option(13,PG_OFFICERS,0,"Recruit an officer"); break;
    case NO_DRILL:
        hint(10,"Check rail, light and ore.");
        hint(11,"Try a new face in person."); break;
    case NEED_TECH:
        option(13,PG_LAB,0,"Go to College"); break;
    case NO_STOCK:
        hint(10,"Stock changes with time.");
        option(13,PG_SHIFT,0,"Run the works"); break;
    case NEED_GOODS:
        if (R.ready && !R.route) option(13,PG_BAG,0,"See warehouse");
        break;
    case NEED_VOTES:
        option(13,PG_VOTES,0,"Ward support"); break;
    case NEED_PACT:
        option(13,OP_ATLAS,CHAPEL,"Find Ash Chapel"); break;
    case NEED_BOOKS:
        if (R.hearing && R.where==CITY) {
            hint(10,"Commission   +1 in 1 shift");
            option(13,PG_DEMAND,0,"Trade commission");
        }
        break;
    case WAIT_DUE:
        option(13,PG_LOANS,0,"See ledger"); break;
    }
    option(15,OP_BACK,0,"Return");
    footer(U.choices>1u ? "A Choose    B Return" : "B Return");
}

static void confirm(void)
{
    uint8_t a=U.arg;
    art(I_PAPER,5,"UNDER YOUR HAND");
    status_line(6);
    switch (U.code) {
    case ACT_BUY:
        gold(8,site(a)); add(8,"    "); money(8,campaign_price(a));
        row(9,"Take responsibility for the");
        row(10,"lease and all its troubles.");
        break;
    case ACT_GUARD:
        gold(8,site(a)); add(8,"   $12");
        row(9,"Cut the next two incidents");
        row(10,"by three grades each.");
        break;
    case ACT_UPGRADE:
        gold(8,site(a)); add(8,"    "); money(8,campaign_cost(a));
        row(9,a<PITS ? "Raise freight capacity and" : "Raise rents and improve");
        row(10,"resistance to disruption.");
        break;
    case ACT_LOCAL_BUILD:
        gold(8,"East gallery    $23");
        row(9,"Two working drills give");
        row(10,"two more freight slots.");
        row(11,"The pit till stays intact.");
        break;
#ifdef MINE_TRIAL
    case ACT_WARRANT: {
        uint8_t permit=a<PITS ? R.trial_permit[a] : PERMIT_NONE;
        if (permit && permit<=STAFF) {
            gold(8,"Revoke East permit");
            row(9,person(permit)); add(9," will stand down.");
            row(10,"No charge is due.");
        } else {
            gold(8,"East permit    $23 once");
            caption(9,"Survey depth ",WORLD_FIRST_LEVEL_Y);
            add(9,"    Ore "); num(9,world_ore_remaining(WORLD_BACKUP_DRILL_X,WORLD_FIRST_LEVEL_Y));
            row(10,"Steward   "); add(10,a<PITS ? person(R.site[a].officer) : "Vacant");
            row(11,"Build at 12 West ore or less.");
            row(12,"Keep $12 House and $28 pit.");
            row(13,"Cash only. Paid on completion.");
        }
        break;
    }
#endif
    case ACT_ASSIGN:
        gold(8,person(a&7u));
        row(9,"New post   "); add(9,site(a>>3));
        row(10,"This ends any prior posting.");
        break;
    case ACT_CREDIT:
        gold(8,creditors[a]);
        row(9,a==1 ? "Take $48. Return $56." : a==2 ? "Take $90. Return $126." : "Take $70. Return $84.");
        row(10,a==1 ? "$4 a shift. Term 16." : a==2 ? "$7 a shift. Term 19." : "Due in twelve shifts.");
        if (a==3) {
            row(11,"Default wipes support in");
            row(12,"your best ward, or adds");
            row(13,"fees if you have no support.");
        } else row(11,"Arrears bring heat & fees.");
        break;
    case ACT_LEND:
        gold(8,"House of "); add(8,families[R.dynasty[a]]);
        row(9,"Advance $26. Collect "); money(9,campaign_lending_quote(a));
        row(10,"Plus 1 leverage in 4 shifts.");
        if (!(R.loan_terms&(1u<<a))) {
            row(11,"First note at family rates.");
            row(12,"Renew on signed output.");
        } else {
            gold(11,campaign_lending_quote(a)==22u ? "No output. Favour costs $4." : "Signed output backs you.");
            row(12,"Use the latest reports from");
            row(13,"any pit or this ward.");
        }
        break;
    case ACT_QUASH:
        gold(8,"The customs clerk");
        row(9,"Spend 2 leverage.");
        row(10,"The hearing is cancelled.");
        if (R.fine) row(11,"Prior fines still stand.");
        break;
    case ACT_TRADE:
        gold(8,"The bonded warehouse");
        row(9,"Take $34. Heat rises by 4.");
        row(10,"A repeat reaching 8 heat");
        row(11,"brings a writ. Spend 2");
        row(12,"leverage or pay $5 a shift.");
        break;
    case ACT_STAND:
        gold(8,"The office of Lord Provost");
        row(9,"Two pits, 3 votes, 1 Seal.");
        row(10,"2 working pits or "); money(10,campaign_surety_rate());
        row(11,"per pit short, by last post.");
        row(12,"Bond due   "); money(12,campaign_surety());
        gold(13,R.crisis ? "Time is running out." : "This wakes the Sleeper.");
        break;
    case ACT_PACT:
        gold(8,powers[a]);
        row(9,"Yield a Tonic for leverage");
        row(10,"and an ally on Mount Orra.");
        row(11,"Tremors rise by 15.");
        break;
    default: U.invalid=253; break;
    }
    option(14,OP_ACCEPT,0,"Sign");
    option(15,OP_BACK,0,"Decline");
    footer("A Choose     B Cancel");
}

static void loans_book(void)
{
    headline(0,U.leaf ? "CREDIT   ADVANCES" : "CREDIT   DEBTS");
    status_line(1);
    if (U.leaf) {
        gold(3,"Families in your debt");
        row(4,"A note ties up $26 for four");
        row(5,"shifts. Collect 1 leverage");
        row(6,"plus the sum on the note.");
        for (uint8_t i=0;i<WARDS;++i) {
            if (R.where==CITY) option(i+8u,PG_NOTEBOOK,i,families[R.dynasty[i]]);
            else row(i+8u,families[R.dynasty[i]]);
            if (R.maturity[i]) {
                add(i+8u,"    "); money(i+8u,R.claim[i]); add(i+8u," in "); num(i+8u,R.maturity[i]);
            } else add(i+8u,"    Open");
        }
        option(13,PG_PRIMER,PR_ADVANCE,"First and repeat loans");
        option(14,PG_PRIMER,PR_LEVERAGE,"What is leverage?");
        if (R.where!=CITY) option(15,OP_TOWN,0,"Travel to Saint Orra");
        else option(15,PG_SHIFT,0,"Run the works");
        return;
    }
    gold(3,creditors[R.creditor]);
    if (R.debt) {
        row(4,"Owed   "); money(4,R.debt); add(4,"    Term left   "); num(4,R.deadline);
        if (R.where==CITY) order(5,ACT_SETTLE,0,"Settle city debt");
    } else row(4,"No city note outstanding.");
    if (R.hearing) {
        gold(6,"Hearing in "); num(6,R.hearing); add(6,R.hearing==1u ? " shift" : " shifts");
        if (R.fine) { add(6,"   Due "); money(6,R.fine); }
    } else if (R.fine) {
        row(6,"Writ   "); money(6,R.fine); add(6," left   $5 per shift");
    }
    caption(7,"Leverage   ",R.leverage); add(7,"    Heat   "); num(7,R.heat);
    if (R.where==CITY && R.hearing) review(9,ACT_QUASH,0,"Quash writ   2 leverage");
    option(10,PG_PRIMER,PR_LEVERAGE,"What is leverage?");
    option(11,PG_NOTE,0,"Opening agreement");
    if (R.where==CITY) option(12,PG_FINANCE,0,"Seek financing");
    else option(12,OP_TOWN,0,"Travel to Saint Orra");
    option(13,PG_SHIFT,0,"Run the works");
    hint(15,"Right   Lend to a family");
}

void page_finance(void) MINE_BANKED
{
    uint8_t w=U.ref;
    switch (U.page) {
    case PG_CONFIRM: confirm(); break;
    case PG_BAD: refusal(); break;
    case PG_BANK:
        art(I_BANK,10,"LADY VALE");
        row(11,"The chair suits you. One day");
        row(12,"you'll be sitting on my side.");
        review(13,ACT_CREDIT,1,"Take $48    Owe $56");
        option(14,PG_FINANCE,0,"Other arrangements");
        option(15,PG_LOANS,0,"My loans & advances");
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_CLUB:
        art(I_CLUB,10,"MR BELL");
        row(11,"I own two judges. A third");
        row(12,"is about to need a doctor.");
        review(13,ACT_CREDIT,2,"Take $90    Owe $126");
        if (R.strikes>=3u) hint(14,"The warehouse is guarded.");
        else review(14,ACT_TRADE,0,"Steal $34    Heat +4");
        option(15,PG_FINANCE,0,"Other arrangements");
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_PATRON:
        art(I_CROWN,5,"THE MARQUIS");
        row(7,"My grandfather built this");
        row(8,"town. Should you come up");
        row(9,"short, I shall have a ward");
        row(10,"of it back.");
        status_line(12);
        review(14,ACT_CREDIT,3,"Take $70    Owe $84");
        option(15,PG_LOANS,0,"My loans & advances");
        break;
    case PG_FINANCE:
        art(I_EXCHANGE,5,"LETTERS OF CREDIT");
        status_line(6);
        gold(8,creditors[R.creditor]);
        if (R.creditor) { add(8,"    Due "); money(8,R.debt); }
        option(9,PG_PRIMER,PR_CREDIT,"How credit works");
        option(10,PG_BANK,0,"Exchange Bank");
        option(11,PG_CLUB,0,"Cinder Club");
        option(12,PG_PATRON,0,"The Marquis");
        option(13,PG_LOANS,0,"Lend or settle");
        option(14,PG_DEMAND,0,"Trade commission");
        option(15,PG_SHIFT,0,"Work for wages");
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_LOANS: loans_book(); break;
    case PG_NOTEBOOK:
        art(I_DESK,5,families[R.dynasty[w]]);
        status_line(6);
        row(7,"Seat   "); add(7,wards[w]);
        if (R.maturity[w]) {
            gold(9,"You collect   "); money(9,R.claim[w]);
            add(9,"   in "); num(9,R.maturity[w]);
        } else {
            uint8_t quote=campaign_lending_quote(w);
            row(9,"They ask $26. Return   "); money(9,quote);
            row(10,"Four shifts. One leverage.");
            review(11,ACT_LEND,w,quote==22u ? "Buy a favour   Net -$4" : "Issue the note");
            if (R.loan_terms&(1u<<w))
                hint(12,quote==22u ? "No signed output to back it." : "Backed by signed output.");
        }
        option(13,PG_PRIMER,PR_LEVERAGE,"Leverage now   "); num(13,R.leverage);
        option(14,PG_SHIFT,0,"Run the works");
        option(15,PG_WARD,w,"Visit the ward");
        option(16,PG_LOANS,0,"See all loans");
        break;
    case PG_DEMAND: {
        uint8_t good=GLASS+R.deal;
        art(I_EXCHANGE,5,"BY COMMISSION");
        status_line(6);
        row(8,"Wanted   "); add(8,wares[good]); add(8,"    Held   "); num(8,R.inventory[good]);
        row(9,"The mayor will owe you.");
        row(10,"Delivery takes one shift.");
        order(12,ACT_CONTRACT,0,"Deliver one    "); money(12,R.price[good]+12u);
        option(13,PG_MILL,R.deal,"Visit the workshop");
        option(14,PG_GOOD,good,"Ask at Exchange");
        option(15,PG_TENDERS,0,"House tenders by rail");
        break;
    }
    }
}
#endif
