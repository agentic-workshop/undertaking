#include "type.h"
#include "menu/layout.h"
#include "menu/places.h"
#include "rail.h"
#include "reach.h"

static void action(uint8_t page,uint8_t ref,const char *label)
{
    option(7u+U.choices,page,ref,label);
}

static void city_office(uint8_t id,uint8_t local)
{
    static const uint8_t doors[]={PG_MARKET,PG_COUNCIL,PG_LAB,PG_BANK,PG_CLUB};
    static const uint8_t pictures[]={I_EXCHANGE,I_CROWN,I_LAB,I_PAPER,I_PAPER};
    static const char *const visits[]={"Enter the Exchange","Enter Council","Enter the College",
                                       "Enter Exchange Bank","Enter the Cinder Club"};
    uint8_t office=id-ST_EXCHANGE;
    U.art=pictures[office];
    if (local) action(doors[office],0,visits[office]);
    switch (id) {
    case ST_EXCHANGE:
        if (local) { gold(6,"Commission   "); add(6,wares[GLASS+R.deal]); }
        if (!local) action(PG_MARKET,0,"Exchange prices");
        action(PG_HOURS_MARKET,R.industry,"Market forecast");
        if (local) action(PG_DEMAND,0,"Commission");
        action(PG_PORT,NONE,"Freight office");
        break;
    case ST_COUNCIL:
        if (local) { gold(6,"Ward votes   "); num(6,campaign_count(N_VOTES)); add(6,"/3"); }
        action(PG_VOTES,0,"Ward votes");
        if (local) action(PG_APPEAL,NONE,"Court of Appeal");
        break;
    case ST_COLLEGE:
        if (local) {
            gold(6,"Workshop licences   "); num(6,R.research); add(6,"/2");
            action(PG_SCIENCE,0,"Patent Book");
        }
        action(PG_RECIPES,GLASS,"Recipe map");
        break;
    case ST_BANK:
        if (local) {
            gold(6,"City debt   "); money(6,R.debt);
            action(PG_FINANCE,0,"Letters of credit");
        }
        action(PG_LOANS,0,"Loans and advances");
        break;
    case ST_CLUB:
        if (local) gold(6,R.strikes>=3u ? "Warehouse guarded" : "Club notes and patrons");
        action(PG_FACTIONS,0,"Reputation and patrons");
        break;
    }
    if (local && id!=ST_EXCHANGE) action(PG_PRIVILEGE,id,"Civic privilege");
}

void menu_overview(void) MINE_BANKED
{
    StreetTile tile;
    uint8_t cell=U.ref,local=R.where==CITY && !R.travelling;
    street_tile(cell,&tile);
    uint8_t ward=tile.ward,id=DISTRICT+ward;
    const Holding *holding=&R.site[id];
    art(CARD_SCENE+3u,5,0);
    street_heading(5,cell,&tile);
    if (!local) {
        gold(6,"Away from Saint Orra");
        action(OP_TOWN,0,"Review journey to Orra");
    }
    if (cell==ST_WELL_CELL) {
        U.art=I_CHAPEL;
        if (local) {
            gold(6,"Old God investigations");
            action(PG_WELL,0,"Enter Saint's Well");
        }
        action(PG_CASES,0,"Casebook");
        action(PG_TREASURY,0,"Heirloom treasury");
    } else if (cell==ST_CENTRAL_CELL) {
        U.art=I_EXPRESS;
        if (local) {
            gold(6,"Rail journeys and services");
            action(PG_STATION,0,"Enter Central Station");
        }
        action(PG_LINES,NONE,"Railway network");
        action(PG_SCIENCE,0,"Rail research");
    } else if (tile.id<WARDS) {
        if (local) {
            if (!holding->owned) gold(6,"Workshop lease available");
            else if (tile.stalled) gold(6,"Workshop rents halted");
            else { gold(6,"Workshop support "); num(6,R.votes[ward]); add(6,"/5"); }
            action(PG_WARD,ward,"Visit workshop");
            action(PG_MILL,ward,"Make goods");
        } else action(PG_RECIPES,GLASS+ward,"Workshop recipe");
        if (holding->owned) action(PG_REPORT,id,"Ward statement");
        action(PG_VOTES,ward+1u,"Ward votes");
        if (local) action(PG_PRECINCT,ward,"Neighbourhood");
    } else if (tile.id!=NONE) {
        city_office(tile.id,local);
    } else if (local) {
        const char *label="Inspect block";
        if (tile.kind==ST_CANAL) { gold(6,"Canal   No lot"); label="Inspect canal"; }
        else if (tile.kind==ST_MARSH) { gold(6,"Undrained marsh"); label="Inspect marsh"; }
        else if (tile.stalled) gold(6,"Block rents halted");
        else if (tile.active) gold(6,"House service funded");
        else if (tile.held) gold(6,"House block");
        else gold(6,tile.contested ? "Rival bid on block" : "Unclaimed block");
        action(PG_BLOCK,cell,label);
        action(PG_PRECINCT,ward,"Neighbourhood");
        if (tile.kind!=ST_CANAL && tile.kind!=ST_MARSH)
            action(PG_WARD,ward,"Visit ward workshop");
    } else action(PG_VOTES,ward+1u,"Filed ward votes");
    if (local && U.choices<5u) action(PG_ADDRESSES,0,"Street directory");
}

static void coordinate(uint8_t row_number,uint8_t hex)
{
    char letter[2]={'A'+reach_y(hex),0};
    add(row_number,"   ");
    add(row_number,letter);
    num(row_number,reach_x(hex)+1u);
}

static void journey(uint8_t hex,uint8_t station)
{
    uint8_t time=campaign_turns(R.home,hex);
    uint8_t rail=rail_service(reach_node(R.home),station);
    if (R.crisis && R.clock<=time) gold(6,"Trip outlasts the clock");
    else {
        gold(6,rail && rail==time ? "Rail   " : "Road   ");
        num(6,time);
        add(6,time==1u ? " shift" : " shifts");
    }
    action(PG_RIDE,hex,"Review journey");
}

static void regional_holding(uint8_t station,uint8_t local)
{
    const Holding *holding=&R.site[station];
    if (local) {
        if (!holding->owned) {
            gold(6,"Here   Lease ");
            money(6,campaign_price(station));
            action(PG_LAND,station,"Lease terms");
        } else if (station<PITS) {
            action(PG_MINE,station,"Mine books");
            action(PG_WORKS,station,"Mine works");
            action(PG_UPKEEP,station,"Service and patrols");
        } else action(PG_LAND,station,"Visit the holding");
    }
    if (holding->owned) action(PG_REPORT,station,"Holding statement");
}

void menu_region(void) MINE_BANKED
{
    uint8_t hex=U.ref,station=reach_node(hex),local=hex==R.home && !R.travelling;
    static const uint8_t pictures[]={I_PIT,I_PIT,I_PIT,I_DOCK,I_RAIL,CARD_SCENE+3u,I_CHAPEL,I_PEAK};
    art(station<PLACES ? pictures[station] : I_ROAD,5,0);
    headline(5,"");
    if (station<STATIONS) reach_name(5,station);
    else { add(5,"Wild country"); coordinate(5,hex); }
    if (local) gold(6,"Your present location");
    else journey(hex,station);

    if (station<DISTRICT) regional_holding(station,local);
    else if (station==CITY) {
        if (local) action(PG_TOWN,0,"Open city map");
        action(PG_VOTES,0,local ? "Ward votes" : "Filed ward votes");
        action(PG_MARKET,0,local ? "Trade at Exchange" : "Exchange prices");
    } else if (station==CHAPEL || station==PEAK) {
        if (local) action(station==CHAPEL ? PG_CHAPEL : PG_MOUNT,0,
                          station==CHAPEL ? "Enter Ash Chapel" : "Visit Mount Orra");
        action(PG_PATHS,0,"Paths to the summit");
    } else if (local) {
        if (station<STATIONS && reach_seen(hex)) action(PG_SERVICE,station,"Charter and orders");
        if (hex<HEXES) action(PG_WILD,hex,"Inspect local country");
        else action(PG_RANGE,hex,reach_seen(hex) ? "Read survey" : "Survey this site");
    }
    if (station<STATIONS) {
        action(OP_PLAN,station,"Plot a rail line");
        action(PG_LINES,station,"Railway network");
    }
}
