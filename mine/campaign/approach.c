/* A survey is a bookmark to a destination. Returning from a signature
 * redraws the route from the new holdings, including any changed bids. */
#include "type.h"
#include "streets.h"

static void address(uint8_t y,uint8_t cell)
{
    uint8_t r=cell/STREET_COLS,c=cell-r*STREET_COLS+1u;
    char label[4];
    label[0]='A'+r;
    if (c>=10u) {
        label[1]='1';
        label[2]='0'+c-10u;
        label[3]=0;
    } else {
        label[1]='0'+c;
        label[2]=0;
    }
    add(y,label);
}

/* The goal can become ours, or the works close, while the player is
 * away from the survey. Never keep a stale link to a former first deed. */
static void stopped(uint8_t goal,const StreetTile *t)
{
    uint8_t w=t->ward,id=DISTRICT+w;
    const Holding *h=R.site+id;
    if (R.where!=CITY || goal>=STREET_CELLS) {
        gold(4,"Visit Saint Orra to plan.");
        option(14,OP_BACK,0,"Close survey");
        return;
    }
    if (t->id!=NONE || t->kind==ST_CANAL) gold(4,"No deed at this address.");
    else if (t->kind==ST_MARSH) gold(4,"Await the next bank opening.");
    else if (t->held) {
        gold(4,"Goal held   "); address(4,goal);
        row(5,"The House owns this block.");
    } else if (!h->owned || h->fault || !R.votes[w]) {
        gold(4,"No open workshop.");
        if (h->fault && h->owned) option(14,PG_UPKEEP,id,"Restore service");
        else option(14,PG_WARD,w,h->owned ? "Canvass at workshop" : "Lease the workshop");
    } else {
        gold(4,"No path in this ward.");
        row(5,"Try a different frontage.");
        option(14,PG_PRECINCT,w,"Neighbourhood");
    }
    option(16,OP_LOCATE,goal,"Mark goal   "); address(16,goal);
}

void page_approach(void) MINE_BANKED
{
    uint8_t goal=U.ref;
    StreetRoute route;
    StreetQuote q;
    street_approach(goal,&route);
    headline(0,"APPROACH TO   ");
    if (goal<STREET_CELLS) address(0,goal);
    status_line(2);
    footer("A Pick    B Back to lot");
    if (!route.count) {
        street_tile(goal,&q.tile);
        stopped(goal,&q.tile);
        return;
    }
    uint8_t first=route.lots[0];
    street_quote(first,&q);
    row(1,wards[q.tile.ward]);
    uint8_t office=street_office(goal);
    if (office!=NONE) {
        add(1,"    By "); add(1,ward_name(office));
    }
    row(4,"Held edge   "); address(4,route.from);
    gold(5,""); num(5,route.count);
    add(5,route.count==1u ? " block    " : " blocks    ");
    num(5,route.count); add(5,route.count==1u ? " shift" : " shifts");
    /* Wrap the ordered deeds at five addresses, even for double digits. */
    uint8_t y=6;
    for (uint8_t i=0;i<route.count;++i) {
        if (i==19u && route.count>20u) { add(y," ..."); break; }
        if (i && !(i%5u)) ++y;
        if (i%5u) add(y," > ");
        else row(y,"");
        address(y,route.lots[i]);
    }
    gold(10,"First deed   "); address(10,first);
    if (q.sides>1u) add(10,"   Save $3");
    else if (q.tile.contested) add(10,"   Rival +$4");
#ifdef MINE_TRIAL
    row(11,q.upkeep || q.after_upkeep ? "Idle net   " : "Ward rents   ");
#else
    row(11,"Ward rents   ");
#endif
    money(11,q.rent);
    add(11," to "); money(11,q.after);
    if (q.support) add(11,"   +1 support");
    if (R.cash<q.cost) {
        hint(12,"Short by $"); num(12,q.cost-R.cash);
    } else if (R.crisis && R.clock<=route.count) hint(12,"Orra falls within this run.");
    else hint(12,"Prices may change each shift.");
#ifdef MINE_TRIAL
    if (q.after_upkeep) {
        hint(13,"Upkeep "); money(13,q.after_upkeep); add(13," without an auto batch.");
    }
#endif
    option(14,PG_BLOCK,first,"Inspect "); address(14,first);
    add(14,"    "); money(14,q.cost);
    option(15,OP_LOCATE,first,"Mark next block   "); address(15,first);
    if (first!=goal) {
        option(16,OP_LOCATE,goal,"Mark goal   "); address(16,goal);
    }
}
