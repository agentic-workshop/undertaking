/* Petitions share the real rail survey, including the cost of earthworks,
 * future passengers and the changes needed if a direct line is lifted. */
#include "type.h"
#include "rail.h"
#include "reach.h"

static void name(uint8_t y,const char *label,uint8_t station)
{
    uint8_t h=reach_hex(station),x=reach_x(h)+1u;
    char square[2]={'A'+reach_y(h),0};
    row(y,label);
    reach_name(y,station);
    add(y,"   "); add(y,square);
    if (x<10u) add(y,"0");
    num(y,x);
}

static void quote(void)
{
    RailQuote q;
    if (!rail_quote(U.ref,&q)) {
        headline(0,"INCOMPLETE SURVEY");
        row(4,"Choose two stations.");
        option(15,OP_BACK,0,"Return");
        return;
    }
    uint8_t lift=q.old_train==1;
    headline(0,lift ? "LIFT THE LINE" : "RAILWAY PETITION");
    status_line(1);
    name(3,"Between   ",rail_from(U.ref));
    name(4,"and   ",rail_to(U.ref));
    caption(5,"Rail   ",q.distance);
    add(5,q.distance==1 ? " hex   " : " hexes   ");
    money(5,q.distance*3u);
    row(6,"Stations  $10");
#ifdef MINE_HOURS
    if (q.terminal_discount) {
        add(6,"-"); money(6,q.terminal_discount);
    }
#endif
    add(6,"  Terrain  "); money(6,q.works);
    gold(7,lift ? "One third back   +" : "New track   ");
    money(7,lift ? q.salvage : q.price);
    add(7,"    1 shift");
#ifdef MINE_HOURS
    if (U.tab==2u && q.terminal_discount) {
        row(8,"Logistics takes "); money(8,q.terminal_discount);
        add(8," off the price.");
    }
#endif
    row(9,"Train   ");
    if (q.old_train) num(9,q.old_train); else add(9,"none");
    add(9," to ");
    if (q.new_train) {
        num(9,q.new_train); add(9,q.new_train==1u ? " shift" : " shifts");
    } else add(9,"none");
    caption(10,"Orra stops   ",q.before.stops); add(10," to "); num(10,q.after.stops);
    gold(11,"Fares per shift   "); money(11,q.before.fares);
    add(11," to "); money(11,q.after.fares);
    if (q.old_orders!=q.new_orders) {
        uint8_t n=lift ? q.old_orders-q.new_orders : q.new_orders-q.old_orders;
        gold(12,lift ? "Pauses " : "Restarts "); num(12,n);
        add(12,n==1 ? " freight order." : " freight orders.");
    } else if (q.via!=NONE) {
        hint(12,lift ? "Change at  " : "Bypasses  ");
        reach_name(12,q.via);
    } else if (q.after.stops<q.before.stops) hint(12,"Cuts stops off from Orra.");
    else if (lift && q.new_train) hint(12,"A through route survives.");
    else if (!q.new_train) hint(12,"Only the road will remain.");
    else if (q.after.loops>q.before.loops) hint(12,"A circuit for the night mail.");
    else if (q.after.stops>q.before.stops) hint(12,"More stops on Orra routes.");
    else hint(12,"Junctions only at stations.");
    if (R.crisis && R.clock<=1u) gold(13,"Your last shift!");
    else if (!lift && R.cash<q.price) {
        gold(13,"House short   "); money(13,q.price-R.cash);
    } else if (lift && q.salvage>65535u-R.cash) gold(13,"No room for the refund.");
#ifdef MINE_HOURS
    /* Inspecting a working connection should never put removal under
     * the same button that opened it. Require a deliberate move down. */
    if (lift) {
        option(14,OP_BACK,0,"Keep track");
        order(15,ACT_LIFT_LINE,U.ref,"Lift track");
    } else {
        order(14,ACT_CONNECT,U.ref,"Commission this line");
        option(15,OP_BACK,0,"Leave unsigned");
    }
#else
    order(14,lift ? ACT_LIFT_LINE : ACT_CONNECT,U.ref,lift ? "Lift track" : "Commission this line");
    option(15,OP_BACK,0,"Leave unsigned");
#endif
    /* An estimate reached through the rate sheet can point to the
     * quoted station without charging the House or signing the line. */
    if (U.depth && U.back[U.depth-1u].page==PG_LINES) {
        uint8_t from=U.back[U.depth-1u].ref;
        if (from>=STATIONS) from=CITY;
        uint8_t to=rail_from(U.ref);
        if (to==from) to=rail_to(U.ref);
        option(16,OP_STATION,to,"Find   "); reach_name(16,to);
    }
    footer("A Confirm    B Cancel");
}

static void timetable(uint8_t start)
{
    Railway sheet;
    rail_ledger(&sheet);
    art(I_EXPRESS,5,"THE NIGHT MAIL");
    status_line(6);
    name(7,"From   ",start);
    caption(8,"All lines   ",sheet.lines); add(8,"   Orra loops   "); num(8,sheet.loops);
    gold(9,"Orra stops   "); num(9,sheet.stops);
    add(9,"    +"); money(9,sheet.fares); add(9," per shift");
    row(10,"Orra pays $1 for each set");
    row(11,"of up to three stops. First");
    row(12,"two loops add $1 apiece.");
    option(13,OP_PLAN,start,"Plot a line on the map");
    option(14,PG_SHIFT,0,"Run the works");
    option(15,OP_BACK,0,"Return");
    option(16,PG_TENDERS,0,"House tenders");
}

/* Three leaves cover all nineteen other stations. A direct line sells
 * for scrap. Every other row offers an express, even if a slower route
 * exists. The full estimate is always a separate decision. */
static void directory(uint8_t start)
{
    name(0,"From   ",start);
    U.style[0]=3;
    status_line(1);
    gold(3,"Train Quote   Destination");
    uint8_t at=(U.leaf-1u)*7u;
    for (uint8_t y=4u;y<11u && at<STATIONS-1u;++y,++at) {
        uint8_t stop=at+(at>=start);
        uint8_t service=rail_service(start,stop);
        uint8_t price=rail_price(start,stop);
        option(y,PG_LINK,rail_pair(start,stop),"");
        /* Two spaces match one digit on the engraved face. Keep the
         * service and cash columns aligned before the variable name. */
        if (service) { num(y,service); add(y,"   "); }
        else add(y,"-    ");
        if (service==1u) {
            price/=3u;
            add(y,price<10u ? "   +" : " +");
        } else if (price<100u) add(y,"  ");
        money(y,price);
        add(y,"    ");
        reach_name(y,stop);
    }
    hint(11,"1 Direct    +$ to lift track");
    hint(12,"2 Change    3 Night sleeper");
    hint(13,"- No train    Road if faster");
    row(14,"Linked pits save $1 a load");
    row(15,"to Orra. Letters take rail.");
    hint(16,"A   Review a line");
}

void page_lines(void) MINE_BANKED
{
    uint8_t start=U.ref<STATIONS ? U.ref : CITY;
    if (U.page==PG_LINK) quote();
    else if (U.leaf) directory(start);
    else timetable(start);
}
