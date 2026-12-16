#include "glossary.h"
#include "standing.h"

typedef struct {
    uint8_t advance, due, instalment, term;
} CreditTerms;

static const CreditTerms credit[]={
    {0,0,0,0}, {48,56,4,16}, {90,126,7,19}, {70,84,0,12}
};
static const char *const creditors[]={"No city loan","Exchange Bank","Cinder Club","The Marquis"};
static const char *const reason[]={
    "Agreed.","Short of House funds.","The order needs another site.","The shelf is bare.",
    "No room here.","A patent is required.","Lease the property first.",
    "Secure three ward votes.","Bring a Seal.","Swear at Ash Chapel.",
    "Earlier testimony is required.","Clear the mine's credit first.","A note is already open.",
    "Own at least two mines.","Already done.","At the limit.",
    "No reachable drill face.","Appoint a living officer.","The hour has not come.",
    "Missing provisions.","Closed for now.","The order asks for more.",
    "Reserve protects the till.","No sound ledger found.","Could not verify save.",
    "The risk is too great."
};

static void wage_link(uint8_t y)
{
    option(y,PG_SHIFT,0,R.where==CITY ? "Find work   $9 a shift" : "Find work   $6 a shift");
}

/* A failed lease or loan cannot spend a quarter. Keep the route to
 * wages on the review itself and let the order recheck cash on commit. */
static void house_payment(uint8_t price,uint8_t y,uint8_t action)
{
    if (R.cash<price) {
        gold(y,"House needs "); money(y,price-R.cash); add(y," more.");
        wage_link(action);
    } else {
        row(y,"House after payment "); money(y,R.cash-price);
        option(action,OP_ACCEPT,0,"Sign");
    }
}

static void refusal(void)
{
    uint8_t r=U.ref;
    art(I_PAPER,5,"ORDER RETURNED");
    row(8,reason[r]);
    switch (r) {
    case SHORT_CASH:
        wage_link(13); break;
    case NO_TRANSFER:
        hint(10,"Check the reserve before moving");
        hint(11,"money from this till.");
        wage_link(13); break;
    case NO_OFFICER:
        option(13,PG_OFFICERS,0,"Open the officers' book"); break;
    case NO_DRILL:
        hint(10,"Inspect ore and track in person.");
        if (R.where<PITS && R.where==R.active && R.site[R.where].owned)
            option(13,PG_PLANS,R.where,"Survey another face");
        break;
    case NEED_TECH:
        option(13,PG_SCIENCE,0,"Open the Patent Book"); break;
    case NO_STOCK:
        hint(10,"Stock changes with time.");
        option(13,PG_SHIFT,0,"Pass time or find work"); break;
    case NEED_GOODS: case NEED_SEAL:
        if (R.ready && !R.route) option(13,PG_BAG,0,"See warehouse");
        break;
    case NEED_VOTES:
        option(13,PG_VOTES,0,"Ward support"); break;
    case NEED_PACT:
        option(13,OP_ATLAS,CHAPEL,"Find Ash Chapel"); break;
    case NEED_BOOKS:
        if (U.depth) {
            uint8_t parent=U.back[U.depth-1u].page;
            if (parent==PG_CASE || parent==PG_APPEAL) break;
        }
        row(8,"More leverage is required.");
        if (R.route) break;
        if (R.hearing && R.where==CITY && !(R.loan_terms&hours_commission_stamp()))
            option(13,PG_DEMAND,0,"Read the Club commission");
        else option(13,PG_LOANS,0,"Read the family advances");
        break;
    case WAIT_DUE:
        option(13,PG_LOANS,0,"See loans and advances"); break;
    }
    option(15,OP_BACK,0,"Return to the order");
    footer("A Choose    B Back");
}

static void cash_inf(uint8_t y)
{
    option(y,PG_MANUAL,HI_CASH,"[i] House cash "); money(y,R.cash);
}

static void credit_amount(uint8_t y,uint8_t lender)
{
    option(y,PG_MANUAL,HI_LOANS,"[i] Take "); money(y,credit[lender].advance);
    add(y,"   Owe "); money(y,credit[lender].due);
}

static void credit_term(uint8_t y,uint8_t lender)
{
    uint8_t rate=credit[lender].instalment;
    option(y,PG_MANUAL,HI_INTEREST,rate ? "[i] " : "[i] All due in ");
    if (rate) { money(y,rate); add(y,"/shift   Term "); }
    num(y,credit[lender].term);
    add(y," shifts");
}

/* Keep the amounts on the lender's card and its signature ticket in sync. */
static void credit_ticket(uint8_t lender)
{
    const CreditTerms *t=&credit[lender];
    gold(6,creditors[lender]);
    row(7,"Receive "); money(7,t->advance); add(7,". Repay "); money(7,t->due); add(7,".");
    if (t->instalment) {
        row(8,""); money(8,t->instalment); add(8," per shift. Term "); num(8,t->term); add(8,".");
        row(9,"Arrears can add $5 and heat.");
        if (lender==2u) {
            row(10,"Heat rises by "); num(10,R.heat>253u ? 255u-R.heat : 2u); add(10," on signing.");
        }
    } else {
        row(8,"One payment in 12 shifts.");
        row(9,"At default, lose all support");
        row(10,"in your best ward. With none,");
        row(11,"arrears bring fees and heat.");
    }
    option(13,OP_ACCEPT,0,"Sign");
    option(14,PG_MANUAL,HI_LOANS,"[i] City loan terms");
    option(15,PG_MANUAL,lender==3u ? HI_SUPPORT : HI_INTEREST,
           lender==3u ? "[i] Ward support" : "[i] Instalments and interest");
    option(16,PG_MANUAL,HI_HEAT,"[i] Heat and arrears");
}

static void family_ticket(uint8_t ward)
{
    uint8_t quote=campaign_lending_quote(ward);
    uint8_t repeat=R.loan_terms&(1u<<ward);
    uint8_t banking=repeat && quote!=22u ? hours_level(HX_BANKING) : 0;
    gold(6,"House of "); add(6,families[R.dynasty[ward]]);
    row(7,"House cash "); money(7,R.cash);
    row(8,"Lend $26. In 4 shifts get "); money(8,quote); add(8,".");
    row(9,"Automatic repayment.");
    if (banking) { row(10,"Includes "); money(10,banking); add(10," from Banking."); }
    else row(10,!repeat ? "First note at family rates." : quote==22u ?
        "No filed output. Net loss $4." : "Filed output backs the return.");
    house_payment(26u,11u,12u);
    option(13,PG_MANUAL,HI_LOANS,"[i] Family notes and due dates");
    option(14,PG_MANUAL,HI_LEVERAGE,"[i] Up to 1 leverage");
    if (repeat) option(15,PG_MANUAL,HI_OUTPUT,"[i] Filed output");
    if (banking) option(16,PG_MANUAL,HI_TECH_BASE+HX_BANKING,"[i] Banking patent");
}

static void confirm(void)
{
    uint8_t a=U.arg;
    art(I_PAPER,5,U.code==ACT_BUY ? "Property lease" :
        U.code==ACT_LEND ? "Family loan" : "Review order");
    switch (U.code) {
    case ACT_BUY: {
        uint8_t price=campaign_price(a);
        gold(6,site(a));
        row(7,"House cash "); money(7,R.cash);
        row(8,"Lease price "); money(8,price);
        row(9,"You pay this holding's bills.");
        house_payment(price,10u,13u);
        option(14,PG_MANUAL,HI_LEASE,"[i] Leases and their cost");
        option(15,PG_MANUAL,HI_UPKEEP,"[i] Upkeep");
        break;
    }
    case ACT_CREDIT: credit_ticket(a); break;
    case ACT_LEND: family_ticket(a); break;
    case ACT_QUASH:
        gold(6,"The customs clerk");
        row(8,"Spend 2 leverage.");
        row(9,"Dismiss the pending hearing.");
        if (R.fine) row(10,"Prior fines still stand.");
        option(13,OP_ACCEPT,0,"Sign");
        option(14,PG_MANUAL,HI_LEVERAGE,"[i] Leverage");
        option(15,PG_MANUAL,HI_HEAT,"[i] Heat and hearings");
        break;
    case ACT_TRADE:
        gold(6,"The bonded warehouse");
        row(7,"Take $34. Heat rises by "); num(7,R.heat>251u ? 255u-R.heat : 4u); add(7,".");
        if (R.hearing) row(8,R.hearing==1u ? "Hearing due this shift." : "Hearing already pending.");
        else row(8,R.strikes && R.heat>=4u ? "A hearing follows in 4 shifts." : "Repeat theft risks a hearing.");
        row(9,"Spend 2 leverage to stop it.");
        row(10,"Fines take up to $5 per shift.");
        option(13,OP_ACCEPT,0,"Sign");
        option(14,PG_MANUAL,HI_TRADE,"[i] Trade receipts");
        option(15,PG_MANUAL,HI_HEAT,"[i] Heat and hearings");
        option(16,PG_MANUAL,HI_LEVERAGE,"[i] Leverage");
        break;
    case ACT_STAND:
        gold(6,"The office of Lord Provost");
        row(7,"Needs 2 pits, 3 votes, 1 Seal.");
        row(8,"Bond "); money(8,campaign_surety()); add(8,". Rate "); money(8,campaign_surety_rate());
        row(9,"per missing working pit.");
        row(10,"Uses last filed pit condition.");
        if (R.crisis) { caption(11,"Crisis    ",R.clock); add(11," left"); }
        else row(11,"This wakes the Sleeper.");
        option(12,OP_ACCEPT,0,"Sign");
        option(13,PG_MANUAL,HI_VOTES,"[i] Council votes");
        option(14,PG_MANUAL,(uint8_t)(HI_GOOD_BASE+SEAL),"[i] Seal");
        option(15,PG_MANUAL,HI_SURETY,"[i] Surety and staffed pits");
        option(16,PG_MANUAL,HI_CRISIS,"[i] Crisis clock");
        break;
    case ACT_PACT:
        gold(6,powers[a]);
        row(7,"Yield 1 Tonic for an ally.");
        if (!R.inventory[TONIC]) {
            gold(8,"Needs 1 Tonic.");
            option(12,OP_BACK,0,"Return to the chapel");
            option(13,PG_BAG,0,"See warehouse");
            break;
        }
        row(8,R.leverage<99u ? "Gain 1 leverage." : "Leverage is at its limit.");
        if (R.agitation<230u) row(9,"Tremors rise by 15.");
        option(12,OP_ACCEPT,0,"Sign");
        option(13,PG_MANUAL,(uint8_t)(HI_GOOD_BASE+TONIC),"[i] Tonic");
        option(14,PG_MANUAL,HI_PATRON,"[i] Patron");
        option(15,PG_MANUAL,HI_LEVERAGE,"[i] Leverage");
        option(16,PG_MANUAL,HI_TREMORS,"[i] Tremors");
        break;
    case ACT_CONTRACT:
        gold(6,"The Club commission");
        row(7,"Deliver 1 "); add(7,wares[GLASS+R.deal]);
        row(8,"Receive "); money(8,hours_commission_quote()); add(8,".");
        row(9,R.leverage<99u ? "Gain 1 leverage." : "Leverage is at its limit.");
        row(10,"Uses this ward's tender stamp.");
        option(12,OP_ACCEPT,0,"Sign");
        option(13,PG_MANUAL,HI_GOOD_BASE+GLASS+R.deal,"[i] Commission ware");
        option(14,PG_MANUAL,HI_PRICE,"[i] Price");
        option(15,PG_MANUAL,HI_LEVERAGE,"[i] Leverage");
        option(16,PG_MANUAL,HI_COMMISSION,"[i] Commission stamp");
        break;
    default: U.invalid=253; break;
    }
    footer("A Choose    B Cancel");
}

static void quote_leverage(uint8_t y)
{
    option(y,PG_MANUAL,HI_LEVERAGE,"[i] Leverage "); num(y,R.leverage);
}

static void advances(void)
{
    option(2,PG_MANUAL,HI_LOANS,"[i] Lend $26 for 4 shifts");
    option(4,PG_MANUAL,HI_LEVERAGE,"[i] Up to 1 leverage at term");
    for (uint8_t i=0;i<WARDS;++i) {
        uint8_t y=6u+2u*i;
        const char *family=families[R.dynasty[i]];
        if (R.where==CITY) option(y,PG_NOTEBOOK,i,family);
        else gold(y,family);
        if (R.maturity[i]) {
            option(y+1u,PG_MANUAL,HI_LOANS,"[i] Auto payment "); money(y+1u,R.claim[i]);
            add(y+1u," in "); num(y+1u,R.maturity[i]);
            add(y+1u,R.maturity[i]==1u ? " shift" : " shifts");
        }
    }
    option(14,PG_PRIMER,PR_ADVANCE,"First and repeat loans");
    if (R.where!=CITY) option(15,OP_TOWN,0,"Travel to Saint Orra");
    else wage_link(15);
}

static void debts(void)
{
    cash_inf(1);
    gold(3,creditors[R.creditor]);
    if (R.debt) {
        option(4,PG_MANUAL,HI_DEBT,"[i] Owed "); money(4,R.debt);
        option(5,PG_MANUAL,HI_TIME,"[i] Term left "); num(5,R.deadline);
        add(5,R.deadline==1u ? " shift" : " shifts");
        if (R.where==CITY) review(6,ACT_SETTLE,0,"Review city settlement");
    }
    if (R.hearing) {
        option(7,PG_MANUAL,HI_HEAT,"[i] Hearing in "); num(7,R.hearing);
        add(7,R.hearing==1u ? " shift" : " shifts");
    }
    if (R.fine) {
        option(8,PG_MANUAL,HI_HEAT,"[i] Writ "); money(8,R.fine); add(8,"   Up to $5/shift");
    }
    quote_leverage(9);
    option(10,PG_MANUAL,HI_HEAT,"[i] Heat "); num(10,R.heat);
    if (R.where==CITY && R.hearing) review(11,ACT_QUASH,0,"Review dismissal");
    option(12,PG_NOTE,0,"Opening agreement");
    if (R.where==CITY) option(13,PG_FINANCE,0,"Seek financing");
    else option(13,OP_TOWN,0,"Travel to Saint Orra");
    wage_link(14);
}

static void notebook(uint8_t ward)
{
    art(I_DESK,5,families[R.dynasty[ward]]);
    option(6,PG_MANUAL,HI_WARD,"[i] Seat "); add(6,wards[ward]);
    if (R.maturity[ward]) {
        option(8,PG_MANUAL,HI_LOANS,"[i] Filed return "); money(8,R.claim[ward]);
        option(9,PG_MANUAL,HI_TIME,"[i] Auto payment in "); num(9,R.maturity[ward]);
        add(9,R.maturity[ward]==1u ? " shift" : " shifts");
    } else {
        uint8_t quote=campaign_lending_quote(ward);
        review(7,ACT_LEND,ward,quote==22u ? "Review a $4 favour" : "Review family note");
        option(8,PG_MANUAL,HI_LOANS,"[i] Give $26   Due "); money(8,quote);
        option(9,PG_MANUAL,HI_TIME,"[i] Auto payment in 4 shifts");
        option(10,PG_MANUAL,HI_LEVERAGE,"[i] Up to 1 leverage at term");
        if (R.loan_terms&(1u<<ward)) {
            option(11,PG_MANUAL,HI_OUTPUT,quote==22u ? "[i] Filed output missing" : "[i] Backed by filed output");
            uint8_t banking=quote==22u ? 0 : hours_level(HX_BANKING);
            if (banking) {
                option(12,PG_MANUAL,HI_TECH_BASE+HX_BANKING,"[i] Banking adds "); money(12,banking);
            }
        } else option(11,PG_PRIMER,PR_ADVANCE,"First and repeat loans");
    }
    quote_leverage(13);
    wage_link(14);
    option(15,PG_WARD,ward,"Visit the ward");
    option(16,PG_LOANS,0,"See all loans");
}

static void commission(void)
{
    uint8_t good=GLASS+R.deal;
    art(I_EXCHANGE,5,"BY COMMISSION");
    if (R.loan_terms&hours_commission_stamp()) hint(6,"Stamp used. Wait for a new book.");
    else review(6,ACT_CONTRACT,0,"Review delivery");
    option(7,PG_MANUAL,HI_GOOD_BASE+good,"[i] Deliver 1 "); add(7,wares[good]);
    option(8,PG_MANUAL,HI_STOCK,"[i] Held "); num(8,R.inventory[good]); add(8," "); add(8,wares[good]);
    option(9,PG_MANUAL,HI_PRICE,"[i] Payment "); money(9,hours_commission_quote());
    option(10,PG_MANUAL,HI_LEVERAGE,R.leverage<99u ? "[i] Gain 1 leverage" : "[i] Leverage at its limit");
    option(11,PG_MANUAL,HI_TIME,"[i] Takes one shift");
    option(12,PG_MANUAL,HI_COMMISSION,HRS.regional[GOODS]&(1u<<R.deal) ?
           "[i] Filed work adds up to $3" : "[i] Uses the ward's stamp");
    option(13,PG_MILL,R.deal,"Visit the workshop");
    option(14,PG_GOOD,good,"Ask at Exchange");
    option(15,PG_TENDERS,0,"House tenders by rail");
}

void page_finance(void) MINE_BANKED
{
    switch (U.page) {
    case PG_CONFIRM: confirm(); break;
    case PG_BAD: refusal(); break;
    case PG_BANK:
        art(I_BANK,10,"LADY VALE");
        review(11,ACT_CREDIT,1,"Review bank note");
        credit_amount(12,1);
        credit_term(13,1);
        option(14,PG_FINANCE,0,"Other arrangements");
        option(15,PG_LOANS,0,"My loans & advances");
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_CLUB:
        art(I_CLUB,10,"MR BELL");
        review(11,ACT_CREDIT,2,"Review Club note");
        if (R.strikes>=3u) hint(12,"The warehouse is guarded.");
        else review(12,ACT_TRADE,0,"Review warehouse theft");
        credit_amount(13,2);
        credit_term(14,2);
        option(15,PG_FINANCE,0,"Other arrangements");
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_PATRON:
        art(I_CROWN,5,"THE MARQUIS");
        row(7,"My grandfather built this town.");
        row(8,"Pay on time, or I call in");
        row(9,"every vote in your best ward.");
        review(10,ACT_CREDIT,3,"Review the Marquis's note");
        credit_amount(11,3);
        credit_term(12,3);
        option(13,PG_MANUAL,HI_SUPPORT,"[i] Ward support at risk");
        option(15,PG_LOANS,0,"My loans & advances");
        break;
    case PG_FINANCE:
        art(I_EXCHANGE,5,"LETTERS OF CREDIT");
        cash_inf(6);
        option(8,PG_MANUAL,HI_DEBT,"[i] "); add(8,creditors[R.creditor]);
        if (R.creditor) { add(8," due "); money(8,R.debt); }
        option(9,PG_PRIMER,PR_CREDIT,"How credit works");
        option(10,PG_BANK,0,"Exchange Bank");
        option(11,PG_CLUB,0,"Cinder Club");
        option(12,PG_PATRON,0,"The Marquis");
        option(13,PG_LOANS,0,"Lend or settle");
        option(14,PG_DEMAND,0,"Trade commission");
        wage_link(15);
        option(16,OP_TOWN,0,"Town map");
        break;
    case PG_LOANS:
        if (U.leaf) advances();
        else debts();
        break;
    case PG_NOTEBOOK: notebook(U.ref); break;
    case PG_DEMAND: commission(); break;
    }
}
