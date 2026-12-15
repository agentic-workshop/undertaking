#include "type.h"
#include "fuel.h"
#include "engineering.h"
#include "workers.h"

/* Live reserves stay in fixed WRAM so a stoker never has to move the
 * stack or the lens to light a boiler. Only two bytes cross to the book. */
static uint8_t bunker, burned;

void hours_fuel_init(uint8_t pit) MINE_BANKED
{
    HRS.crew[pit].bunker=HH_OPENING_COAL;
    HRS.crew[pit].usage=HRS.crew[pit].price=0;
}

void hours_fuel_fetch(uint8_t pit) MINE_BANKED
{
    bunker=HRS.crew[pit].bunker;
    burned=HRS.crew[pit].usage;
}

void hours_fuel_archive(uint8_t pit) MINE_BANKED
{
    HRS.crew[pit].bunker=bunker;
    HRS.crew[pit].usage=burned;
}

uint8_t hours_fuel_stock(void) MINE_BANKED
{
    return bunker;
}

static uint8_t take_coal(uint8_t *stock,uint8_t *usage)
{
    if (!*stock) return 0;
    --*stock;
    if (*usage<255u) ++*usage;
    return 1;
}

static uint8_t burn_length(uint8_t rank)
{
    return 32u+8u*rank;
}

uint8_t hours_fuel_ignite(void) MINE_BANKED
{
    if (!take_coal(&bunker,&burned)) return 0;
    return burn_length(hours_field_level(HX_BOILERS));
}

uint8_t hours_fuel_is_coal(uint8_t x,uint8_t y) MINE_BANKED
{
    return hours_coal(mine_sim.seed,x,y);
}

static uint8_t fill(uint8_t *stock,uint8_t amount)
{
    if (*stock>=HH_BUNKER_MAX) return 0;
    uint8_t room=HH_BUNKER_MAX-*stock;
    if (amount>room) amount=room;
    *stock+=amount;
    return amount;
}

uint8_t hours_fuel_unload(uint8_t amount) MINE_BANKED
{
    return fill(&bunker,amount);
}

uint8_t hours_fuel_store(uint8_t pit,uint8_t amount) MINE_BANKED
{
    return fill(&HRS.crew[pit].bunker,amount);
}

uint8_t hours_fuel_remote(uint8_t pit,SimState *sim) MINE_BANKED
{
    SimMachine *boiler=0;
    HoursCrew *crew=&HRS.crew[pit];
    uint8_t left=FIELD_TICKS;
    for (uint8_t i=0;i<sim->machine_count;++i) {
        SimMachine *m=&sim->machines[i];
        if (m->kind!=B_BOILER || !m->hp) continue;
        if (!boiler) boiler=m;
        if (m->y==WORLD_SURFACE_Y) {
            boiler=m;
            break;
        }
    }
    if (!boiler) return 0;
    while (left) {
        if (!boiler->timer) {
            if (!take_coal(&crew->bunker,&crew->usage)) break;
            boiler->timer=burn_length(hours_level(HX_BOILERS));
        }
        uint8_t run=boiler->timer<left ? boiler->timer : left;
        boiler->timer-=run;
        left-=run;
    }
    return FIELD_TICKS-left;
}

/* A crew can break and carry a little coal by hand while the boilers
 * are cold. Only prepared faces qualify. No drill buffers are touched. */
static uint8_t hand_batch(uint8_t pit,uint8_t room,uint8_t take)
{
    uint8_t remote=pit!=R.active;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,1) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint8_t (*terrain)[WORLD_W]=remote ? PIT(pit).terrain : world_terrain_cells;
    uint8_t found=0;
    if (room>4u) room=4u;
    for (uint8_t i=0;i<sim->machine_count && found<room;++i) {
        const SimMachine *m=&sim->machines[i];
        if ((m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) || !m->connected || !m->hp ||
            !hours_coal(sim->seed,m->x,m->y) || !hours_staffed(pit,i)) continue;
        uint8_t *stock=&terrain[m->y+1u][m->x];
        if (!*stock || *stock>=WORLD_CELL_FLOOR) continue;
        uint8_t n=room-found;
        if (n>*stock) n=*stock;
        if (take) {
            if (remote) *stock-=n;
            else n=world_ore_take(m->x,m->y,n);
        }
        found+=n;
    }
    if (remote) campaign_bank(old,0);
    return found;
}

static uint8_t lot(uint8_t pit,uint8_t kind)
{
    uint8_t room=HH_BUNKER_MAX-HRS.crew[pit].bunker;
    if (kind==HH_FUEL_HAND) return hand_batch(pit,room,0);
    uint8_t wanted=kind==HH_FUEL_SMALL ? HH_BID_LOT : 12u;
    return wanted<room ? wanted : room;
}

typedef struct {
    uint8_t amount, unit;
    uint16_t cost;
} FuelQuote;

static uint8_t quote(uint8_t arg,FuelQuote *q)
{
    uint8_t pit=arg&3u,kind=arg>>2;
    if (!R.ready) return NOT_READY;
    if (R.looking || R.route || R.ending) return CLOSED;
    if (pit>=PITS || !R.site[pit].owned || kind>HH_FUEL_HAND) return BAD_SITE;
    if (HRS.crew[pit].bunker>=HH_BUNKER_MAX) return NO_ROOM;
    q->amount=lot(pit,kind);
    if (!q->amount) return NO_STOCK;
    q->unit=kind==HH_FUEL_HAND ? 0u : hours_fuel_price();
    q->cost=(uint16_t)q->unit*q->amount;
    return q->cost>255u || !campaign_enough(q->cost) ? SHORT_CASH : OKAY;
}

uint8_t hours_fuel_order(uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg&3u,kind=arg>>2;
    FuelQuote q;
    uint8_t result=quote(arg,&q);
    if (result!=OKAY) return result;
    if (kind==HH_FUEL_HAND) {
        q.amount=hand_batch(pit,q.amount,1);
        if (!q.amount) return NO_STOCK;
    } else {
        campaign_pay(q.cost);
        HRS.crew[pit].price=q.unit;
    }
    hours_fuel_store(pit,q.amount);
    if (pit==R.active) hours_fuel_fetch(pit);
    R.act_value=q.amount;
    R.act_cost=(uint8_t)q.cost;
    R.act_good=q.unit;
    return OKAY;
}

#include "coal.inc"

static uint8_t fire_lit(uint8_t pit)
{
    uint8_t remote=pit!=R.active;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,0) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint8_t lit=0;
    for (uint8_t i=0;i<sim->machine_count;++i) {
        const SimMachine *m=&sim->machines[i];
        if (m->kind==B_BOILER && m->hp && m->timer) {
            lit=1;
            break;
        }
    }
    if (remote) campaign_bank(old,0);
    return lit;
}

void hours_page_supply(void) MINE_BANKED
{
    uint8_t pit=U.ref;
    headline(1,"Bunker register");
    if (pit>=PITS || !R.site[pit].owned) return;
    if (U.tab) { bid_book(pit); return; }
    const HoursCrew *crew=&HRS.crew[pit];
    row(3,site(pit));
    option(5,PG_MANUAL,HI_BUNKER,"[i] Coal reserve "); num(5,crew->bunker);
    add(5,"/"); num(5,HH_BUNKER_MAX);
    option(6,PG_MANUAL,HI_FUEL,"[i] Coal burned "); num(6,crew->usage);
    if (crew->usage==255u) add(6,"+");
    option(7,PG_MANUAL,HI_COAL,"[i] A sack costs "); money(7,hours_fuel_price());
    if (crew->price) {
        row(8,"Last price paid "); money(8,crew->price);
    }
    if (crew->rule) {
        row(4,"Standing bid up to "); money(4,crew->rule);
    }
    if (crew->bunker==HH_BUNKER_MAX) {
        gold(10,"The bunker is full.");
        return;
    }
    if (!crew->bunker) {
        hint(9,fire_lit(pit) ? "Only the fire has coal left." : "Bunker empty. Boilers cold.");
        hint(10,"An idle crew can draw pay.");
    }
    review(11,ACT_FUEL,HH_FUEL_ARG(pit,HH_FUEL_SMALL),"Buy coal x");
    num(11,lot(pit,HH_FUEL_SMALL));
    if (HH_BUNKER_MAX-crew->bunker>4u) {
        review(12,ACT_FUEL,HH_FUEL_ARG(pit,HH_FUEL_LARGE),"Buy coal x");
        num(12,lot(pit,HH_FUEL_LARGE));
    }
    if (lot(pit,HH_FUEL_HAND)) {
        review(13,ACT_FUEL,HH_FUEL_ARG(pit,HH_FUEL_HAND),"Hew coal by hand");
    } else {
        hint(13,"Hand work needs a coal rig.");
        hint(14,"Connect and staff the rig.");
    }
}

uint8_t hours_fuel_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg&3u,kind=arg>>2;
    if (code!=ACT_FUEL || pit>=PITS || !R.site[pit].owned || kind>HH_FUEL_HAND) return BAD_SITE;
    row(4,site(pit));
    FuelQuote q;
    uint8_t result=quote(arg,&q);
    if (result!=OKAY && result!=SHORT_CASH) {
        if (result==NO_ROOM) row(6,"The bunker is full.");
        else if (result==NO_STOCK) row(6,"No staffed coal face.");
        else row(6,"The bunker book is closed.");
        return result;
    }
    caption(6,"Coal to deliver ",q.amount);
    caption(7,"Delivery brings stock to ",HRS.crew[pit].bunker+q.amount);
    if (kind==HH_FUEL_HAND) {
        row(9,"House pays $0.");
        row(10,"Crew carry coal by hand.");
    } else {
        row(9,"Per sack "); money(9,q.unit);
        row(10,"House pays "); money(10,q.cost);
        row(11,"House cash "); money(11,R.cash);
        if (result==SHORT_CASH) hint(12,"House cash is too low.");
    }
    return result;
}

void hours_fuel_receipt(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg&3u;
    if (code!=ACT_FUEL || pit>=PITS) return;
    row(4,site(pit));
    caption(6,"Coal delivered ",R.act_value);
    if ((arg>>2)==HH_FUEL_HAND) row(8,"Carried by the pit crew.");
    else {
        row(8,"Signed price "); money(8,R.act_good); add(8," per sack");
        row(9,"Paid by the House "); money(9,R.act_cost);
    }
    caption(11,"Bunker now ",HRS.crew[pit].bunker);
}
