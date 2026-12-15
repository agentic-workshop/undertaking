#include "type.h"
#include "workers.h"

static const char *station_name(uint8_t kind)
{
    switch (kind) {
    case B_DRILL: return "Drill";
    case B_HEAVY_DRILL: return "Heavy drill";
    case B_TURRET: return "Tower";
    case B_ARC: return "Arc tower";
    default: return "Station";
    }
}

static void station_label(uint8_t y,const HoursStation *station)
{
    row(y,station_name(station->kind));
    add(y," "); num(y,station->x);
    add(y,","); num(y,station->y);
}

static void wages(uint8_t y,uint8_t hands)
{
    option(y,PG_MANUAL,HI_WAGES,"[i] Field payroll ");
    money(y,hands*HOURS_CREW_RATE);
    row(y+1u,"Due every 96 field ticks.");
    option(y+2u,PG_MANUAL,HI_WAGES,"[i] Away payroll ");
    money(y+2u,hands ? hands+1u : 0);
    row(y+3u,"Due each away shift.");
}

uint8_t hours_crew_chunks(uint8_t pit,uint8_t tab) MINE_BANKED
{
    if (!tab) return 1;
    uint8_t n=hours_crew_stations(pit,0,0,0);
    return n ? (n+HOURS_CREW_PAGE_SIZE-1u)/HOURS_CREW_PAGE_SIZE : 1;
}

static void summary(uint8_t pit)
{
    uint8_t hands=HRS.crew[pit].hands, posted=hours_crew_posted(pit);
    uint8_t stations=hours_crew_stations(pit,0,0,0);
    option(3,PG_MANUAL,HI_HANDS,"[i] Hands ");
    num(3,hands);
    add(3,"   Idle "); num(3,hands-posted);
    option(4,PG_MANUAL,HI_STAFFED,"[i] Posts ");
    num(4,posted);
    add(4,"   Vacant "); num(4,stations-posted);
    wages(6,hands);
    if (hands<HOURS_CREW_SLOTS) {
        review(11,ACT_CREW,HOURS_CREW_ARG(pit,HOURS_CREW_HIRE),"Hire a hand ");
        money(11,HOURS_CREW_FEE);
    }
    if (hands>posted)
        review(12,ACT_CREW,HOURS_CREW_ARG(pit,HOURS_CREW_DISCHARGE),"Discharge an idle hand");
    option(14,PG_SUPPLY,pit,"Fuel locker");
}

static void floor_book(uint8_t pit)
{
    HoursStation list[HOURS_CREW_PAGE_SIZE];
    uint8_t start=U.leaf*HOURS_CREW_PAGE_SIZE;
    uint8_t n=hours_crew_stations(pit,start,list,HOURS_CREW_PAGE_SIZE);
    uint8_t idle=HRS.crew[pit].hands>hours_crew_posted(pit);
    if (!n) row(4,"There are no rigs or towers.");
    for (uint8_t i=0;i<HOURS_CREW_PAGE_SIZE && start+i<n;++i) {
        const HoursStation *station=&list[i];
        uint8_t y=3u+i*3u;
        uint8_t filled=hours_staffed(pit,station->index);
        station_label(y,station);
        add(y,filled ? "  Posted" : "  Vacant");
        option(y+1u,PG_MANUAL,HI_HEALTH,"[i] Condition ");
        num(y+1u,station->hp); add(y+1u,"/"); num(y+1u,station->max_hp);
        if (filled)
            review(y+2u,ACT_CREW,HOURS_CREW_ARG(pit,station->index+HOURS_CREW_RELIEVE),"Relieve this hand");
        else if (idle)
            review(y+2u,ACT_CREW,HOURS_CREW_ARG(pit,station->index),"Post an idle hand");
        else hint(y+2u,"No idle hand.");
    }
}

void hours_page_crews(void) MINE_BANKED
{
    uint8_t pit=U.ref;
    if (pit>=PITS || !R.site[pit].owned) {
        headline(1,"Crew book");
        row(4,"No crew book for this lease.");
        return;
    }
    headline(1,site(pit));
    if (U.tab) floor_book(pit);
    else summary(pit);
}

void hours_crew_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg>>6, order=arg&63u;
    if (code!=ACT_CREW || pit>=PITS || !R.site[pit].owned) return;
    uint8_t result=hours_crew_quote(arg);
    gold(4,site(pit));
    if (result!=OKAY) {
        if (result==SHORT_CASH) row(6,"The House needs $3.");
        else if (result==FULL) row(6,"The roster is full.");
        else if (result==INSUFFICIENT) row(6,"There is no idle hand.");
        else row(6,"This instruction has lapsed.");
        return;
    }
    uint8_t hands=HRS.crew[pit].hands;
    if (order==HOURS_CREW_HIRE) {
        row(6,"Hire one idle hand.");
        row(7,"Fee to the House ");
        money(7,HOURS_CREW_FEE);
        ++hands;
    } else if (order==HOURS_CREW_DISCHARGE) {
        row(6,"Discharge one idle hand.");
        row(7,"House fee $0");
        --hands;
    } else {
        HoursStation station;
        uint8_t index=order;
        if (order>=HOURS_CREW_RELIEVE) index-=HOURS_CREW_RELIEVE;
        if (!hours_crew_station(pit,index,&station)) return;
        station_label(6,&station);
        row(7,order>=HOURS_CREW_RELIEVE ? "Relieve the posted hand." : "Post one idle hand.");
        row(8,"House fee $0");
    }
    row(10,"Field payroll "); money(10,hands*HOURS_CREW_RATE);
    row(11,"Away payroll "); money(11,hands ? hands+1u : 0);
}
