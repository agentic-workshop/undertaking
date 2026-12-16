/* The surveyor reads the paid network, plus at most one unsigned line.
 * Rebuild from the original pair on return, including after an order. */
#include "type.h"
#include "rail.h"
#include "reach.h"

static void stop(uint8_t y,const char *prefix,uint8_t node)
{
    uint8_t hex=reach_hex(node),x=reach_x(hex)+1u;
    char square[2]={'A'+reach_y(hex),0};
    row(y,prefix);
    add(y,square);
    if (x<10u) add(y,"0");
    num(y,x);
    add(y,"   ");
    reach_name(y,node);
}

static uint8_t cost(uint8_t pair)
{
    return rail_price(rail_from(pair),rail_to(pair));
}

static void service(uint8_t n)
{
    if (!n) {
        gold(11,"No train after removal");
        hint(12,"Travellers must use the road.");
        return;
    }
    caption(11,"Changes   ",n-2u);
    add(11,n>3u ? "   Sleeper   3 shifts" : n==3u ? "   Train   2 shifts" : "   Direct   1 shift");
    U.style[11]=2;
    hint(12,n>3u ? "The sleeper caps travel at 3." : "If faster, travel by road.");
}

/* Only a petition's first leaf can order construction or salvage.
 * An alternate opens its own first leaf, never an immediate order. */
static void compare(void)
{
    uint8_t pair=U.ref;
#ifdef MINE_HOURS
    headline(0,"RAIL LINK PREVIEW");
#else
    headline(0,"THE SURVEYORS");
#endif
    status_line(1);
    if (pair>=RAIL_PAIRS) {
        row(4,"Choose two stations.");
        option(15,OP_BACK,0,"Return");
        return;
    }
    uint8_t a=rail_from(pair),b=rail_to(pair),path[STATIONS];
    uint8_t current=rail_service(a,b),direct=cost(pair);
    uint8_t toggle=current ? (current==1u ? pair : NONE) : rail_bridge(pair);
    uint8_t n=rail_route(pair,toggle,path);
    stop(3,"From  ",a);
    stop(4,"To      ",b);
    if (!current) {
        uint8_t price=cost(toggle);
        gold(6,"Cheapest new link   "); money(6,price);
        stop(7,"   ",rail_from(toggle));
        stop(8,"   ",rail_to(toggle));
        if (toggle==pair) row(9,"Direct is already cheapest.");
        else {
            row(9,"Direct  "); money(9,direct);
            add(9,"    Save  "); money(9,direct-price);
        }
    } else if (current==1u) {
        gold(6,"Lift this line    +"); money(6,direct/3u);
        row(7,n ? "A detour would remain." : "The line has no detour.");
        if (n) stop(8,"Via   ",path[1]);
        else hint(8,"The two sides would split.");
        row(9,"Keeping the line is free.");
    } else {
        gold(6,"Existing route   $0");
        stop(7,"Via   ",path[1]);
        row(8,"Direct express   "); money(8,direct);
        hint(9,"One shift by express.");
    }
    service(n);
    if (n) option(14,OP_TRACE,toggle,current==1u ? "Trace the detour" : "Trace route on map");
    if (!current && toggle!=pair) {
        option(15,PG_LINK,toggle,"Review link   ");
        money(15,cost(toggle));
    }
    option(16,OP_BACK,0,"Leave unsigned");
}

static void follow(void)
{
    uint8_t path[STATIONS],pair=U.depth ? U.back[U.depth-1u].ref : NONE;
    uint8_t n=rail_route(pair,U.ref,path);
    /* While this modal atlas is open, the seed-entry scratch word
     * holds only a leg count. The path itself lives for one draw. */
    U.draft=0;
    if (n<2u) {
        headline(0,"NO THROUGH TRAIN");
        option(15,OP_BACK,0,"Return");
        footer("B Back");
        return;
    }
    U.draft=n-1u;
    if (U.mark>=U.draft) U.mark=0;
    uint8_t a=path[U.mark],b=path[U.mark+1u];
    U.anchor=a;
    R.focus=reach_hex(b);
    art(I_MAP,14,0);
    stop(14,"From  ",a);
    stop(15,"To      ",b);
    gold(16,"Leg "); num(16,U.mark+1u); add(16,"/"); num(16,U.draft);
    if (rail_linked(a,b)) add(16,"    In service");
    else {
        add(16,"    Proposed  ");
        money(16,rail_price(a,b));
    }
    footer("D-pad Step   A+B Zoom   B Back");
}

void page_itinerary(void) MINE_BANKED
{
    if (U.page==PG_TRACE) follow();
    else compare();
}
