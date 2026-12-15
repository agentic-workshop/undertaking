/* A consignment is addressed to one stop. Keep that address in the
 * bookmark when a line is built or a standing order runs across a bell.
 * Only the live offer can open the counterfoil for signature. */
#include "type.h"
#include "tenders.h"
#include "rail.h"
#include "reach.h"
#ifdef MINE_HOURS
#include "hours/regional.h"
#endif

static void address(uint8_t y,uint8_t station)
{
    uint8_t hex=reach_hex(station),column=reach_x(hex)+1u;
    char letter[2]={'A'+reach_y(hex),0};
    add(y,letter);
    if (column<10u) add(y,"0");
    num(y,column);
    add(y,"  ");
    reach_name(y,station);
}

static void clock_line(uint8_t y,uint8_t n,uint8_t ahead)
{
    gold(y,ahead ? "Opens in  " : "Closes in  ");
    num(y,n);
    add(y,n==1u ? " shift" : " shifts");
}

static void roster(void)
{
    Tender q;
    art(I_MAIL,5,U.leaf ? "AFTER THE BELL" : "HOUSE TENDERS");
    status_line(6);
    tender_quote(0,0,&q);
    clock_line(7,q.left,U.leaf);
    add(7,U.leaf ? "   At today's ask" : "  One per family");
    for (uint8_t w=0;w<WARDS;++w) {
        uint8_t y=8u+w*2u;
        if (w || U.leaf) tender_quote(w,U.leaf,&q);
        option(y,PG_WAYBILL,(q.station-PLACES)*WARDS+w,families[R.dynasty[w]]);
        add(y,"    "); add(y,wares[q.good]); add(y,"   ");
        if (q.done) add(y,"Signed");
        else if (!q.train) add(y,"No line");
        else { add(y,"+"); money(y,q.fee); }
        hint(y+1u,"    ");
        address(y+1u,q.station);
    }
    if (R.where!=CITY || R.travelling) hint(16,"Based on your last post.");
    else hint(16,U.leaf ? "Left   Current tenders" : "Right   Next destinations");
}

static void stamp(uint8_t w)
{
    headline(0,"THE SIXTH BELL");
    status_line(1);
    row(4,"That offer has expired.");
    gold(6,"Last stop   ");
    reach_name(6,PLACES+U.ref/WARDS);
    row(8,"A fresh bill has arrived.");
    option(11,OP_BACK,0,"Return to offers");
    option(13,OP_STATION,PLACES+U.ref/WARDS,"Find the old address");
    hint(15,"From   "); add(15,families[R.dynasty[w]]);
}

static void instruction(const Tender *q)
{
    if (q->done) gold(10,"Signed. Wait for the bell.");
    else if (q->cash_result==WAIT_DUE) gold(10,"Future bill. Prices vary.");
    else if (q->cash_result==BAD_SITE) gold(10,"Ship from Saint Orra.");
    else if (!q->train) gold(10,"Link this stop to Orra.");
    else if (q->cash_result==NEED_GOODS) gold(10,"Buy or make the goods.");
    else if (q->cash_result==FULL) gold(10,"No room for full payment.");
    else gold(10,"One piece. One shift.");
}

/* The terms follow the selected family. Avoid quoting a canvass
 * outside town, since even that fee can betray a lost privilege. */
static void terms(uint8_t w,uint8_t stop)
{
    const Holding *h=&R.site[DISTRICT+w];
    headline(0,"THE SIXTH BELL");
    row(1,"In Orra load one piece per");
    row(2,"family every six shifts.");
    gold(4,"Invoice   Ask plus rail");
    row(5,"Direct +$12   Change +$8");
    row(6,"Longer +$4   Charter +$2");
    row(7,"Live ward service +$4");
    gold(9,"Sponsor   Ask less $6");
    row(10,"Gain one support instead.");
    row(11,"Rivals may contest it.");
    if (R.where!=CITY || R.travelling) {
        hint(13,"Check the terms in Orra.");
        option(14,OP_STATION,CITY,"Find Saint Orra");
    } else {
        if (!h->owned) hint(13,"Lease to sponsor a ward.");
        else if (h->fault) hint(13,"Repair before sponsoring.");
        else if (R.votes[w]>=5u) hint(13,"The ward is fully behind you.");
        else {
            row(13,"Or canvass   "); money(13,campaign_canvass_price(w));
            add(13,"   1 shift");
        }
        option(14,PG_WARD,w,"Visit   "); add(14,wards[w]);
    }
    option(15,OP_STATION,stop,"Find   "); reach_name(15,stop);
    option(16,OP_BACK,0,"Return to offers");
}

static void waybill(void)
{
    Tender q;
    uint8_t w=U.ref%WARDS,stop=PLACES+U.ref/WARDS;
    if (U.leaf) { terms(w,stop); return; }
    tender_quote(w,0,&q);
    uint8_t ahead=q.station!=stop,left=q.left;
    if (ahead) {
        tender_quote(w,1,&q);
        if (q.station!=stop) { stamp(w); return; }
    }
    headline(0,families[R.dynasty[w]]);
    status_line(1);
    row(2,"From  "); add(2,wards[w]);
    gold(3,"To  "); address(3,stop);
    clock_line(4,left,ahead);
    row(5,wares[q.good]); add(5,"   Held "); num(5,R.inventory[q.good]);
    add(5,"   Ask "); money(5,q.price);
    row(6,"Train   ");
    if (q.train) {
        add(6,q.train==1 ? "Direct" : q.train==2 ? "One change" : "Long route");
        add(6,"   +"); money(6,16u-4u*q.train);
    } else add(6,"No service");
    row(7,"Ward service +"); money(7,q.service*4u);
    add(7,"   Charter +"); money(7,q.charter*2u);
    caption(8,"Support   ",q.sway); add(8,"/5");
    if (!q.train) { add(8,"   Direct pays "); money(8,q.fee+12u); }
    else if (q.train>1) { add(8,"   Direct adds "); money(8,(q.train-1u)*4u); }
    if (q.distant && R.site[DISTRICT+w].owned) {
        hint(9,"Last report   Shift ");
        num(9,R.site[DISTRICT+w].known.tick);
    } else {
#ifdef MINE_HOURS
        if (!ahead) option(9,PG_PORT,w,"Larger freight lots");
        else
#endif
            hint(9,"Right   Terms and bonuses");
    }
    instruction(&q);
    if (q.cash_result==OKAY) {
        review(11,ACT_INVOICE,w,"Invoice     +"); money(11,q.fee);
    } else if (q.train && !q.done) {
        hint(11,"At today's ask    +"); money(11,q.fee);
    }
    if (q.support_result==OKAY) {
        review(12,ACT_SPONSOR,w,"Sponsor  +"); money(12,q.support);
        add(12,"   +1 support");
    } else if (!q.done) {
        if (q.support_result==NEED_TITLES) hint(12,"Lease to sponsor a ward.");
        else if (q.support_result==CLOSED) hint(12,"Repair before sponsoring.");
        else if (q.sway==5u) hint(12,"Support at its limit.");
        else hint(12,"Sponsorship   Ask less $6");
    }
    if (q.train!=1u) {
        option(13,PG_LINK,rail_pair(CITY,stop),"Quote direct line    ");
        money(13,rail_price(CITY,stop));
    }
    option(14,OP_STATION,stop,"Find   "); reach_name(14,stop);
    if (R.where==CITY) {
        option(15,PG_GOOD,q.good,"Market   "); add(15,wares[q.good]);
        option(16,PG_MILL,w,"Visit   "); add(16,wards[w]);
    } else option(15,OP_STATION,CITY,"Find Saint Orra");
}

static void confirm(void)
{
    Tender q;
    uint8_t sponsor=U.code==ACT_SPONSOR;
    tender_quote(U.arg,0,&q);
    art(I_MAIL,5,sponsor ? "SPONSOR THE WARD" : "INVOICE THE HOUSE");
    row(6,families[R.dynasty[U.arg]]);
    add(6,"    "); reach_name(6,q.station);
    row(7,"Load 1 "); add(7,wares[q.good]);
    add(7,"   Held "); num(7,R.inventory[q.good]);
    gold(8,"Paid on loading   +"); money(8,sponsor ? q.support : q.fee);
    if (sponsor) {
        caption(9,"Support   ",R.votes[U.arg]);
        add(9," to "); num(9,R.votes[U.arg]+1u);
        row(10,"A rival may oppose it.");
        row(11,"You give up  "); money(11,q.fee-q.support);
    } else {
        row(9,"Full price and bonuses.");
        row(10,"No support or favour.");
    }
    if (R.crisis && R.clock<=1u) gold(12,"Your last shift!");
    else gold(12,"One shift. Bill closes.");
#ifdef MINE_HOURS
    uint8_t demand=hours_freight_demand(q.good);
    uint8_t order=sponsor ? 2u : 1u;
    row(13,"Freight demand +"); money(13,demand>order+1u ? demand-1u : order);
#endif
    option(14,OP_ACCEPT,0,"Sign the waybill");
    option(15,OP_BACK,0,"Leave unsigned");
    footer("A Choose    B Cancel");
}

static void receipt(void)
{
    uint8_t w=U.ref%WARDS;
    art(I_MAIL,5,"LOADED AT ORRA");
    status_line(6);
    row(8,"One "); add(8,wares[GLASS+w]); add(8," to ");
    reach_name(8,R.act_cost);
    gold(9,families[R.dynasty[w]]); add(9," paid   +"); money(9,R.act_value);
    if (U.ref>=WARDS) {
        row(11,wards[w]); add(11,"   "); num(11,U.mark);
        add(11," to "); num(11,R.votes[w]);
        if (R.votes[w]>U.mark) row(12,"Your support grew.");
        else if (R.votes[w]<U.mark) row(12,"The ward turned on you.");
        else row(12,"Your gain did not hold.");
    } else row(11,"Invoice settled in full.");
#ifdef MINE_HOURS
    row(13,"Freight demand +"); money(13,hours_freight_demand(GLASS+w));
#endif
    if (!(R.turn%6u)) gold(14,"New tenders are in.");
    else hint(14,"One bill per family.");
    footer("B   Back to the waybill");
}

void page_waybill(void) MINE_BANKED
{
    if (U.page==PG_TENDERS) roster();
    else if (U.page==PG_WAYBILL) waybill();
    else if (U.page==PG_CONFIRM) confirm();
    else receipt();
}
