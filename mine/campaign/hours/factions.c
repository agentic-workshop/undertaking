#include "type.h"
#include "ascent.h"
#include "standing.h"

static const char *const institutions[]={"Pit Union","Exchange Bank","Cinder Club","Ash Chapel"};
static const char *const reasons[]={
    "No entries yet", "Audience granted", "Amends heard", "Rival favoured",
    "Lease signed", "Public works", "Ward defended", "Freight delivered",
    "Credit ledger", "Bonded theft", "Customs writ", "Support lost",
    "Testimony heard", "Private bargain", "Tonic offered", "Petition heard"
};

static const char *faction_name(uint8_t faction)
{
    if (faction<WARDS) return families[R.dynasty[faction]];
    return institutions[faction-WARDS];
}

static const char *feeling(uint8_t standing)
{
    if (standing<HF_HOSTILE_BELOW) return "Hostile";
    if (standing<50u) return "Wary";
    if (standing<HF_ALLIED_AT) return "Open";
    return "Allied";
}

static void relation(uint8_t y,uint8_t f)
{
    uint8_t standing=hours_standing(f);
    add(y,"   "); num(y,standing); add(y,"  "); add(y,feeling(standing));
}

static void register_page(void)
{
    headline(1,"THE BOOK OF STANDING");
    uint8_t first=U.tab ? WARDS : 0;
    for (uint8_t i=0;i<WARDS;++i) {
        uint8_t f=first+i,y=3u+i*2u;
        option(y,PG_FACTION,f,faction_name(f));
        relation(y,f);
        hint(y+1u,f<WARDS ? wards[f] : reasons[HRS.audience[f]>>HF_CAUSE_SHIFT]);
    }
    option(13,PG_MANUAL,HI_STANDING,"[i] Standing and alliances");
    option(15,PG_MANUAL,HI_FAVOUR,"[i] Audiences and amends");
}

static void compare(uint8_t y,uint8_t f)
{
    uint8_t rival=hours_rival(f);
    option(y,PG_FACTION,rival,"Rival   ");
    add(y,faction_name(rival));
    add(y,"   "); num(y,hours_standing(rival));
}

static void cost(uint8_t y,const HoursFavour *q)
{
    row(y,"Due   ");
    if (q->amends) add(y,"Public service");
    else if (q->good!=NONE) { add(y,"1 "); add(y,wares[q->good]); }
    else money(y,q->cash);
}

static void ward_terms(uint8_t w)
{
    uint8_t local=R.where==CITY && !R.travelling;
    const Holding *h=&R.site[DISTRICT+w];
    if (h->owned) {
        option(6,PG_MANUAL,HI_SUPPORT,local ? "[i] Support   " : "[i] Posted support   ");
        num(6,local ? R.votes[w] : h->known.sway); add(6,"/5");
        if (local) {
            option(7,PG_MANUAL,HI_VOTE_GUARD,"[i] Vote guard   "); num(7,hours_ward_guard(w));
            option(8,PG_MANUAL,HI_CANVASS,"[i] Canvass fee   "); money(8,campaign_canvass_price(w));
            int8_t family=hours_family_guard(w);
            caption(9,"Union +",hours_standing(HF_UNION)>=HF_ALLIED_AT);
            add(9,family<0 ? "   Family -" : "   Family +");
            num(9,family<0 ? -family : family);
        } else hint(7,"Read guard and fee in town.");
    } else hint(6,"Lease the ward before canvassing.");
    option(10,PG_WARD,w,"Ward and works");
}

static void institution_terms(uint8_t f)
{
    switch (f) {
    case HF_UNION:
        option(6,PG_MANUAL,HI_VOTE_GUARD,"[i] Vote guard bonus   ");
        num(6,hours_standing(f)>=HF_ALLIED_AT);
        hint(8,"Their support protects all wards.");
        option(10,PG_SHIFT,0,"Find public work");
        break;
    case HF_BANK:
        option(6,PG_MANUAL,HI_SURETY,"[i] Surety per idle mine   ");
        money(6,campaign_surety_rate());
        hint(8,"A cleared note earns trust.");
        option(10,PG_LOANS,0,"Debts and advances");
        break;
    case HF_CLUB:
        option(6,PG_MANUAL,HI_COMMISSION,"[i] Commission pays   ");
        money(6,hours_commission_quote());
        hint(8,R.loan_terms&hours_commission_stamp() ? "Family stamp spent." : "A friendly Club pays more.");
        option(10,PG_DEMAND,0,"See the commission");
        break;
    case HF_CHAPEL:
        hint(6,"Petitions heard at Ash Chapel.");
        hint(8,"Tonic offerings earn trust.");
        if (R.where==CHAPEL && !R.travelling) option(10,PG_CHAPEL,0,"Visit the sacristy");
        break;
    }
}

static void terms_page(uint8_t f)
{
    HoursFavour q;
    hours_favour_quote(f,&q);
    option(3,PG_MANUAL,HI_STANDING,"[i] Standing"); relation(3,f);
    compare(4,f);
    if (f<WARDS) ward_terms(f);
    else institution_terms(f);
    review(12,ACT_FAVOUR,f,q.amends ? "Review amends" : "Review audience");
    cost(13,&q);
    if (q.wait) { row(14,"Reopens in "); num(14,q.wait); add(14,q.wait==1u ? " bell" : " bells"); }
    else if (q.result==BAD_SITE)
        option(14,OP_ATLAS,f==HF_CHAPEL ? CHAPEL : CITY,f==HF_CHAPEL ? "Find Ash Chapel" : "Find Saint Orra");
    if (f<WARDS && R.where==CITY && !R.travelling && R.site[DISTRICT+f].owned)
        option(15,PG_FACTION,HF_UNION,"Read Pit Union terms");
    option(16,PG_MANUAL,HI_FAVOUR,"[i] Audiences and amends");
}

static void record_page(uint8_t f)
{
    uint8_t record=HRS.audience[f];
    option(3,PG_MANUAL,HI_HISTORY,"[i] Last change");
    row(4,reasons[record>>HF_CAUSE_SHIFT]);
    if (record&HF_ONCE_ALLIED) hint(6,"Has stood with this House.");
    if (record&HF_ONCE_HOSTILE) hint(7,"Has opposed this House.");
    compare(9,f);
    gold(11,"Ways to build trust");
    if (f<WARDS) {
        hint(12,"Send freight or post a guard.");
        option(14,PG_TENDERS,0,"Find a freight offer");
    } else if (f==HF_UNION) {
        hint(12,"Work a gang or fund a service.");
        option(14,PG_SHIFT,0,"Find public work");
    } else if (f==HF_BANK) {
        hint(12,"Repay the Exchange note on time.");
        option(14,PG_LOANS,0,"See the loans ledger");
    } else if (f==HF_CLUB) {
        hint(12,"Deliver the commissioned goods.");
        option(14,PG_DEMAND,0,"See the commission");
    } else {
        hint(12,"Bring Tonic as an offering.");
        option(14,OP_ATLAS,CHAPEL,"Find Ash Chapel");
    }
    option(16,PG_MANUAL,HI_FAVOUR,"[i] Audiences and amends");
}

void hours_page_factions(void) MINE_BANKED
{
    if (U.page==PG_FACTIONS) { register_page(); return; }
    uint8_t f=U.ref;
    if (f>=HOURS_FACTIONS) return;
    if (f<WARDS) {
        headline(1,"House "); add(1,faction_name(f));
        hint(2,wards[f]);
    } else headline(1,faction_name(f));
    if (U.tab) record_page(f);
    else terms_page(f);
}

static void move(uint8_t y,uint8_t before,uint8_t after)
{
    add(y,"   "); num(y,before); add(y," to "); num(y,after);
    if (before<HF_ALLIED_AT && after>=HF_ALLIED_AT) add(y,"  Ally gained");
    else if (before>=HF_ALLIED_AT && after<HF_ALLIED_AT) add(y,"  Ally lost");
}

uint8_t hours_favour_review(uint8_t code,uint8_t f) MINE_BANKED
{
    if (code!=ACT_FAVOUR || f>=HOURS_FACTIONS) return BAD_SITE;
    HoursFavour q;
    hours_favour_quote(f,&q);
    gold(4,faction_name(f));
    cost(5,&q);
    row(6,"Standing"); move(6,hours_standing(f),q.after);
    if (q.rival!=NONE) {
        row(7,faction_name(q.rival));
        move(7,hours_standing(q.rival),q.rival_after);
    }
    if (q.leverage) row(8,"Receive 1 leverage.");
    if (q.result==BAD_SITE) hint(10,f==HF_CHAPEL ? "Visit Ash Chapel first." : "Visit Saint Orra first.");
    else if (q.result==NOT_READY) { hint(10,"Reopens in "); num(10,q.wait); add(10,q.wait==1u ? " bell." : " bells."); }
    else if (q.result==SHORT_CASH) hint(10,"The House purse is short.");
    else if (q.result==NEED_GOODS) hint(10,"The warehouse lacks the gift.");
    else if (q.result==FULL) hint(10,"Standing and leverage are full.");
    else if (q.result==CLOSED) hint(10,"The door is closed.");
    if (q.amends) hint(11,"Amends ask only for your time.");
    else if (q.good!=NONE) {
        row(11,"Held   "); num(11,R.inventory[q.good]); add(11," "); add(11,wares[q.good]);
    }
    hint(12,"One audience every three bells.");
    if (q.result==OKAY) hours_last_provision(13,q.good,1);
    else if (q.result==BAD_SITE)
        option(13,OP_ATLAS,f==HF_CHAPEL ? CHAPEL : CITY,f==HF_CHAPEL ? "Find Ash Chapel" : "Find Saint Orra");
    else if (q.result==NEED_GOODS) option(13,PG_BAG,0,"See warehouse");
    return q.result;
}

void hours_favour_receipt(uint8_t f) MINE_BANKED
{
    if (f>=HOURS_FACTIONS) return;
    gold(5,faction_name(f));
    row(7,"Standing gained   "); num(7,R.act_value);
    uint8_t allied=hours_standing(f)>=HF_ALLIED_AT;
    row(8,"Standing now   "); num(8,hours_standing(f));
    if (allied!=hours_alliance_before(f)) add(8,allied ? "  Ally gained" : "  Ally lost");
    if (R.act_cost) { row(9,"Paid   "); money(9,R.act_cost); }
    else if (R.act_good<GOODS) { row(9,"Gave 1 "); add(9,wares[R.act_good]); }
    row(10,"Leverage held   "); num(10,R.leverage);
    uint8_t rival=hours_rival(f);
    allied=hours_standing(rival)>=HF_ALLIED_AT;
    if (allied!=hours_alliance_before(rival)) {
        row(11,faction_name(rival)); add(11,"  "); num(11,hours_standing(rival));
        add(11,allied ? "  Ally gained" : "  Ally lost");
    }
    option(13,PG_FACTION,f,"Read their new terms");
}
