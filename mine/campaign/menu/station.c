#include "type.h"
#include "menu/layout.h"
#include "rail.h"

static void railway(void)
{
    Railway sheet;
    rail_ledger(&sheet);
    gold(6,"Fares "); money(6,sheet.fares); add(6," per shift");
    option(7,PG_LINES,CITY,"Timetable");
    option(8,OP_PLAN,CITY,"Plot a rail line");
    option(9,PG_PORT,NONE,"Freight office");
    caption(10,"Open lines ",sheet.lines);
    add(10,"   Orra stops "); num(10,sheet.stops);
    caption(11,"Orra circuits ",sheet.loops);
    row(12,"The House earns $1 per group");
    row(13,"of up to three connected stops.");
    row(14,"The first two circuits add $1 each.");
    option(15,PG_MANUAL,HI_ROUTE,"[i] Rail routes");
    option(16,PG_MANUAL,HI_TENDER,"[i] Freight tenders");
}

static void research(void)
{
    uint8_t logistics=hours_level(HX_LOGISTICS),haulage=hours_level(HX_HAULAGE);
    gold(6,"House patents");
    option(7,PG_TECHNIQUE,HX_LOGISTICS,"Logistics");
    option(8,PG_TECHNIQUE,HX_HAULAGE,"Pit haulage");
    option(10,PG_MANUAL,HI_TECH_BASE+HX_LOGISTICS,"[i] Logistics   Rank "); num(10,logistics);
    row(11,"Direct links to Saint Orra -"); money(11,logistics);
    row(12,"Port freight receipts +"); money(12,2u*logistics);
    option(14,PG_MANUAL,HI_TECH_BASE+HX_HAULAGE,"[i] Haulage   Rank "); num(14,haulage);
    caption(15,"Pit cart speed +",10u*haulage); add(15,"%");
    row(16,"Rank I unlocks fast carts.");
}

void menu_station(void) MINE_BANKED
{
    art(I_EXPRESS,5,"Central Station");
    if (U.tab) research();
    else railway();
}
